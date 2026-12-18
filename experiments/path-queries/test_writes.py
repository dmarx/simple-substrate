# experiments/path-queries/test_writes.py
"""Every arm's checked writes keep every feature equal to the oracle, and refuse a supersession cycle (WS-022 measure 4).

The Oxigraph arms A1 and A2 need the forked binding's `checked_update`
and are skipped without it. A0 has no expressible cycle check, which is
itself a finding, so it is not given the cycle-making write.
Run: python -I experiments/path-queries/test_writes.py
"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus  # noqa: E402
import oracle  # noqa: E402
import writes  # noqa: E402
from oxigraph_arms import A0, A1, A2, SCOPED, Store  # noqa: E402
from sql_arms import SQL_ARMS, SQL_SCOPED  # noqa: E402
from test_path_queries import FIXTURE  # noqa: E402

CHECKED = callable(getattr(Store, "checked_update", None))
ACYCLIC = corpus.Corpus(FIXTURE.docs, tuple(a for a in FIXTURE.assertions if a[1:4] != ("NOTE-2", "superseded_by", "NOTE-1")))
CYCLE = ("connect", "w2", "CLAIM-5", "superseded_by", "CLAIM-1")
OPS = [
    ("connect", "w1", "CLAIM-3", "superseded_by", "CLAIM-5"),
    CYCLE,                                                   # CLAIM-1 > 2 > 3 > 5 > 1: refused
    ("retire", "a7"),                                        # last live CLAIM-5 rests_on CLAIM-6
    ("connect", "w3", "ARG-1", "rests_on", "CLAIM-5"),       # new argued_from (CLAIM-4, CLAIM-5)
    ("status", "ARG-1", "Rejected"),                         # ARG-1 draws no step any more
    ("retire", "a11"),                                       # ARG-2 concludes CLAIM-5, retired
    ("status", "ARG-2", "Active"),
    ("connect", "w4", "ARG-2", "concludes", "CLAIM-6"),      # argued_from (CLAIM-6, CLAIM-1)
    ("connect", "w5", "CLAIM-6", "rests_on", "CLAIM-5"),
    ("retire", "w4"),                                        # an active ARG's conclusion: argued_from goes
    ("connect", "w6", "CLAIM-1", "superseded_by", "CLAIM-2"),  # a parallel live assertion
    ("retire", "a0"),                                        # the relation stays: w6 still holds it
]


class WritesTest(unittest.TestCase):
    def run_ops(self, arm_class, ops):
        arm, mirror = arm_class(ACYCLIC), ACYCLIC
        for op in ops:
            accepted, mirror = writes.expect(mirror, op)
            with self.subTest(arm=arm_class.name, op=op):
                self.assertEqual(writes.perform(arm, op), accepted)
                self.assertEqual({f: arm.run(f) for f in oracle.features(mirror)}, oracle.features(mirror))

    def test_oracle_refuses_cycle(self):
        mirror = writes.apply(ACYCLIC, OPS[0])
        self.assertEqual(writes.expect(mirror, CYCLE), (False, mirror))

    def test_a0_unchecked(self):
        self.run_ops(A0, [op for op in OPS if op != CYCLE])

    @unittest.skipUnless(CHECKED, "needs the forked binding's checked_update")
    def test_oxigraph_checked(self):
        for arm in (A1, A2) + SCOPED:
            self.run_ops(arm, OPS)

    def test_sql_checked(self):
        for arm in SQL_ARMS + SQL_SCOPED:
            self.run_ops(arm, OPS)


if __name__ == "__main__":
    unittest.main()
