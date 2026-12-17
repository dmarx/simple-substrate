# experiments/git-file-sensor/test_span_sensor.py
"""Citation spans resolved against tests, native entries and CI pointers.

Runs on a disposable clone of this repository at HEAD: documentation
written in the working tree is affirmed and committed once, then test and
native changes flag the spans citing them.
"""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import git
from simple_substrate import Conflict, Store
from luria_sdk import snapshot
from luria_sdk.runtime import TITLE
from native_sources import ROOT, restore_at
import span_sensor as sp
import suite_sensor as ss
from test_suite_sensor import commit

TEST = "tests/test_store.py::StoreTests::test_reopen_empty_and_noop"
QUIET = "tests/test_store.py::StoreTests::test_scope_not_transferable"
DOC = "docs/span-fixture.md"
TEXT = f"""# Span fixture

A table | row <!-- cite reopen: specified-by {TEST}, evidence OBS-002, \
evidence ci:49664236418/152970820812 — the test pins reopening -->reopening an empty store \
is a no-op<!-- /cite reopen --> | end

<!-- cite quiet: specified-by {QUIET} — fixture -->Scopes do not transfer.<!-- /cite quiet -->

<!-- cite wrong-kind: governed-by OBS-002 — an observation never governs -->x<!-- /cite wrong-kind -->

<!-- cite executed: executed-by contribution:5ba28774-cdb0-4cf9-b6bd-f88d7a84df41 — G19 applied it -->y<!-- /cite executed -->

<!-- cite lost: executed-by contribution:00000000-0000-4000-8000-000000000000, governed-by ci:1/2 — never published; a run governs nothing -->z<!-- /cite lost -->
"""


def states(report, span):
    found = next(s for s in report["spans"] if s["id"] == span)
    return [c["state"] for c in found["citations"]], found["review_required"]


def refused(fn, expect):
    try:
        fn()
    except Conflict as exc:
        assert expect in str(exc), str(exc)
        return
    raise AssertionError("accepted: " + expect)


