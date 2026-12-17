# experiments/git-file-sensor/suite_sensor.py
"""Test-suite sensor: the test suite is the source of truth for what documentation follows.

Test units are parsed from Git blobs at an exact commit, never run:
top-level test_* functions, test_* methods of top-level classes, and, for a
script-style file with neither, the whole file. Identity is computed from
the locator (path::Class::method). The implementation is the unit's text
with its own label removed, so comparing two commits separates a rename
(same implementation, new label) from a change (same label, new
implementation).

The docs-sensitivity predicate is declared in the test, true unless a
comment directive says otherwise, on the lines just above the unit or
inside it:

    # docs-insensitive: smoke check of the fixture, specifies nothing

Findings: directive and parse problems (mechanical, enforced); added,
removed, renamed and changed units between a base and the observed
commit; sensitive units no clause cites; citations of insensitive or
absent units. A clause cites a test through the justification manifest
(relation specified-by, source kind test, by locator).

    python -I suite_sensor.py --head SHA [--base SHA] --output DIR [--enforce] \
        [--sensor-db PATH --sensor-record-id UUID]
"""
import argparse
import ast
from fnmatch import fnmatchcase
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tokenize
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repository import REPOSITORY_ID
from sensor import blob_at, blob_text, commit_id, git
from simple_substrate import Conflict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = HERE/"document-justifications.json"
SUITES = ("tests/test_*.py", "scripts/test_*.py", "experiments/*/test_*.py")
DIRECTIVES = {"docs-insensitive"}
ENFORCED = ("unreadable", "malformed-directive", "orphan-directive", "unknown-directive")
DIRECTIVE = re.compile(r"#\s*(docs-[A-Za-z0-9_-]+)\s*:(.*)\Z")
# Python's own line ends: str.splitlines would also split on \f, \u2028, ...
LINE_END = re.compile(r"\r\n|\r|\n")


def identity(locator, repository_id=REPOSITORY_ID):
    return str(uuid5(UUID(repository_id), "test/" + locator))


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def _analyse(text):
    """Units (name -> interval, lines, implementation, predicate) and directive problems."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError) as exc:
        raise Conflict("test file not parseable: " + str(exc)) from exc
    starts = [0] + [m.end() for m in LINE_END.finditer(text)] + [len(text)]
    found = []

    def is_test(node):
        return isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")

    for node in tree.body:
        if is_test(node):
            found.append((node.name, node))
        elif isinstance(node, ast.ClassDef):
            found.extend((node.name + "::" + item.name, item) for item in node.body if is_test(item))
    units = {}
    for name, node in found:
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])
        a, b = starts[first - 1], starts[node.end_lineno]
        body = re.sub(r"\bdef\s+" + re.escape(node.name) + r"\b", "def ", text[a:b], count=1)
        units[name] = {"interval": [a, b], "lines": [first, node.end_lineno], "implementation": _digest(body)}
    source_lines = LINE_END.split(text)
    if not units:
        units[""] = {"interval": [0, len(text)], "lines": [1, len(source_lines)],
                     "implementation": _digest(text)}
    for unit in units.values():
        unit.update(docs_sensitive=True, reason=None)
    comment_only = {n for n, line in enumerate(source_lines, 1) if line.lstrip().startswith("#")}

    def owner(line):
        """The unit containing the line, or starting right after its run of comment lines."""
        for name, unit in units.items():
            if unit["lines"][0] <= line <= unit["lines"][1]:
                return name
        following = line
        while following in comment_only:
            following += 1
        return next((n for n, u in units.items() if line in comment_only and u["lines"][0] == following), None)

    problems = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        match = DIRECTIVE.match(token.string)
        if not match:
            continue
        line, name, reason = token.start[0], match.group(1), match.group(2).strip()
        if name not in DIRECTIVES:
            problems.append({"kind": "unknown-directive", "line": line, "directive": name})
        elif not reason:
            problems.append({"kind": "malformed-directive", "line": line, "directive": name,
                             "error": "a reason is required"})
        elif (target := owner(line)) is None:
            problems.append({"kind": "orphan-directive", "line": line, "directive": name})
        else:
            units[target].update(docs_sensitive=False, reason=reason)
    return units, problems


def discover(text):
    """Each test unit's name within its file -> its codepoint interval (whole lines)."""
    return {name: unit["interval"] for name, unit in _analyse(text)[0].items()}


def parsed(text):
    return _analyse(text)[0]


def problems_in(text):
    return _analyse(text)[1]


