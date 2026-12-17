# experiments/git-file-sensor/test_enforcement.py
"""Per-clause enforcement and re-pinning, on a disposable clone at the manifest anchor."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_sensor import HERE, ROOT, checked_manifest, scan
from enforcement import annotations, blocking, repin
from sensor import git
from simple_substrate import Conflict
from test_document_sensor import commit, reject

BLOCK, WARN, QUIET, MOVED = ("acceptance/Q3-engine", "acceptance/Q2-witnesses",
                             "acceptance/I1-explicit-reliance", "roadmap/sdk-boundary")
NEIGHBOUR = "acceptance/Q3-query"  # same line as BLOCK


def refused(fn, expect):
    try:
        fn()
    except Conflict as exc:
        assert expect in str(exc), str(exc)
        return
    raise AssertionError("accepted: " + expect)


def main():
    m = json.loads((HERE/"document-justifications.json").read_text())
    clause = {c["id"]: c for c in m["clauses"]}
    configured = deepcopy(m)
    for c in configured["clauses"]:
        c["enforcement"] = "blocking" if c["id"] == BLOCK else "warn" if c["id"] in (WARN, MOVED) else "advisory"
    bad = deepcopy(configured)
    bad["clauses"][0]["enforcement"] = "loud"
    reject(ROOT, bad)
    ref = "refs/heads/test-enforcement"
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        repo = work/"repo"
        git(ROOT, "clone", "--no-hardlinks", "--no-checkout", str(ROOT), str(repo))
        git(repo, "checkout", "-b", "test-enforcement", m["anchor_commit"])
        git(repo, "config", "user.name", "Disposable enforcement fixture")
        git(repo, "config", "user.email", "fixture@example.invalid")
        clean = scan(repo, configured, m["anchor_commit"], ref, "fixture", work/"clean")
        assert annotations(repo, clean) == [] and blocking(clean) == []

        # Edit three selected acceptance clauses (from the end, keeping offsets)
        # and move a roadmap clause down without changing its text.
        acc = original = (repo/"docs/acceptance.md").read_text(encoding="utf-8")
        for id in (QUIET, BLOCK, WARN):
            a, b = clause[id]["interval"]
            acc = acc[:a] + "Edited " + id + "." + acc[b:]
        (repo/"docs/acceptance.md").write_text(acc, encoding="utf-8")
        road = (repo/"docs/roadmap.md").read_text(encoding="utf-8")
        (repo/"docs/roadmap.md").write_text("Inserted line.\n\n" + road, encoding="utf-8")
        head = commit(repo, "Edit and move selected clauses", "docs/acceptance.md", "docs/roadmap.md")
        report = scan(repo, configured, head, ref, "fixture", work/"drift")
        level = {c["id"]: c["enforcement"] for c in report["clauses"]}
        assert level[BLOCK] == "blocking" and level[WARN] == "warn" and level[QUIET] == "advisory"
        moved = next(c for c in report["clauses"] if c["id"] == MOVED)
        assert moved["observation"]["state"] == "slice-relocated" and not moved["review_required"]

        notes = annotations(repo, report)
        assert len(notes) == 2, notes
        assert any(n.startswith("::error file=docs/acceptance.md,line=") and BLOCK in n for n in notes)
        assert any(n.startswith("::warning file=docs/acceptance.md,line=") and WARN in n for n in notes)
        assert not any(QUIET in n or MOVED in n for n in notes)
        assert blocking(report) == [BLOCK]

        # Re-pinning is the acknowledgement: unacknowledged or unlocated
        # changed clauses refuse; moved clauses follow their text.
        refused(lambda: repin(repo, configured, report, acknowledge={BLOCK, WARN}), "not acknowledged")
        everything = {c["id"] for c in report["clauses"] if c["review_required"]}
        refused(lambda: repin(repo, configured, report, acknowledge=everything), "needs an interval")
        # Alignment is per line: an edit beside an untouched clause on the same
        # line leaves it unresolved, so the reviewer locates it explicitly too.
        assert next(c for c in report["clauses"] if c["id"] == NEIGHBOUR)["observation"]["state"] == "slice-unresolved"
        text = (repo/"docs/acceptance.md").read_text(encoding="utf-8")
        def span(needle):
            start = text.index(needle)
            return [start, start + len(needle)]
        a, b = clause[NEIGHBOUR]["interval"]
        located = {BLOCK: span("Edited " + BLOCK + "."), WARN: span("Edited " + WARN + "."),
                   NEIGHBOUR: span(original[a:b])}
        new = repin(repo, configured, report, acknowledge=everything, intervals=located, drop={QUIET})
        assert new["anchor_commit"] == head
        assert QUIET not in {c["id"] for c in new["clauses"]}
        by_id = {c["id"]: c for c in new["clauses"]}
        assert by_id[BLOCK]["enforcement"] == "blocking" and by_id[BLOCK]["interval"] == located[BLOCK]
        assert by_id[MOVED]["lines"] == [x + 2 for x in clause[MOVED]["lines"]]
        checked_manifest(repo, new)
        again = scan(repo, new, head, ref, "fixture", work/"repinned")
        assert not any(c["review_required"] for c in again["clauses"])
        assert annotations(repo, again) == [] and blocking(again) == []
        assert m == json.loads((HERE/"document-justifications.json").read_text())
    print("DOCUMENT_ENFORCEMENT_OK levels=true annotations=true blocking=true repin=true")


if __name__ == "__main__":
    main()
