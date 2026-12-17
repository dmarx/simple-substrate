# experiments/git-file-sensor/test_suite_sensor.py
"""Test-suite sensor: identities, the docs-sensitivity predicate and findings.

Part one uses a small disposable Git repository. Part two links a real
document clause to a real test on a disposable clone of this repository
at the justification manifest's anchor, and checks the clause is flagged
when the test changes, and not when the test is declared insensitive.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import git
from simple_substrate import Conflict
import suite_sensor as ss

SUITES = ["tests/test_*.py"]
ALPHA = '''import unittest


def helper():
    return 1


def test_alpha():
    assert helper() == 1


class StoreTests(unittest.TestCase):
    @unittest.skipIf(False, "never")
    def test_write(self):
        self.assertTrue(True)

    def setUp(self):
        pass

    def test_read(self):
        self.assertEqual(1, 1)


def outer():
    def test_nested():
        pass
'''
SCRIPT = '''"""A script-style regression: no test functions, just main()."""


def main():
    assert 1 + 1 == 2
    print("SCRIPT_OK")


if __name__ == "__main__":
    main()
'''


def refused(fn, expect):
    try:
        fn()
    except Conflict as exc:
        assert expect in str(exc), str(exc)
        return
    raise AssertionError("accepted: " + expect)


def commit(repo, message, files):
    for name, text in files.items():
        path = repo/name
        if text is None:
            path.unlink()
            git(repo, "rm", "-q", "--", name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        git(repo, "add", "--", name)
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD").stdout.decode().strip()


def fixture(work):
    repo = work/"repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Disposable suite fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    head = commit(repo, "Initial suite", {"tests/test_alpha.py": ALPHA, "tests/test_script.py": SCRIPT,
                                          "tests/helpers.py": "def test_not_collected():\n    pass\n",
                                          "src/test_outside.py": "def test_elsewhere():\n    pass\n"})
    return repo, head


def kinds(report):
    return sorted((f["kind"], f.get("locator")) for f in report["findings"])


def manifest_linking(*ids):
    """A minimal justification manifest: only clauses citing test sources matter here."""
    return {"sources": {"T" + str(n): {"kind": "test", "test": id} for n, id in enumerate(ids)},
            "clauses": [{"id": "doc/clause-" + str(n),
                         "justifications": [{"source": "T" + str(n), "relation": "specified-by"}]}
                        for n in range(len(ids))]}


def discovery():
    units = ss.discover(ALPHA)
    assert sorted(units) == ["StoreTests::test_read", "StoreTests::test_write", "test_alpha"], units
    a, b = units["StoreTests::test_write"]
    assert ALPHA[a:b].startswith("    @unittest.skipIf") and ALPHA[a:b].endswith("assertTrue(True)\n")
    a, b = units["test_alpha"]
    assert ALPHA[a:b] == "def test_alpha():\n    assert helper() == 1\n"
    assert ss.discover(SCRIPT) == {"": [0, len(SCRIPT)]}
    crlf = ALPHA.replace("\n", "\r\n")
    a, b = ss.discover(crlf)["test_alpha"]
    assert crlf[a:b] == "def test_alpha():\r\n    assert helper() == 1\r\n"
    unicode = "# é ✓\n" + ALPHA
    a, b = ss.discover(unicode)["test_alpha"]
    assert unicode[a:b] == "def test_alpha():\n    assert helper() == 1\n"
    refused(lambda: ss.discover("def test_broken(:\n"), "not parseable")


def identities(work):
    repo, head = fixture(work)
    units = ss.units_at(repo, head, SUITES)
    assert sorted(units) == ["tests/test_alpha.py::StoreTests::test_read",
                             "tests/test_alpha.py::StoreTests::test_write",
                             "tests/test_alpha.py::test_alpha", "tests/test_script.py"], sorted(units)
    assert units["tests/test_alpha.py::test_alpha"]["line"] == 8

    empty = {"format": 1, "suites": SUITES, "tests": []}
    report = ss.scan(repo, empty, {"sources": {}, "clauses": []}, head)
    assert [k for k, _ in kinds(report)] == ["unregistered"] * 4
    assert ss.enforced(report) == sorted(units)

    registry = ss.register(repo, empty, head)
    ss.checked_registry(registry)
    assert len({t["id"] for t in registry["tests"]}) == 4
    assert all(t["docs_sensitive"] is True for t in registry["tests"])
    assert ss.register(repo, registry, head) == registry, "registering twice changes nothing"
    report = ss.scan(repo, registry, {"sources": {}, "clauses": []}, head)
    assert ss.enforced(report) == []
    assert [k for k, _ in kinds(report)] == ["undocumented"] * 4
    assert report["counts"] == {"tests": 4, "registered": 4, "sensitive": 4, "documented": 0}

    by = {t["locator"]: t["id"] for t in registry["tests"]}
    alpha, write, script = (by["tests/test_alpha.py::test_alpha"],
                            by["tests/test_alpha.py::StoreTests::test_write"], by["tests/test_script.py"])
    # Declaring a test insensitive is the acknowledgement, held in the
    # registry rather than at the test; it needs a reason.
    refused(lambda: ss.exempt(registry, "tests/test_script.py", "  "), "reason")
    registry = ss.exempt(registry, "tests/test_script.py", "Smoke test of the fixture, not a behaviour")
    linked = manifest_linking(alpha)
    report = ss.scan(repo, registry, linked, head)
    assert kinds(report) == [("undocumented", "tests/test_alpha.py::StoreTests::test_read"),
                             ("undocumented", "tests/test_alpha.py::StoreTests::test_write")], kinds(report)
    assert report["counts"]["documented"] == 1 and report["counts"]["sensitive"] == 3
    assert report["tests"][alpha]["clauses"] == ["doc/clause-0"]

    # Incoherent links are findings: an insensitive test cannot specify a
    # clause, and a link must name a registered identity.
    report = ss.scan(repo, registry, manifest_linking(alpha, script, "00000000-0000-4000-8000-000000000000"), head)
    assert ("linked-insensitive", "tests/test_script.py") in kinds(report)
    assert any(f["kind"] == "unknown-link" and f["clauses"] == ["doc/clause-2"] for f in report["findings"])

    # A new test is a finding the sensor annotates where it was added.
    added = ALPHA + "\n\ndef test_gamma():\n    assert True\n"
    head2 = commit(repo, "Add a test", {"tests/test_alpha.py": added})
    report = ss.scan(repo, registry, linked, head2)
    assert ss.enforced(report) == ["tests/test_alpha.py::test_gamma"]
    notes = ss.annotations(report)
    assert len(notes) == 1 and notes[0].startswith("::error file=tests/test_alpha.py,line=29,"), notes

    # A renamed test is missing until relocated; its identity and links survive.
    renamed = added.replace("def test_alpha():", "def test_first():")
    head3 = commit(repo, "Rename a test", {"tests/test_alpha.py": renamed})
    report = ss.scan(repo, ss.register(repo, registry, head2), linked, head3)
    assert ("missing", "tests/test_alpha.py::test_alpha") in kinds(report)
    assert ("unregistered", "tests/test_alpha.py::test_first") in kinds(report)
    refused(lambda: ss.relocate(repo, registry, head3, "tests/test_alpha.py::test_alpha",
                                "tests/test_alpha.py::test_nope"), "not a test")
    moved = ss.relocate(repo, registry, head3, "tests/test_alpha.py::test_alpha", "tests/test_alpha.py::test_first")
    assert {t["locator"]: t["id"] for t in moved["tests"]}["tests/test_alpha.py::test_first"] == alpha
    moved = ss.register(repo, moved, head3)
    report = ss.scan(repo, moved, linked, head3)
    assert ss.enforced(report) == [] and report["tests"][alpha]["clauses"] == ["doc/clause-0"]

    # Retiring a test still cited by documentation is refused; unlinked is fine.
    head4 = commit(repo, "Delete the script", {"tests/test_script.py": None})
    refused(lambda: ss.retire(moved, manifest_linking(script), "tests/test_script.py"), "still cited")
    retired = ss.retire(moved, linked, "tests/test_script.py")
    assert ss.enforced(ss.scan(repo, retired, linked, head4)) == []

    # A test file that no longer parses is an enforced finding, not silence.
    head5 = commit(repo, "Break a file", {"tests/test_alpha.py": "def test_broken(:\n"})
    report = ss.scan(repo, retired, linked, head5)
    assert ("unreadable", "tests/test_alpha.py") in kinds(report) and "tests/test_alpha.py" in ss.enforced(report)

    # Digests see only the unit: a sibling's edit leaves it unchanged.
    before = ss.unit_digest(repo, head2, "tests/test_alpha.py::StoreTests::test_read")
    sibling = added.replace("self.assertTrue(True)", "self.assertTrue(1)")
    own = added.replace("self.assertEqual(1, 1)", "self.assertEqual(2, 2)")
    h_sibling = commit(repo, "Edit sibling", {"tests/test_alpha.py": sibling})
    h_own = commit(repo, "Edit own body", {"tests/test_alpha.py": own})
    assert ss.unit_digest(repo, h_sibling, "tests/test_alpha.py::StoreTests::test_read") == before
    assert ss.unit_digest(repo, h_own, "tests/test_alpha.py::StoreTests::test_read") != before
    assert ss.unit_digest(repo, h_own, "tests/test_alpha.py::test_missing") is None

    # The registry itself is checked.
    for broken, expect in ((dict(registry, format=2), "format"),
                           (dict(registry, tests=registry["tests"] + registry["tests"][:1]), "duplicate"),
                           (dict(registry, tests=[dict(registry["tests"][0], id="not-a-uuid")]), "identity"),
                           (dict(registry, tests=[dict(registry["tests"][0], docs_sensitive=False)]), "reason"),
                           (dict(registry, tests=[dict(registry["tests"][0], docs_sensitive="yes")]), "boolean")):
        refused(lambda: ss.checked_registry(broken), expect)


def document_links(work):
    """A real clause specified by a real test, on a clone at the manifest anchor."""
    from document_sensor import HERE, ROOT, checked_manifest, scan
    from enforcement import repin
    from test_document_sensor import reject
    m = json.loads((HERE/"document-justifications.json").read_text())
    registry = json.loads((HERE/"test-identities.json").read_text())
    anchor, ref = m["anchor_commit"], "refs/heads/test-suite-sensor"
    repo = work/"clone"
    git(ROOT, "clone", "-q", "--no-hardlinks", "--no-checkout", str(ROOT), str(repo))
    git(repo, "checkout", "-q", "-b", "test-suite-sensor", anchor)
    git(repo, "config", "user.name", "Disposable suite fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")

    locator, clause_id = "tests/test_store.py::StoreTests::test_reopen_empty_and_noop", "acceptance/Q3-engine"
    assert ss.unit_digest(repo, anchor, locator) is not None, "fixture test must exist at the anchor"
    linked, registry = deepcopy(m), deepcopy(registry)
    entry = next((t for t in registry["tests"] if t["locator"] == locator), None)
    if entry is None:
        registry["tests"].append(entry := {"id": "6f0c1a52-6d1e-4bd5-9c51-3f8f5c8b2a10",
                                           "locator": locator, "docs_sensitive": True})
    entry["docs_sensitive"] = True
    linked["sources"]["test-fixture"] = {"kind": "test", "test": entry["id"], "locator": locator}
    clause = next(c for c in linked["clauses"] if c["id"] == clause_id)
    clause["justifications"].append({"source": "test-fixture", "relation": "specified-by",
                                     "reason": "Fixture: the clause describes what this test pins down."})
    checked_manifest(repo, linked)

    # specified-by must cite a test; a test source names a unit present at the anchor.
    wrong = deepcopy(linked)
    next(c for c in wrong["clauses"] if c["id"] == clause_id)["justifications"][-1]["source"] = "ADR-001"
    reject(repo, wrong)
    wrong = deepcopy(linked)
    wrong["sources"]["test-fixture"]["locator"] = "tests/test_store.py::StoreTests::test_nope"
    reject(repo, wrong)

    clean = scan(repo, linked, anchor, ref, "fixture", work/"clean", registry=registry)
    assert clean["sources"]["test-fixture"]["state"] == "unchanged"
    assert not next(c for c in clean["clauses"] if c["id"] == clause_id)["review_required"]

    # Editing the test body flags the clause through its specified-by link.
    path = locator.split("::")[0]
    text = (repo/path).read_text(encoding="utf-8")
    a, b = ss.discover(text)[locator.split("::", 1)[1]]
    edited = text[:a] + text[a:b].replace("):", "):  # behaviour changed", 1) + text[b:]
    assert edited != text
    head = commit(repo, "Change the specifying test", {path: edited})
    drift = scan(repo, linked, head, ref, "fixture", work/"drift", registry=registry)
    assert drift["sources"]["test-fixture"]["state"] == "changed"
    flagged = next(c for c in drift["clauses"] if c["id"] == clause_id)
    assert flagged["review_required"] and flagged["sources_needing_review"] == ["test-fixture"]

    # The predicate decides whether documentation is sensitive to the test.
    quiet = deepcopy(registry)
    next(t for t in quiet["tests"] if t["id"] == entry["id"]).update(
        docs_sensitive=False, reason="Fixture: declared insensitive")
    calm = scan(repo, linked, head, ref, "fixture", work/"calm", registry=quiet)
    assert calm["sources"]["test-fixture"]["state"] == "insensitive"
    assert "test-fixture" not in next(c for c in calm["clauses"] if c["id"] == clause_id)["sources_needing_review"]

    # An unregistered or renamed-away test is unknown, never fresh.
    gone = deepcopy(registry)
    gone["tests"] = [t for t in gone["tests"] if t["id"] != entry["id"]]
    unknown = scan(repo, linked, head, ref, "fixture", work/"unknown", registry=gone)
    assert unknown["sources"]["test-fixture"]["state"] == "unknown"

    # Re-pinning after review records the test at the new anchor and follows a
    # rename the registry has already been told about.
    renamed = edited.replace("def test_reopen_empty_and_noop(", "def test_reopen_empty_and_noop_renamed(")
    head = commit(repo, "Rename the specifying test", {path: renamed})
    moved = ss.relocate(repo, registry, head, locator, locator + "_renamed")
    report = scan(repo, linked, head, ref, "fixture", work/"renamed", registry=moved)
    assert report["sources"]["test-fixture"]["state"] == "changed"
    everything = {c["id"] for c in report["clauses"] if c["review_required"]}
    located = {c["id"]: c["observation"]["correspondence"]["mapped_intervals"][0]
               for c in report["clauses"] if c["review_required"]}
    new = repin(repo, linked, report, acknowledge=everything, intervals=located, registry=moved)
    assert new["sources"]["test-fixture"]["locator"] == locator + "_renamed"
    again = scan(repo, new, head, ref, "fixture", work/"again", registry=moved)
    assert again["sources"]["test-fixture"]["state"] == "unchanged"


def main():
    discovery()
    with TemporaryDirectory() as tmp:
        identities(Path(tmp)/"identities")
    with TemporaryDirectory() as tmp:
        document_links(Path(tmp))
    print("SUITE_SENSOR_OK discovery=true identities=true predicate=true findings=true document_links=true")


if __name__ == "__main__":
    main()
