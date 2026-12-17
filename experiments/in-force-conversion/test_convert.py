# experiments/in-force-conversion/test_convert.py
"""Converted in-force semantics, on a synthetic legacy inventory (no Luria needed).

Each case pairs a legacy rule with the native check that replaces it: the
converted record decides citability per scheme in its own check query, and
an acknowledgement is data that query reads, bounded by the record's clock.
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert  # noqa: E402
from simple_substrate import Store  # noqa: E402

CONFIG = {"CLAIM": {"active": "Active", "also_citable": []},
          "QUESTION": {"active": "Open", "also_citable": ["Answered"]}}
DOCS = [
    {"code": "CLAIM-1", "scheme": "CLAIM", "status": "Active", "path": "record/claims.d/CLAIM-1.md"},
    {"code": "CLAIM-2", "scheme": "CLAIM", "status": "Superseded", "path": "record/claims.d/CLAIM-2.md"},
    {"code": "CLAIM-3", "scheme": "CLAIM", "status": "Proposed", "path": "record/claims.d/CLAIM-3.md"},
    {"code": "QUESTION-1", "scheme": "QUESTION", "status": "Answered", "path": "record/questions.d/QUESTION-1.md"},
]
A = "record/claims.d/CLAIM-1.md"          # an entry that cites
B = ".claude/briefs/worker.md"             # a file that is not an entry


def ann(path, line, codes, kind="inactive-ok", scope="file", lines=(), until=None, problem=None):
    return {"path": path, "line": line, "kind": kind, "scope": scope, "lines": list(lines),
            "codes": list(codes), "reason": "r", "until": until, "problem": problem}


def run(sites, anns, as_of="2026-12-17", gate=None):
    inputs = {"config": CONFIG, "docs": DOCS, "sites": sites, "annotations": anns, "as_of": as_of}
    with TemporaryDirectory() as tmp, Store(Path(tmp) / "db") as db:
        convert.convert(db, inputs, gate=gate)
        with db.read() as r:
            checks = convert.checks(r)
            return {name: convert.findings(r, q) for name, q in checks.items()}


class ConvertTest(unittest.TestCase):
    def test_citability_is_configured_per_scheme(self):
        sites = [{"path": A, "code": c, "line": 3} for c in ("CLAIM-2", "CLAIM-3", "QUESTION-1")]
        got = run(sites, [])["retired-citations"]
        # Superseded and Proposed claims are not citable; an Answered question is (also_citable).
        self.assertEqual(got, {(A, "CLAIM-2", 3), (A, "CLAIM-3", 3)})

    def test_a_file_acknowledgement_excuses_every_line_of_its_file_only(self):
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}, {"path": A, "code": "CLAIM-2", "line": 9},
                 {"path": B, "code": "CLAIM-2", "line": 1}]
        got = run(sites, [ann(A, 1, ["CLAIM-2"])])["retired-citations"]
        self.assertEqual(got, {(B, "CLAIM-2", 1)})

    def test_a_line_acknowledgement_covers_only_its_lines(self):
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}, {"path": A, "code": "CLAIM-2", "line": 9}]
        got = run(sites, [ann(A, 2, ["CLAIM-2"], scope="line", lines=[2, 3])])["retired-citations"]
        self.assertEqual(got, {(A, "CLAIM-2", 9)})

    def test_malformed_and_other_codes_excuse_nothing(self):
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}]
        got = run(sites, [ann(A, 1, ["CLAIM-2"], problem="bad"), ann(A, 1, ["CLAIM-3"])])["retired-citations"]
        self.assertEqual(got, {(A, "CLAIM-2", 3)})

    def test_a_mention_excuses_like_an_acknowledgement(self):
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}]
        self.assertEqual(run(sites, [ann(A, 1, ["CLAIM-2"], kind="mention-ok")])["retired-citations"], set())

    def test_expiry_is_read_against_the_record_clock(self):
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}]
        anns = [ann(A, 1, ["CLAIM-2"], until="2026-12-17")]
        self.assertEqual(run(sites, anns, as_of="2026-12-17")["retired-citations"], set())  # the date itself still counts
        self.assertEqual(run(sites, anns, as_of="2026-12-18")["retired-citations"], {(A, "CLAIM-2", 3)})

    def test_a_local_gate_is_its_own_check(self):
        gate = {"name": "retired-in-working-documents", "statuses": ["Superseded"], "prefixes": [".claude/briefs/"]}
        sites = [{"path": A, "code": "CLAIM-2", "line": 3}, {"path": B, "code": "CLAIM-2", "line": 1},
                 {"path": B, "code": "CLAIM-3", "line": 2}]
        got = run(sites, [], gate=gate)
        # Only a Superseded entry cited from a gated path; a Proposed one is not the gate's business.
        self.assertEqual(got["retired-in-working-documents"], {(B, "CLAIM-2", 1)})
        self.assertEqual(len(got["retired-citations"]), 3)


if __name__ == "__main__":
    unittest.main()