def main():
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        repo = work/"clone"
        git(ROOT, "clone", "-q", "--no-hardlinks", str(ROOT), str(repo))
        git(repo, "checkout", "-q", "-b", "test-span-sensor", git(ROOT, "rev-parse", "HEAD").stdout.decode().strip())
        git(repo, "config", "user.name", "Disposable span fixture")
        git(repo, "config", "user.email", "fixture@example.invalid")

        # Authoring: write the spans, affirm them from the working tree, commit once.
        (repo/DOC).write_text(TEXT, encoding="utf-8")
        draft = commit(repo, "Draft without stamps", {DOC: TEXT})
        report = sp.scan(repo, draft)
        # Unstamped citations are enforced; an invalid relation is a review finding instead.
        assert sp.enforced(report) == [DOC + ":3", DOC + ":3", DOC + ":5", DOC + ":9"], sp.enforced(report)
        git(repo, "reset", "-q", "--soft", "HEAD~1")
        affirmed = sp.affirm(repo, unstamped=True)
        assert affirmed == [DOC + "#executed", DOC + "#quiet", DOC + "#reopen"], affirmed
        text = (repo/DOC).read_text(encoding="utf-8")
        assert "evidence ci:49664236418/152970820812 —" in text, "CI pointers take no stamp"
        assert "#" + ss.unit_in(repo, None, TEST)["implementation"][:12] in text
        head = commit(repo, "Cite a test, an observation and a CI run", {DOC: text})
        report = sp.scan(repo, head)
        assert sp.enforced(report) == [], sp.enforced(report)
        assert states(report, "reopen") == (["unchanged", "unchanged", "historical-reference"], False)
        assert states(report, "wrong-kind") == (["invalid-relation"], True)
        assert states(report, "executed") == (["unchanged"], False)
        assert states(report, "lost") == (["unknown", "invalid-relation"], True)
        refused(lambda: sp.affirm(repo, spans=[DOC + "#lost"]), "cannot affirm")
        assert sp.test_citations(repo, head)[TEST] == [DOC + "#reopen"]
        line = next(f for f in report["findings"] if f["kind"] == "invalid-relation")["line"]
        assert line == 7

        # Changing the cited test flags the span, and only that citation.
        path, name = TEST.split("::", 1)
        source = (repo/path).read_text(encoding="utf-8")
        a, b = ss.discover(source)[name]
        edited = source[:a] + source[a:b].replace("):", "):  # behaviour changed", 1) + source[b:]
        head = commit(repo, "Change the cited test", {path: edited})
        report = sp.scan(repo, head)
        assert states(report, "reopen") == (["changed", "unchanged", "historical-reference"], True)
        assert states(report, "quiet") == (["unchanged"], False)
        notes = sp.annotations(report)
        assert any(n.startswith(f"::warning file={DOC},line=3,") and "reopen" in n for n in notes), notes

        # Affirming is the review: explicit, and it refreshes the stamp.
        refused(lambda: sp.affirm(repo, spans=[DOC + "#nope"]), "no such span")
        assert sp.affirm(repo, spans=[DOC + "#reopen"]) == [DOC + "#reopen"]
        head = commit(repo, "Affirm after review", {DOC: (repo/DOC).read_text(encoding="utf-8")})
        assert states(sp.scan(repo, head), "reopen")[1] is False

        # A rename is found by its stamp; affirming re-cites the new locator.
        renamed = edited.replace("def test_reopen_empty_and_noop(", "def test_reopen_renamed(")
        head = commit(repo, "Rename the cited test", {path: renamed})
        report = sp.scan(repo, head)
        found = next(s for s in report["spans"] if s["id"] == "reopen")["citations"][0]
        assert found["state"] == "renamed" and found["observed"] == path + "::StoreTests::test_reopen_renamed"
        sp.affirm(repo, spans=[DOC + "#reopen"])
        assert "StoreTests::test_reopen_renamed #" in (repo/DOC).read_text(encoding="utf-8")
        head = commit(repo, "Re-cite the renamed test", {DOC: (repo/DOC).read_text(encoding="utf-8")})
        assert states(sp.scan(repo, head), "reopen")[1] is False

        # The test's own predicate: an insensitive test never flags documentation.
        quiet_path, quiet_name = QUIET.split("::", 1)
        q = (repo/quiet_path).read_text(encoding="utf-8")
        a, b = ss.discover(q)[quiet_name]
        q = q[:a] + "    # docs-insensitive: fixture\n" + q[a:b].replace("):", "):  # edited", 1) + q[b:]
        head = commit(repo, "Edit an insensitive test", {quiet_path: q})
        assert states(sp.scan(repo, head), "quiet") == (["insensitive"], False)

        # A native evidence change flags the span citing it.
        db = work/"native"
        restore_at(repo, head, db)
        entry = UUID(sp.Sources(repo, head).index()["OBS-002"]["entry"])
        with Store(db) as store:
            with store.transaction(actor="fixture", message="Change evidence title") as tx:
                tx.set_values(entry, TITLE, ["Changed evidence title"])
            with store.read() as view:
                base, data = snapshot(view)
        (repo/"project-record/baseline/base.json").write_text(json.dumps(base, indent=2) + "\n")
        (repo/"project-record/baseline/base.nq").write_bytes(data)
        git(repo, "add", "project-record/baseline/base.json", "project-record/baseline/base.nq")
        git(repo, "commit", "-q", "-m", "Change native evidence")
        head = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
        report = sp.scan(repo, head)
        assert states(report, "reopen")[0][1] == "changed", states(report, "reopen")

        # Removing the test outright leaves the citation unknown, never fresh.
        a, b = ss.discover(renamed)["StoreTests::test_reopen_renamed"]
        gone = renamed[:a] + renamed[b:]
        head = commit(repo, "Remove the cited test", {path: gone})
        assert states(sp.scan(repo, head), "reopen")[0][0] == "unknown"
    print("SPAN_SENSOR_OK author_once=true test_change=true rename=true insensitive=true native=true unknown=true")


if __name__ == "__main__":
    main()
