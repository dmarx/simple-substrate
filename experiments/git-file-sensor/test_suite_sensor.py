# experiments/git-file-sensor/test_suite_sensor.py
"""Test-suite sensor: computed identities, in-source predicates, base/head changes.

Part one uses a small disposable Git repository. Part two persists scans to
a disposable native test-sensor record. Part three links a real document
clause to a real test on a disposable clone of this repository at the
justification manifest's anchor.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import git
from simple_substrate import Conflict, Store
import suite_sensor as ss
import suite_record as sr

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
# docs-insensitive: smoke check of the fixture, specifies nothing


def main():
    assert 1 + 1 == 2


if __name__ == "__main__":
    main()
'''


def commit(repo, message, files):
    for name, text in files.items():
        path = repo/name
        if text is None:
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
                                          "tests/helpers.py": "def test_not_collected():\n    pass\n"})
    return repo, head


def kinds(report):
    return sorted((f["kind"], f.get("locator")) for f in report["findings"])


def citing(*locators):
    """A minimal justification manifest: only clauses citing test sources matter here."""
    return {"sources": {"T" + str(n): {"kind": "test", "locator": loc} for n, loc in enumerate(locators)},
            "clauses": [{"id": "doc/clause-" + str(n),
                         "justifications": [{"source": "T" + str(n), "relation": "specified-by"}]}
                        for n in range(len(locators))]}


A, W, R, S = ("tests/test_alpha.py::test_alpha", "tests/test_alpha.py::StoreTests::test_write",
              "tests/test_alpha.py::StoreTests::test_read", "tests/test_script.py")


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
    try:
        ss.discover("def test_broken(:\n")
        raise AssertionError("unparseable file accepted")
    except Conflict as exc:
        assert "not parseable" in str(exc)

    # The implementation is the unit with its own label removed: a rename keeps
    # it, a body edit changes it.
    renamed = ALPHA.replace("def test_alpha():", "def test_first():")
    edited = ALPHA.replace("assert helper() == 1", "assert helper() == 2")
    impl = lambda text, name: ss.parsed(text)[name]["implementation"]
    assert impl(renamed, "test_first") == impl(ALPHA, "test_alpha")
    assert impl(edited, "test_alpha") != impl(ALPHA, "test_alpha")
    assert impl(ALPHA, "StoreTests::test_read") != impl(ALPHA, "test_alpha")

    # Directives: above the unit (past decorators) or inside it; never in a
    # string; a reason is required; unknown names and orphans are reported.
    marked = ALPHA.replace("    @unittest.skipIf", "    # docs-insensitive: exercises the decorator only\n"
                                                    "    @unittest.skipIf")
    marked = marked.replace("    def test_read(self):\n",
                            "    def test_read(self):\n        # docs-insensitive: trivially true\n")
    marked = marked.replace("def helper():", "# docs-insensitive: helpers are not tests\ndef helper():")
    marked += ('\n\ndef test_string():\n    s = "# docs-insensitive: not a comment"\n'
               '\n\n# docs-insensitive:\ndef test_empty():\n    pass\n'
               '\n\n# docs-insensitve: typo\ndef test_typo():\n    pass\n')
    found = ss.parsed(marked)
    assert found["StoreTests::test_write"]["docs_sensitive"] is False
    assert found["StoreTests::test_write"]["reason"] == "exercises the decorator only"
    assert found["StoreTests::test_read"]["reason"] == "trivially true"
    assert found["test_string"]["docs_sensitive"] is True and found["test_alpha"]["docs_sensitive"] is True
    assert found["test_empty"]["docs_sensitive"] is True and found["test_typo"]["docs_sensitive"] is True
    problems = sorted((p["kind"], p["line"]) for p in ss.problems_in(marked))
    lines = marked.splitlines()
    line_of = lambda needle: next(i for i, l in enumerate(lines, 1) if needle in l)
    assert problems == sorted([("orphan-directive", line_of("helpers are not tests")),
                               ("malformed-directive",
                                next(i for i, l in enumerate(lines, 1) if l == "# docs-insensitive:")),
                               ("unknown-directive", line_of("docs-insensitve"))]), problems
    assert ss.parsed(SCRIPT)[""]["reason"] == "smoke check of the fixture, specifies nothing"


def scanning(work):
    repo, head = fixture(work)
    units = ss.units_at(repo, head, SUITES)
    assert sorted(units) == sorted([A, W, R, S])
    assert units[A]["id"] == ss.identity(A) == str(UUID(units[A]["id"]))
    assert units[A]["line"] == 8

    report = ss.scan(repo, {"sources": {}, "clauses": []}, head, suites=SUITES)
    assert kinds(report) == sorted([("undocumented", A), ("undocumented", R), ("undocumented", W)]), kinds(report)
    assert report["counts"] == {"tests": 4, "sensitive": 3, "documented": 0}
    assert ss.enforced(report) == [] and report["tests"][ss.identity(S)]["reason"]

    report = ss.scan(repo, citing(A, S, "tests/test_alpha.py::test_gone"), head, suites=SUITES)
    assert ("linked-insensitive", S) in kinds(report)
    assert ("unknown-link", "tests/test_alpha.py::test_gone") in kinds(report)
    assert report["tests"][ss.identity(A)]["clauses"] == ["doc/clause-0"]
    assert report["counts"]["documented"] == 1

    # Base against head: one added, one renamed, one changed, one removed.
    after = (ALPHA.replace("def test_alpha():", "def test_first():")
                  .replace("self.assertEqual(1, 1)", "self.assertEqual(2, 2)")
             + "\n\ndef test_gamma():\n    assert True\n")
    head2 = commit(repo, "Evolve the suite", {"tests/test_alpha.py": after, "tests/test_script.py": None})
    report = ss.scan(repo, citing(A), head2, base=head, suites=SUITES)
    assert ("added", "tests/test_alpha.py::test_gamma") in kinds(report)
    assert ("changed", R) in kinds(report) and ("removed", S) in kinds(report)
    renamed = next(f for f in report["findings"] if f["kind"] == "renamed")
    assert renamed["from"] == A and renamed["locator"] == "tests/test_alpha.py::test_first"
    assert renamed["clauses"] == ["doc/clause-0"]
    assert ("unknown-link", A) in kinds(report) and ("added", "tests/test_alpha.py::test_first") not in kinds(report)
    assert ss.enforced(report) == []
    notes = ss.annotations(report)
    assert any(n.startswith("::warning file=tests/test_alpha.py,line=29,") and "test_gamma" in n for n in notes), notes
    assert any(n.startswith("::warning file=tests/test_alpha.py,") and "renamed" in n for n in notes), notes

    # Directive and parse problems are enforced, with the line.
    broken = after.replace("def helper():", "# docs-insensitive: orphaned\ndef helper():")
    head3 = commit(repo, "Orphan a directive", {"tests/test_alpha.py": broken,
                                                "tests/test_bad.py": "def test_broken(:\n"})
    report = ss.scan(repo, citing(), head3, suites=SUITES)
    assert ss.enforced(report) == ["tests/test_alpha.py:4", "tests/test_bad.py"], ss.enforced(report)
    assert any(n.startswith("::error file=tests/test_alpha.py,line=4,") for n in ss.annotations(report))
    return repo, head, head2


def native(work, repo, head, head2):
    db = work/"suite-record"
    record_id = "5f3b1c8e-2a4d-4e6f-8a1b-9c0d1e2f3a4b"
    first = ss.scan(repo, citing(A), head, suites=SUITES)
    g1 = sr.persist(db, record_id, first)
    assert sr.persist(db, record_id, first) == g1, "an exact retry is idempotent"
    second = ss.scan(repo, citing(A), head2, base=head, suites=SUITES)
    g2 = sr.persist(db, record_id, second)
    assert g2 == g1 + 1
    with Store(db) as store, store.read() as view:
        current = sr.tests(view, record_id)
        assert current[ss.identity(A)]["present"] is False
        assert current[ss.identity(S)]["present"] is False and current[ss.identity(S)]["reason"]
        first_id = ss.identity("tests/test_alpha.py::test_first")
        assert current[first_id]["present"] is True
        assert current[first_id]["continues"] == [ss.identity(A)]
        assert current[first_id]["implementation"] == first["tests"][ss.identity(A)]["implementation"]
        assert current[first_id]["observed_head"] == head2
        # Native history keeps what each scan saw; nothing is rewritten.
        assert len(view.changes(g2).removed) > 0
    with Store(db) as store, store.read(at=g1) as view:
        assert sr.tests(view, record_id)[ss.identity(A)]["present"] is True
    try:
        sr.persist(db, "00000000-0000-4000-8000-000000000001", first)
        raise AssertionError("wrong record accepted")
    except Conflict as exc:
        assert "wrong test-sensor record" in str(exc)


def document_links(work):
    """A real clause specified by a real test, on a clone at the manifest anchor."""
    from document_sensor import HERE, ROOT, checked_manifest, scan
    from enforcement import repin
    from test_document_sensor import reject
    m = json.loads((HERE/"document-justifications.json").read_text())
    anchor, ref = m["anchor_commit"], "refs/heads/test-suite-sensor"
    repo = work/"clone"
    git(ROOT, "clone", "-q", "--no-hardlinks", "--no-checkout", str(ROOT), str(repo))
    git(repo, "checkout", "-q", "-b", "test-suite-sensor", anchor)
    git(repo, "config", "user.name", "Disposable suite fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")

    locator, clause_id = "tests/test_store.py::StoreTests::test_reopen_empty_and_noop", "acceptance/Q3-engine"
    path, name = locator.split("::", 1)
    linked = deepcopy(m)
    linked["sources"]["test-fixture"] = {"kind": "test", "locator": locator}
    clause = next(c for c in linked["clauses"] if c["id"] == clause_id)
    clause["justifications"].append({"source": "test-fixture", "relation": "specified-by",
                                     "reason": "Fixture: the clause describes what this test pins down."})
    checked_manifest(repo, linked)
    wrong = deepcopy(linked)
    next(c for c in wrong["clauses"] if c["id"] == clause_id)["justifications"][-1]["source"] = "ADR-001"
    reject(repo, wrong)
    wrong = deepcopy(linked)
    wrong["sources"]["test-fixture"]["locator"] = path + "::StoreTests::test_nope"
    reject(repo, wrong)

    clean = scan(repo, linked, anchor, ref, "fixture", work/"clean")
    assert clean["sources"]["test-fixture"]["state"] == "unchanged"
    assert not next(c for c in clean["clauses"] if c["id"] == clause_id)["review_required"]

    text = (repo/path).read_text(encoding="utf-8")
    a, b = ss.discover(text)[name]
    edited = text[:a] + text[a:b].replace("):", "):  # behaviour changed", 1) + text[b:]
    head = commit(repo, "Change the specifying test", {path: edited})
    drift = scan(repo, linked, head, ref, "fixture", work/"drift")
    assert drift["sources"]["test-fixture"]["state"] == "changed"
    flagged = next(c for c in drift["clauses"] if c["id"] == clause_id)
    assert flagged["review_required"] and flagged["sources_needing_review"] == ["test-fixture"]

    # The predicate, declared in the test, decides whether documentation follows it.
    quiet = edited[:a] + "    # docs-insensitive: fixture declares it insensitive\n" + edited[a:]
    head_q = commit(repo, "Declare the test insensitive", {path: quiet})
    calm = scan(repo, linked, head_q, ref, "fixture", work/"calm")
    assert calm["sources"]["test-fixture"]["state"] == "insensitive"
    commit(repo, "Restore sensitivity", {path: edited})

    # A rename is detected from the unchanged implementation; re-pinning
    # after review records the new locator.
    renamed = text.replace("def " + name.split("::")[1] + "(", "def test_reopen_renamed(")
    head = commit(repo, "Rename the specifying test", {path: renamed})
    report = scan(repo, linked, head, ref, "fixture", work/"renamed")
    state = report["sources"]["test-fixture"]
    assert state["state"] == "renamed", state
    assert state["observed"]["locator"] == path + "::StoreTests::test_reopen_renamed"
    flagged = {c["id"] for c in report["clauses"] if c["review_required"]}
    located = {c["id"]: c["observation"]["correspondence"]["mapped_intervals"][0]
               for c in report["clauses"] if c["review_required"]}
    new = repin(repo, linked, report, acknowledge=flagged, intervals=located)
    assert new["sources"]["test-fixture"]["locator"] == path + "::StoreTests::test_reopen_renamed"
    again = scan(repo, new, head, ref, "fixture", work/"again")
    assert again["sources"]["test-fixture"]["state"] == "unchanged"

    # Edited and renamed at once: no implementation to match, so unknown, never fresh.
    both = edited.replace("def " + name.split("::")[1] + "(", "def test_reopen_again(")
    head = commit(repo, "Rename and edit", {path: both})
    lost = scan(repo, new, head, ref, "fixture", work/"lost")
    assert lost["sources"]["test-fixture"]["state"] == "unknown"


def main():
    discovery()
    with TemporaryDirectory() as tmp:
        repo, head, head2 = scanning(Path(tmp)/"scan")
        native(Path(tmp), repo, head, head2)
    with TemporaryDirectory() as tmp:
        document_links(Path(tmp))
    print("SUITE_SENSOR_OK discovery=true directives=true changes=true native_record=true document_links=true")


if __name__ == "__main__":
    main()
