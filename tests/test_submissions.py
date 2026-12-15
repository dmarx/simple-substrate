# tests/test_submissions.py
"""Submission file and PR-shape rules; no native binding needed."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from submissions import SubmissionError, submission_id, load, compare, check_integration

A="0b7a4c1e-0000-4000-8000-00000000000a"
B="0b7a4c1e-0000-4000-8000-00000000000b"


def body(id:str,extra:str="")->bytes:
    return json.dumps({"id":id,"reason":"r"+extra}).encode()


class SubmissionId(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(submission_id(A+".json",body(A)),A)

    def test_rejects_non_json_name(self):
        with self.assertRaisesRegex(SubmissionError,"not a .json"):submission_id(A+".txt",body(A))

    def test_rejects_non_uuid_name(self):
        with self.assertRaisesRegex(SubmissionError,"not a UUID"):submission_id("OBS-006.json",body(A))

    def test_rejects_noncanonical_name(self):
        with self.assertRaisesRegex(SubmissionError,"canonical"):submission_id(A.upper()+".json",body(A))

    def test_rejects_id_mismatch(self):
        with self.assertRaisesRegex(SubmissionError,"does not match"):submission_id(A+".json",body(B))

    def test_rejects_invalid_json(self):
        with self.assertRaisesRegex(SubmissionError,"not JSON"):submission_id(A+".json",b"{")


class Load(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.record=Path(self.tmp.name)

    def tearDown(self):self.tmp.cleanup()

    def test_absent_directory_is_empty(self):
        self.assertEqual(load(self.record),{})

    def test_loads_many(self):
        d=self.record/"submitted";d.mkdir()
        (d/(A+".json")).write_bytes(body(A));(d/(B+".json")).write_bytes(body(B))
        self.assertEqual(sorted(load(self.record)),[A,B])

    def test_legacy_pending_is_rejected(self):
        (self.record/"pending").mkdir()
        with self.assertRaisesRegex(SubmissionError,"pending/ is no longer read"):load(self.record)

    def test_directory_inside_submitted_is_rejected(self):
        (self.record/"submitted"/A).mkdir(parents=True)
        with self.assertRaisesRegex(SubmissionError,"unexpected directory"):load(self.record)


class Compare(unittest.TestCase):
    def test_classifies(self):
        c=compare({A:body(A),B:body(B)},{A:body(A,"x"),"c":b"",})
        self.assertEqual((c.added,c.changed,c.withdrawn,c.unchanged),(["c"],[A],[B],[]))
        self.assertEqual(c.touched,[A,"c"])

    def test_unchanged(self):
        c=compare({A:body(A)},{A:body(A)})
        self.assertEqual((c.unchanged,c.touched),([A],[]))


class Integration(unittest.TestCase):
    def test_submitted_contribution_integrates(self):
        check_integration(A,compare({A:body(A),B:body(B)},{B:body(B)}),{A:body(A),B:body(B)},body(A))

    def test_direct_integration_without_submission(self):
        check_integration(A,compare({B:body(B)},{B:body(B)}),{B:body(B)},body(A))

    def test_submission_must_be_removed(self):
        with self.assertRaisesRegex(SubmissionError,"still in submitted"):
            check_integration(A,compare({A:body(A)},{A:body(A)}),{A:body(A)},body(A))

    def test_archive_must_match_submission(self):
        with self.assertRaisesRegex(SubmissionError,"differs from its submission"):
            check_integration(A,compare({A:body(A)},{}),{A:body(A)},body(A,"edited"))

    def test_cannot_add_submissions(self):
        with self.assertRaisesRegex(SubmissionError,"cannot also add"):
            check_integration(A,compare({},{B:body(B)}),{},body(A))

    def test_cannot_withdraw_others(self):
        with self.assertRaisesRegex(SubmissionError,"cannot withdraw other"):
            check_integration(A,compare({A:body(A),B:body(B)},{}),{A:body(A),B:body(B)},body(A))


if __name__=="__main__":unittest.main()
