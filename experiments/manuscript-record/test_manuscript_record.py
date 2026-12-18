# experiments/manuscript-record/test_manuscript_record.py
"""The manuscript record builds, its checks find what they should, and each guard is fired (DP-008).

Slow: it builds the whole record once (several minutes). Run with the patched binding:

    python -m unittest experiments/manuscript-record/test_manuscript_record.py -v
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from simple_substrate import Rejected, Store  # noqa: E402
import build  # noqa: E402
from filing import live_assertion, observe  # noqa: E402


def by_check(results):
    return {c["check"]: c for c in results["checks"] if "check" in c}


def codes(check):
    """Entry codes a check reports; query results serialize literals in RDF syntax ("N-2")."""
    return sorted(row["code"].strip('"') for row in check["result"]["rows"])


def refused_rows(error):
    """Rows of the failing checks in a rejection. Rejected.results is positional and names no check,
    so a test identifies the guard that refused by the offending rows it reports."""
    return [{k: str(v.value) for k, v in zip(cols, row)} for cols, rows in error.results for row in rows]


class Profile(unittest.TestCase):
    def test_committed_profile_is_the_generated_one(self):
        import json
        import make_profile
        self.assertEqual(json.loads((HERE / "profile.json").read_text()), make_profile.profile())


class ManuscriptRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "record"
        cls.filer, cls.results = build.build(cls.db)
        cls.ids = cls.filer.ids
        cls.check = {c: str(cls.ids[c]) for c in ("K-1", "K-2", "K-3", "K-4", "K-5")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def named(self, results):
        return {k: by_check(results)[v] for k, v in self.check.items()}

    def test_checks_find_the_stale_citations_before_repair(self):
        before = self.named(self.results["before-repairs"])
        self.assertFalse(before["K-1"]["satisfied"])
        self.assertEqual(len(before["K-1"]["result"]["rows"]), 80)
        self.assertIn("CLAIM-1173", codes(before["K-1"]))
        for k in ("K-2", "K-3", "K-4", "K-5"):
            self.assertTrue(before[k]["satisfied"], k)

    def test_after_repair_only_owner_and_evidence_items_remain(self):
        after = self.named(self.results["strengthen"])
        self.assertTrue(self.results["strengthen"]["eligible"])
        self.assertTrue(after["K-1"]["satisfied"])
        self.assertTrue(after["K-2"]["satisfied"])
        self.assertTrue(after["K-3"]["satisfied"])
        self.assertEqual(codes(after["K-4"]), ["N-2", "N-3"])
        self.assertEqual(codes(after["K-5"]), ["C-REAL"])

    def test_guards_fire_on_sabotage(self):
        with Store(self.db) as store:
            self.filer.db = store
            f = self.filer
            # K-2: adopting a thesis whose premise is only filed is refused.
            entity = "urn:simple-substrate:v3:entity/{}".format
            with self.assertRaises(Rejected) as refused:
                f("sabotage/promote-GP-2", "promote-claim", {"entry": "GP-2"}, "Sabotage K-2", resolve=("entry",))
            self.assertIn({"c": entity(self.ids["GP-2"]), "p": entity(self.ids["C-1144W"])}, refused_rows(refused.exception))
            # K-3: pointing GP-3 back at the undivided TERM-167 is refused.
            with self.assertRaises(Rejected) as refused:
                f("sabotage/GP-3-uses", "repoint-claim-uses",
                  {"assertion": str(live_assertion(f, "GP-3", "uses", "T-Vpi")), "target": "TERM-167"},
                  "Sabotage K-3", resolve=("target",))
            self.assertIn({"c": entity(self.ids["GP-3"]), "x": entity(self.ids["TERM-167"])}, refused_rows(refused.exception))
            # GL-012 lives in the grammar: a proposal without its promotion condition is not accepted.
            with self.assertRaises(ValueError):
                f("sabotage/no-condition", "propose-claim", {"title": "t", "body": "b", "code": "X-1", "source": "s",
                  "voice": "claude", "role": "granted", "warrant": "interpretive"}, "Sabotage GL-012")
            # K-1 is advisory: a stale citation commits, and the check reports it.
            f("sabotage/stale", "restate-claim", {"entry": "CLAIM-582", "value": "Proposed"}, "Sabotage K-1",
              resolve=("entry",))
            k1 = by_check(observe(f))[self.check["K-1"]]
            self.assertEqual(codes(k1), ["CLAIM-582"])


if __name__ == "__main__":
    unittest.main()
