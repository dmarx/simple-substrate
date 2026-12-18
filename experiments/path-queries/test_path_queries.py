# experiments/path-queries/test_path_queries.py
"""Every arm answers F1 to F4 exactly as the oracle, which answers a hand-built fixture as worked out by hand (WS-022).

The fixture holds what a walk can get wrong: a supersession cycle, a
retired assertion (F5), a retired assertion beside a parallel live one, an
ARG that is Rejected, and relations a walk must not cross into.
Run: python -I experiments/path-queries/test_path_queries.py
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus  # noqa: E402
import oracle  # noqa: E402
from sql_arms import SQL_ARMS  # noqa: E402
from oxigraph_arms import ARMS  # noqa: E402

DOCS = {
    "CLAIM-1": ("CLAIM", "Superseded"), "CLAIM-2": ("CLAIM", "Superseded"), "CLAIM-3": ("CLAIM", "Proposed"),
    "CLAIM-4": ("CLAIM", "Active"), "CLAIM-5": ("CLAIM", "Active"), "CLAIM-6": ("CLAIM", "Active"),
    "THEORY-1": ("THEORY", "Active"), "THEORY-2": ("THEORY", "Active"), "TERM-1": ("TERM", "Active"),
    "LIT-1": ("LIT", "Read"), "LIT-2": ("LIT", "Read"), "LIT-3": ("LIT", "Read"),
    "ARG-1": ("ARG", "Active"), "ARG-2": ("ARG", "Rejected"),
    "NOTE-1": ("NOTE", "Superseded"), "NOTE-2": ("NOTE", "Superseded"),
}
EDGES = [  # (source, field, target, live)
    ("CLAIM-1", "superseded_by", "CLAIM-2", True), ("CLAIM-2", "superseded_by", "CLAIM-3", True),
    ("CLAIM-3", "superseded_by", "CLAIM-4", False),
    ("NOTE-1", "superseded_by", "NOTE-2", True), ("NOTE-2", "superseded_by", "NOTE-1", True),
    ("CLAIM-4", "rests_on", "CLAIM-5", True),
    ("CLAIM-5", "rests_on", "CLAIM-6", False), ("CLAIM-5", "rests_on", "CLAIM-6", True),
    ("CLAIM-6", "rests_on", "CLAIM-1", False),
    ("ARG-1", "concludes", "CLAIM-4", True), ("ARG-1", "rests_on", "CLAIM-6", True),
    ("ARG-2", "concludes", "CLAIM-5", True), ("ARG-2", "rests_on", "CLAIM-1", True),
    ("CLAIM-1", "grounds", "THEORY-1", True), ("CLAIM-2", "uses", "TERM-1", True),
    ("THEORY-1", "presupposes", "THEORY-2", True),
    ("LIT-1", "extends", "LIT-2", True), ("LIT-2", "extends", "LIT-3", True),
    ("THEORY-1", "corrects", "THEORY-2", True),
]
FIXTURE = corpus.Corpus(DOCS, tuple((f"a{i}", s, f, t, live) for i, (s, f, t, live) in enumerate(EDGES)))

EXPECTED = {
    "F1-supersession": {("CLAIM-1", "CLAIM-2"), ("CLAIM-1", "CLAIM-3"), ("CLAIM-2", "CLAIM-3"),
                        ("NOTE-1", "NOTE-2"), ("NOTE-1", "NOTE-1"), ("NOTE-2", "NOTE-1"), ("NOTE-2", "NOTE-2")},
    "F2-reliance": {"CLAIM-5": 1, "CLAIM-6": 3, "THEORY-1": 2, "THEORY-2": 3, "TERM-1": 1, "CLAIM-1": 1},
    "F3-lines": {("LIT-1", "LIT-2"), ("LIT-1", "LIT-3"), ("LIT-2", "LIT-3"), ("THEORY-1", "THEORY-2")},
    "F4-argument": {("CLAIM-4", "CLAIM-5"), ("CLAIM-4", "CLAIM-6"), ("CLAIM-5", "CLAIM-6")},
}


class OracleTest(unittest.TestCase):
    def test_features_match_hand_answers(self):
        self.assertEqual(oracle.features(FIXTURE), EXPECTED)

    def test_supersession_profile(self):
        p = oracle.supersession_profile(FIXTURE)
        self.assertEqual((p["successions"], p["retired_successor_pairs"], p["cycles"]), (4, 3, 2))


class CorpusTest(unittest.TestCase):
    def test_scale_makes_disjoint_copies(self):
        big = corpus.scale(FIXTURE, 3)
        self.assertEqual(len(big.docs), 3 * len(DOCS))
        self.assertEqual(len(oracle.closure(big.held(("superseded_by",)))), 3 * len(EXPECTED["F1-supersession"]))

    def test_plant_retires_and_keeps_parallels(self):
        planted = corpus.plant(FIXTURE, every=2)
        retired = [a for a in planted.assertions if not a[4]]
        self.assertTrue(any(a[0] + "-parallel" in {b[0] for b in planted.assertions} for a in retired))
        self.assertLess(len(planted.held(corpus.RELIANCE + ("superseded_by",) + corpus.LINES + ("concludes",))),
                        len(FIXTURE.held(corpus.RELIANCE + ("superseded_by",) + corpus.LINES + ("concludes",))))


class ArmsTest(unittest.TestCase):
    def check(self, data):
        want = oracle.features(data)
        for arm in ARMS + SQL_ARMS:
            built = arm(data)
            for feature, answer in want.items():
                with self.subTest(arm=arm.name, feature=feature):
                    self.assertEqual(built.run(feature), answer)

    def test_fixture(self):
        self.check(FIXTURE)

    def test_planted_and_scaled(self):
        self.check(corpus.plant(corpus.scale(FIXTURE, 3), every=3))


if __name__ == "__main__":
    unittest.main()
