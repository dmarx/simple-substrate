# experiments/git-file-sensor/suite_sensor.py
"""Test-suite sensor: every test has an identity, documentation follows tests.

Test units are discovered from Git blobs at an exact commit by parsing
them, never by running them: top-level test_* functions, test_* methods of
top-level classes, and, for a script-style file with neither, the whole
file. test-identities.json gives each unit a stable UUID and a
docs_sensitive predicate (true by default; false needs a reason). The
reason is the acknowledgement, held in this reviewed registry instead of
in a comment at the test.

Findings: unregistered and missing units and unreadable files (identity,
mechanical, enforceable); undocumented sensitive units (coverage, a
judgement, reported); links that cite an unknown or insensitive identity.
A document clause cites a test through the justification manifest
(relation specified-by, source kind test); document_sensor.py flags the
clause when the test's text changes.

    python -I suite_sensor.py scan --head SHA --output DIR [--enforce]
    python -I suite_sensor.py register --head SHA
    python -I suite_sensor.py relocate --head SHA --old LOCATOR --new LOCATOR
    python -I suite_sensor.py exempt --locator LOCATOR --reason TEXT
    python -I suite_sensor.py retire --locator LOCATOR
"""
import argparse
import ast
from copy import deepcopy
from fnmatch import fnmatchcase
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import blob_at, blob_text, commit_id, git
from simple_substrate import Conflict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGISTRY = HERE/"test-identities.json"
MANIFEST = HERE/"document-justifications.json"
ENFORCED = ("unregistered", "missing", "unreadable")
# Python's own line ends: str.splitlines would also split on \f, \u2028, ...
LINE_END = re.compile(r"\r\n|\r|\n")


def require(ok, message):
    if not ok:
        raise Conflict(message)


def _line_starts(text):
    return [0] + [m.end() for m in LINE_END.finditer(text)] + [len(text)]


def discover(text):
    """Map each test unit's name within its file to a codepoint interval.

    Whole lines, decorators included. An empty name is the whole file, for
    script-style regressions with no test functions.
    """
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError) as exc:
        raise Conflict("test file not parseable: " + str(exc)) from exc
    starts = _line_starts(text)

    def span(node):
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])
        return [starts[first - 1], starts[node.end_lineno]]

    def is_test(node):
        return isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")

    units = {}
    for node in tree.body:
        if is_test(node):
            units[node.name] = span(node)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if is_test(item):
                    units[node.name + "::" + item.name] = span(item)
    return units or {"": [0, len(text)]}


def _locator(path, name):
    return path + "::" + name if name else path


def _split(locator):
    path, _, name = locator.partition("::")
    return path, name


