"""Differential and explicit counterexample tests over a disposable Neo4j."""
import os
import unittest

from experiments.graph_validation import Pilot, Change, Veto
from experiments.queries import SHARED_EVIDENCE


class GraphValidationTests(unittest.TestCase):
    def setUp(self):
        self.p=Pilot(os.environ.get("SUBSTRATE_EXPERIMENT_URI"))
        self.addCleanup(self.p.close)
        self.p.load([("a",True),("b",True),("c",False),("d",True)],
                    [("e",True),("f",False)],
                    [("r1","a","e"),("r2","a","e"),("r3","b","f"),("r4","c","e")])

    def expect(self,*ids):
        expected=frozenset(ids)
        self.assertEqual(self.p.findings,expected)
        self.assertEqual(self.p.full(),expected)
        self.assertEqual(self.p.rdf_findings(),expected)

    def test_absence_parallel_support_and_domain(self):
        self.expect("b","d")
        self.p.apply([Change("delete_link","r1",claim="a",evidence="e")])
        self.expect("b","d")
        self.p.apply([Change("delete_link","r2",claim="a",evidence="e")])
        self.expect("a","b","d")
        self.p.apply([Change("add_link","r5",claim="d",evidence="e")])
        self.expect("a","b")
        self.p.apply([Change("claim_active","c",True),Change("evidence_active","e",False)])
        self.expect("a","b","c","d")
        self.p.apply([Change("add_claim","new",True),Change("evidence_active","f",True)])
        self.expect("a","c","d","new")
        self.p.apply([Change("delete_claim","new"),Change("claim_active","a",False)])
        self.expect("c","d")
        self.p.apply([Change("delete_evidence","e")])
        self.expect("c","d")

    def test_shared_evidence_and_rollback(self):
        self.expect("b","d")
        self.assertEqual(self.p.query(SHARED_EVIDENCE),[{"a":"a","b":"c","shared":1}])
        with self.assertRaises(Veto):
            self.p.apply([Change("evidence_active","e",False)],reject_findings=True)
        self.expect("b","d")
        with self.assertRaises(ValueError):
            self.p.apply([Change("claim_active","a",False),
                          Change("delete_link","missing",claim="b",evidence="f")])
        self.expect("b","d")
        self.assertEqual(self.p.query("MATCH (n:SSPilot:Claim {id:'a'}) RETURN n.active AS active"),
                         [{"active":True}])
        self.p.apply([Change("add_link","r5",claim="d",evidence="e"),
                      Change("evidence_active","f",True)],reject_findings=True)
        self.expect()

    def test_raw_mutation_invalidates_cache(self):
        self.p.write("MATCH (n:SSPilot:Evidence {id:'e'}) SET n.active=false")
        with self.assertRaises(RuntimeError):
            self.p.apply([Change("claim_active","a",False)])
        self.p.findings=self.p.full()
        self.expect("a","b","d")


if __name__=="__main__":
    unittest.main()
