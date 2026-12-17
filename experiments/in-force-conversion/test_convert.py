# experiments/in-force-conversion/test_convert.py
"""The designed working-documents gate, on a synthetic legacy inventory (no Luria needed).

The conversion imports a check, not the legacy linter's in-force findings
(DEC-012): a retired entry cited from a working document, unless that
document also cites the entry's recorded successor. Citing a pending entry
is not a finding, and there are no acknowledgements to read.
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert  # noqa: E402
from simple_substrate import Store  # noqa: E402

DOCS = [
    {"code": "ADR-1", "scheme": "ADR", "status": "Active", "path": "record/decisions.d/ADR-1.md", "superseded_by": []},
    {"code": "ADR-2", "scheme": "ADR", "status": "Superseded", "path": "record/decisions.d/ADR-2.md",
     "superseded_by": ["ADR-1"]},
    {"code": "ADR-3", "scheme": "ADR", "status": "Rejected", "path": "record/decisions.d/ADR-3.md", "superseded_by": []},
    {"code": "CLAIM-1", "scheme": "CLAIM", "status": "Proposed", "path": "record/claims.d/CLAIM-1.md",
     "superseded_by": []},
    {"code": "CLAIM-2", "scheme": "CLAIM", "status": "Superseded", "path": "record/claims.d/CLAIM-2.md",
     "superseded_by": ["CLAIM-1", "ADR-9"]},  # a successor the record does not hold is ignored
]
GATE = {"name": "retired-in-working-documents", "statuses": ["Superseded", "Rejected"],
        "prefixes": [".claude/briefs/", "record/views.d/"]}
BRIEF = ".claude/briefs/worker.md"          # a working document that is not an entry
OTHER = ".claude/briefs/other.md"
ENTRY = "record/claims.d/CLAIM-1.md"        # an entry that is not a working document


def site(path, code, line):
    return {"path": path, "code": code, "line": line}


def run(sites, gate=GATE):
    inputs = {"docs": DOCS, "sites": sites}
    with TemporaryDirectory() as tmp, Store(Path(tmp) / "db") as db:
        counts = convert.convert(db, inputs, gate=gate)
        with db.read() as r:
            checks = convert.checks(r)
            return counts, checks, {name: convert.findings(r, q) for name, (_, q) in checks.items()}


class GateTest(unittest.TestCase):
    def test_a_retired_entry_cited_from_a_working_document_is_a_finding(self):
        _, _, got = run([site(BRIEF, "ADR-3", 4), site(BRIEF, "ADR-2", 7)])
        self.assertEqual(got["retired-in-working-documents"], {(BRIEF, "ADR-3", 4), (BRIEF, "ADR-2", 7)})

    def test_citing_the_successor_in_the_same_document_makes_it_history(self):
        _, _, got = run([site(BRIEF, "ADR-2", 7), site(BRIEF, "ADR-2", 9), site(BRIEF, "ADR-1", 30)])
        self.assertEqual(got["retired-in-working-documents"], set())

    def test_any_one_recorded_successor_is_enough(self):
        _, _, got = run([site(BRIEF, "CLAIM-2", 2), site(BRIEF, "CLAIM-1", 3)])
        self.assertEqual(got["retired-in-working-documents"], set())

    def test_a_successor_cited_elsewhere_does_not_count(self):
        _, _, got = run([site(BRIEF, "ADR-2", 7), site(OTHER, "ADR-1", 1)])
        self.assertEqual(got["retired-in-working-documents"], {(BRIEF, "ADR-2", 7)})

    def test_pending_entries_and_other_documents_are_not_its_business(self):
        _, _, got = run([site(BRIEF, "CLAIM-1", 1), site(ENTRY, "ADR-3", 5), site(ENTRY, "ADR-2", 6)])
        self.assertEqual(got["retired-in-working-documents"], set())

    def test_an_entry_under_a_working_prefix_is_a_working_document(self):
        view = "record/views.d/V-1.md"
        docs = DOCS + [{"code": "V-1", "scheme": "V", "status": "Current", "path": view, "superseded_by": []}]
        inputs = {"docs": docs, "sites": [site(view, "ADR-3", 2)]}
        with TemporaryDirectory() as tmp, Store(Path(tmp) / "db") as db:
            convert.convert(db, inputs, gate=GATE)
            with db.read() as r:
                (_, q), = convert.checks(r).values()
                self.assertEqual(convert.findings(r, q), {(view, "ADR-3", 2)})

    def test_only_the_designed_check_is_imported(self):
        counts, checks, _ = run([site(BRIEF, "CLAIM-1", 1)])
        self.assertEqual({k: s for k, (s, _) in checks.items()}, {"retired-in-working-documents": "blocking"})
        self.assertEqual(counts["working_documents"], 1)
        self.assertEqual(counts["successions"], 2)

    def test_no_gate_no_check(self):
        _, checks, _ = run([site(BRIEF, "ADR-3", 4)], gate=None)
        self.assertEqual(checks, {})


if __name__ == "__main__":
    unittest.main()