def suite_files(repo, commit, suites):
    rows = git(repo, "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit).stdout.split(b"\0")
    return sorted(p for p in (r.decode("utf-8") for r in rows if r)
                  if any(fnmatchcase(p, pattern) for pattern in suites))


def _units_in(repo, commit, path):
    blob = blob_at(repo, commit, path)
    if blob is None:
        return None, {}
    text = blob_text(repo, blob)
    return text, discover(text)


def units_at(repo, commit, suites, unreadable=None):
    """Every test unit at commit: locator -> path, interval, first line, sha256.

    A file that cannot be read or parsed is skipped and, if a list is
    given, recorded in it, so the caller can report it rather than miss it.
    """
    commit_id(repo, commit)
    result = {}
    for path in suite_files(repo, commit, suites):
        try:
            text, found = _units_in(repo, commit, path)
        except Conflict as exc:
            if unreadable is None:
                raise
            unreadable.append({"path": path, "error": str(exc)})
            continue
        for name, (a, b) in found.items():
            result[_locator(path, name)] = {"path": path, "interval": [a, b],
                                            "line": text.count("\n", 0, a) + 1,
                                            "sha256": sha256(text[a:b].encode("utf-8")).hexdigest()}
    return result


def unit_digest(repo, commit, locator):
    """SHA-256 of one unit's text at commit, or None if it is not there."""
    path, name = _split(locator)
    text, found = _units_in(repo, commit_id(repo, commit), path)
    if name not in found:
        return None
    a, b = found[name]
    return sha256(text[a:b].encode("utf-8")).hexdigest()


def checked_registry(registry):
    require(registry.get("format") == 1, "unsupported registry format")
    require(bool(registry.get("suites")) and all(isinstance(s, str) and s for s in registry["suites"]),
            "registry needs suite patterns")
    ids, locators = set(), set()
    for test in registry["tests"]:
        try:
            canonical = str(UUID(test["id"])) == test["id"]
        except (ValueError, TypeError, KeyError):
            canonical = False
        require(canonical, "noncanonical test identity: " + str(test.get("id")))
        require(test["id"] not in ids and test["locator"] not in locators,
                "duplicate test identity or locator: " + test["locator"])
        ids.add(test["id"])
        locators.add(test["locator"])
        require(isinstance(test["docs_sensitive"], bool), "docs_sensitive must be a boolean: " + test["locator"])
        if not test["docs_sensitive"]:
            require(isinstance(test.get("reason"), str) and bool(test["reason"].strip()),
                    "an insensitive test needs a reason: " + test["locator"])
    return registry


def citations(manifest):
    """Test identity -> ids of the clauses it specifies, from the justification manifest."""
    sources = manifest["sources"]
    result = {}
    for clause in manifest["clauses"]:
        for link in clause["justifications"]:
            source = sources.get(link["source"], {})
            if source.get("kind") == "test":
                result.setdefault(source["test"], []).append(clause["id"])
    return {k: sorted(set(v)) for k, v in result.items()}


def scan(repo, registry, manifest, observed):
    checked_registry(registry)
    observed = commit_id(repo, observed)
    unreadable = []
    units = units_at(repo, observed, registry["suites"], unreadable)
    broken = {u["path"] for u in unreadable}
    cited = citations(manifest)
    registered = {t["locator"]: t for t in registry["tests"]}
    findings = [{"kind": "unreadable", "locator": u["path"], "error": u["error"]} for u in unreadable]
    tests = {}
    for test in registry["tests"]:
        unit = units.get(test["locator"])
        clauses = cited.get(test["id"], [])
        tests[test["id"]] = {"locator": test["locator"], "docs_sensitive": test["docs_sensitive"],
                             "present": unit is not None, "clauses": clauses}
        if unit is None and _split(test["locator"])[0] not in broken:
            findings.append({"kind": "missing", "id": test["id"], "locator": test["locator"]})
        if test["docs_sensitive"] and not clauses:
            findings.append({"kind": "undocumented", "id": test["id"], "locator": test["locator"]})
        if not test["docs_sensitive"] and clauses:
            findings.append({"kind": "linked-insensitive", "id": test["id"], "locator": test["locator"],
                             "clauses": clauses})
    for locator, unit in units.items():
        if locator not in registered:
            findings.append({"kind": "unregistered", "locator": locator,
                             "path": unit["path"], "line": unit["line"]})
    ids = {t["id"] for t in registry["tests"]}
    for id, clauses in cited.items():
        if id not in ids:
            findings.append({"kind": "unknown-link", "id": id, "clauses": clauses})
    findings.sort(key=lambda f: (f["kind"], f.get("locator") or f.get("id")))
    sensitive = [t for t in registry["tests"] if t["docs_sensitive"]]
    return {"format": 1, "observed_head": observed, "suites": registry["suites"],
            "counts": {"tests": len(units), "registered": len(registry["tests"]),
                       "sensitive": len(sensitive),
                       "documented": sum(bool(cited.get(t["id"])) for t in sensitive)},
            "tests": tests, "findings": findings,
            "scope": "Test units parsed from Git blobs at one commit, and the clauses that cite them. "
                     "Not whether tests pass, nor whether a clause follows from its test."}


def enforced(report):
    return sorted(f["locator"] for f in report["findings"] if f["kind"] in ENFORCED)


def register(repo, registry, observed):
    """Give every unregistered unit an identity, sensitive by default."""
    new = deepcopy(checked_registry(registry))
    known = {t["locator"] for t in new["tests"]}
    for locator in sorted(units_at(repo, observed, new["suites"])):
        if locator not in known:
            new["tests"].append({"id": str(uuid4()), "locator": locator, "docs_sensitive": True})
    return checked_registry(new)


def _entry(registry, locator):
    found = [t for t in registry["tests"] if t["locator"] == locator]
    require(len(found) == 1, "not a registered test: " + locator)
    return found[0]


def relocate(repo, registry, observed, old, new_locator):
    """A rename or move: the identity, and every clause citing it, follows the test."""
    new = deepcopy(checked_registry(registry))
    units = units_at(repo, observed, new["suites"])
    require(new_locator in units, "not a test at the observed commit: " + new_locator)
    require(old not in units, "the old locator is still a test; register the new one instead")
    require(all(t["locator"] != new_locator for t in new["tests"]), "already registered: " + new_locator)
    _entry(new, old)["locator"] = new_locator
    return checked_registry(new)


def exempt(registry, locator, reason):
    new = deepcopy(checked_registry(registry))
    require(isinstance(reason, str) and bool(reason.strip()), "an insensitive test needs a reason")
    _entry(new, locator).update(docs_sensitive=False, reason=reason.strip())
    return checked_registry(new)


def retire(registry, manifest, locator):
    new = deepcopy(checked_registry(registry))
    entry = _entry(new, locator)
    clauses = citations(manifest).get(entry["id"])
    require(not clauses, locator + " is still cited by " + ", ".join(clauses or []))
    new["tests"].remove(entry)
    return checked_registry(new)


def annotations(report):
    """GitHub workflow commands for the enforced identity findings."""
    result = []
    for f in report["findings"]:
        if f["kind"] == "unregistered":
            result.append(f"::error file={f['path']},line={f['line']},title=Test has no identity::"
                          f"{f['locator']} is not in test-identities.json. Run suite_sensor.py register "
                          "(or relocate, if it was renamed).")
        elif f["kind"] in ("missing", "unreadable"):
            result.append(f"::error file={_split(f['locator'])[0]},title=Test identity unresolved::"
                          f"{f['locator']}: {f['kind']}. Relocate or retire it in test-identities.json.")
    return result


def summary(report):
    c = report["counts"]
    by = {}
    for f in report["findings"]:
        by.setdefault(f["kind"], []).append(f)
    lines = ["## Test-suite sensor", "",
             "- Observed commit: `" + report["observed_head"] + "`",
             f"- Tests: {c['tests']}; registered: {c['registered']}; docs-sensitive: {c['sensitive']}; "
             f"cited by documentation: {c['documented']}", ""]
    for kind in sorted(by):
        lines.append(f"### {kind} ({len(by[kind])})" + (" — enforced" if kind in ENFORCED else ""))
        lines.append("")
        for f in by[kind]:
            lines.append("- `" + (f.get("locator") or f["id"]) + "`" +
                         (" cited by " + ", ".join(f["clauses"]) if f.get("clauses") else ""))
        lines.append("")
    if not by:
        lines.append("No findings.")
    lines.append("A sensitive test no clause cites is a gap in the documentation, not a failure: link it "
                 "(specified-by) or exempt it with a reason.")
    return "\n".join(lines) + "\n"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["scan", "register", "relocate", "exempt", "retire"])
    p.add_argument("--repo", type=Path, default=ROOT)
    p.add_argument("--registry", type=Path, default=REGISTRY)
    p.add_argument("--manifest", type=Path, default=MANIFEST)
    p.add_argument("--head", help="exact observed Git commit")
    p.add_argument("--output", type=Path)
    p.add_argument("--enforce", action="store_true", help="exit nonzero on identity findings")
    p.add_argument("--old")
    p.add_argument("--new")
    p.add_argument("--locator")
    p.add_argument("--reason")
    a = p.parse_args()
    registry, manifest = _load(a.registry), _load(a.manifest)
    if a.command == "scan":
        require(a.head and a.output, "scan needs --head and --output")
        report = scan(a.repo, registry, manifest, a.head)
        a.output.mkdir(parents=True, exist_ok=True)
        _save(a.output/"report.json", report)
        text = summary(report)
        (a.output/"summary.md").write_text(text, encoding="utf-8")
        print(text)
        for line in annotations(report):
            print(line)
        failing = enforced(report)
        print("SUITE_SENSOR_OK", json.dumps({**report["counts"], "findings": len(report["findings"]),
                                             "enforced": len(failing)}))
        if a.enforce and failing:
            sys.exit("tests without a resolved identity: " + ", ".join(failing))
        return
    if a.command == "register":
        new = register(a.repo, registry, a.head)
    elif a.command == "relocate":
        new = relocate(a.repo, registry, a.head, a.old, a.new)
    elif a.command == "exempt":
        new = exempt(registry, a.locator, a.reason)
    else:
        new = retire(registry, manifest, a.locator)
    _save(a.registry, new)
    print("REGISTRY", a.command, len(new["tests"]))


if __name__ == "__main__":
    main()