def _locator(path, name):
    return path + "::" + name if name else path


def suite_files(repo, commit, suites=SUITES):
    rows = git(repo, "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit).stdout.split(b"\0")
    return sorted(p for p in (r.decode("utf-8") for r in rows if r)
                  if any(fnmatchcase(p, pattern) for pattern in suites))


def _file_units(repo, commit, path, problems=None):
    blob = blob_at(repo, commit, path)
    if blob is None:
        return {}
    try:
        text = blob_text(repo, blob)
        units, found = _analyse(text)
    except Conflict as exc:
        if problems is None:
            raise
        problems.append({"kind": "unreadable", "path": path, "error": str(exc)})
        return {}
    if problems is not None:
        problems.extend({**p, "path": path} for p in found)
    return {_locator(path, name): {**unit, "id": identity(_locator(path, name)), "locator": _locator(path, name),
                                   "path": path, "line": unit["lines"][0]}
            for name, unit in units.items()}


def units_at(repo, commit, suites=SUITES, problems=None):
    """Every test unit at commit, by locator. Unreadable files go to problems if given."""
    commit_id(repo, commit)
    result = {}
    for path in suite_files(repo, commit, suites):
        result.update(_file_units(repo, commit, path, problems))
    return result


def unit_in(repo, commit, locator):
    """One unit at commit, or None if its file or the unit is not there."""
    return _file_units(repo, commit_id(repo, commit), locator.partition("::")[0]).get(locator)


def resolve(units, locator, implementation):
    """Find a cited unit: by locator, else as the unique unit with its implementation."""
    if locator in units:
        return "present", units[locator]
    same = [u for loc, u in units.items() if u["implementation"] == implementation]
    if len(same) == 1:
        return "renamed", same[0]
    return "absent", None


def citations(manifest):
    """Cited test locator -> ids of the clauses it specifies."""
    sources = manifest["sources"]
    result = {}
    for clause in manifest["clauses"]:
        for link in clause["justifications"]:
            source = sources.get(link["source"], {})
            if source.get("kind") == "test":
                result.setdefault(source["locator"], set()).add(clause["id"])
    return {k: sorted(v) for k, v in result.items()}


def changes(before, after, cited):
    removed, added = set(before) - set(after), set(after) - set(before)
    impl = lambda units, keys: {k: units[k]["implementation"] for k in keys}
    old, new = impl(before, removed), impl(after, added)
    findings = []
    for r in sorted(removed):
        matches = [a for a in added if new[a] == old[r]]
        if len(matches) == 1 and [x for x in removed if old[x] == new[matches[0]]] == [r]:
            a = matches[0]
            findings.append({"kind": "renamed", "locator": a, "from": r, "path": after[a]["path"],
                             "line": after[a]["line"], "clauses": cited.get(r, [])})
    paired = {f["from"] for f in findings} | {f["locator"] for f in findings}
    findings += [{"kind": "removed", "locator": r, "clauses": cited.get(r, [])}
                 for r in sorted(removed - paired)]
    findings += [{"kind": "added", "locator": a, "path": after[a]["path"], "line": after[a]["line"],
                  "docs_sensitive": after[a]["docs_sensitive"]} for a in sorted(added - paired)]
    findings += [{"kind": "changed", "locator": c, "clauses": cited.get(c, [])}
                 for c in sorted(set(before) & set(after))
                 if before[c]["implementation"] != after[c]["implementation"]]
    return findings


def scan(repo, manifest, observed, base=None, suites=SUITES):
    observed = commit_id(repo, observed)
    problems = []
    units = units_at(repo, observed, suites, problems)
    cited = citations(manifest)
    findings = [{**p, "locator": p["path"]} for p in problems]
    if base is not None:
        findings += changes(units_at(repo, base, suites), units, cited)
    tests = {}
    for locator, unit in sorted(units.items()):
        clauses = cited.get(locator, [])
        tests[unit["id"]] = {"locator": locator, "implementation": unit["implementation"],
                             "docs_sensitive": unit["docs_sensitive"], "reason": unit["reason"],
                             "clauses": clauses}
        if unit["docs_sensitive"] and not clauses:
            findings.append({"kind": "undocumented", "locator": locator})
        if not unit["docs_sensitive"] and clauses:
            findings.append({"kind": "linked-insensitive", "locator": locator, "clauses": clauses})
    findings += [{"kind": "unknown-link", "locator": loc, "clauses": clauses}
                 for loc, clauses in sorted(cited.items()) if loc not in units]
    findings.sort(key=lambda f: (f["kind"], f["locator"], f.get("line", 0)))
    sensitive = [t for t in tests.values() if t["docs_sensitive"]]
    return {"format": 2, "observed_head": observed, "base": base, "suites": list(suites),
            "counts": {"tests": len(tests), "sensitive": len(sensitive),
                       "documented": sum(bool(t["clauses"]) for t in sensitive)},
            "tests": tests, "findings": findings,
            "scope": "Test units parsed from Git blobs, compared between two commits, and the clauses "
                     "that cite them. Not whether tests pass, nor whether a clause follows from its test."}


def enforced(report):
    return sorted(f["path"] + (":" + str(f["line"]) if "line" in f else "")
                  for f in report["findings"] if f["kind"] in ENFORCED)


def annotations(report):
    """GitHub workflow commands: errors for enforced findings, warnings for new or renamed tests."""
    result = []
    for f in report["findings"]:
        where = f"file={f.get('path', f['locator'])}" + (f",line={f['line']}" if "line" in f else "")
        if f["kind"] in ENFORCED:
            result.append(f"::error {where},title=Test suite sensor::{f['kind']}: "
                          f"{f.get('directive', '')} {f.get('error', '')}".rstrip())
        elif f["kind"] == "added" and f["docs_sensitive"]:
            result.append(f"::warning {where},title=New test::{f['locator']} is new. Cite it from the "
                          "documentation (specified-by), or mark it `# docs-insensitive: <reason>`.")
        elif f["kind"] == "renamed":
            cited = "; re-pin the clauses citing it: " + ", ".join(f["clauses"]) if f["clauses"] else ""
            result.append(f"::warning {where},title=Test renamed::{f['locator']} renamed from {f['from']}{cited}.")
    return result


def summary(report):
    c = report["counts"]
    by = {}
    for f in report["findings"]:
        by.setdefault(f["kind"], []).append(f)
    lines = ["## Test-suite sensor", "",
             "- Observed commit: `" + report["observed_head"] + "`" +
             (" against base `" + report["base"] + "`" if report["base"] else ""),
             f"- Tests: {c['tests']}; docs-sensitive: {c['sensitive']}; cited by documentation: {c['documented']}",
             ""]
    for kind in sorted(by):
        lines += [f"### {kind} ({len(by[kind])})" + (" — enforced" if kind in ENFORCED else ""), ""]
        for f in by[kind]:
            lines.append("- `" + f["locator"] + "`" + (" from `" + f["from"] + "`" if "from" in f else "") +
                         (" cited by " + ", ".join(f["clauses"]) if f.get("clauses") else ""))
        lines.append("")
    if not by:
        lines.append("No findings.")
    lines.append("A sensitive test no clause cites is a gap in the documentation, not a failure: cite it "
                 "(specified-by) or mark it `# docs-insensitive: <reason>`.")
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", type=Path, default=ROOT)
    p.add_argument("--manifest", type=Path, default=MANIFEST)
    p.add_argument("--head", required=True, help="exact observed Git commit")
    p.add_argument("--base", help="exact commit to compare against (the PR base, or the previous push)")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--enforce", action="store_true", help="exit nonzero on directive or parse findings")
    p.add_argument("--sensor-db", type=Path, help="separate native test-sensor record, never the primary record")
    p.add_argument("--sensor-record-id")
    a = p.parse_args()
    if (a.sensor_db is None) != (a.sensor_record_id is None):
        sys.exit("--sensor-db and --sensor-record-id go together")
    report = scan(a.repo, json.loads(a.manifest.read_text(encoding="utf-8")), a.head, a.base)
    a.output.mkdir(parents=True, exist_ok=True)
    if a.sensor_db is not None:
        from suite_record import persist, export
        report["sensor_record"] = {"id": a.sensor_record_id,
                                   "generation": persist(a.sensor_db, a.sensor_record_id, report),
                                   "base": export(a.sensor_db, a.output)}
    (a.output/"report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    text = summary(report)
    (a.output/"summary.md").write_text(text, encoding="utf-8")
    print(text)
    for line in annotations(report):
        print(line)
    failing = enforced(report)
    print("SUITE_SENSOR_OK", json.dumps({**report["counts"], "findings": len(report["findings"]),
                                         "enforced": len(failing)}))
    if a.enforce and failing:
        sys.exit("test-suite sensor: " + ", ".join(failing))


if __name__ == "__main__":
    main()
