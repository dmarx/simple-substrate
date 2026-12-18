# experiments/path-queries/test_rdf12_probe.py
"""Probe: does the installed pyoxigraph support RDF 1.2 reifiers well enough for WS-022's arm A2?

Each test states one capability that the reifier representation needs. They
describe the installed binding, not Simple Substrate. The snapshot test pins
the known gap in our own code: transport.snapshot rejects triple terms.
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import pyoxigraph as ox

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

P = "PREFIX : <http://e/> PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
DATA = """PREFIX : <http://e/>
:a :supersededBy :b ~ :r1 {| :status "live" ; :line 3 |} .
:b :supersededBy :c ~ :r2 {| :status "live" |} .
:b :supersededBy :c ~ :r2b {| :status "live" ; :note "parallel" |} .
:c :supersededBy :d ~ :r3 {| :status "live" |} .
:r1 :citedBy :r3 .
"""


def values(result, var):
    return {str(row[var].value) for row in result}


class ReifierProbe(unittest.TestCase):
    def setUp(self):
        self.store = ox.Store()
        self.store.load(input=DATA, format=ox.RdfFormat.TURTLE)

    def q(self, text):
        return self.store.query(P + text)

    def test_turtle_reifier_syntax_asserts_the_triple_and_names_the_reifier(self):
        self.assertTrue(self.q("ASK { :a :supersededBy :b . :r1 rdf:reifies <<( :a :supersededBy :b )>> }"))

    def test_property_path_follows_asserted_edges(self):
        self.assertEqual(values(self.q("SELECT ?x WHERE { :a :supersededBy+ ?x }"), "x"),
                         {"http://e/b", "http://e/c", "http://e/d"})

    def test_parallel_reifiers_of_one_triple_are_distinct(self):
        self.assertEqual(values(self.q("SELECT ?r WHERE { ?r rdf:reifies <<( :b :supersededBy :c )>> }"), "r"),
                         {"http://e/r2", "http://e/r2b"})

    def test_reifier_properties_are_reachable_along_a_path(self):
        rows = self.q("SELECT ?l WHERE { :a :supersededBy* ?x . ?x :supersededBy ?y ~ ?r . ?r :line ?l }")
        self.assertEqual(values(rows, "l"), {"3"})

    def test_reifiers_can_be_the_subject_of_meta_assertions(self):
        self.assertTrue(self.q("ASK { :r1 :citedBy ?r . ?r rdf:reifies <<( :c :supersededBy :d )>> }"))

    def test_retiring_the_last_live_reifier_removes_the_edge_but_keeps_the_reifier(self):
        # The keep-while-any-live-reifier rule is ours to maintain; the engine only stores what we assert.
        self.store.update(P + 'DELETE DATA { :c :supersededBy :d . :r3 :status "live" } ; INSERT DATA { :r3 :status "retired" }')
        self.assertEqual(values(self.q("SELECT ?x WHERE { :a :supersededBy+ ?x }"), "x"), {"http://e/b", "http://e/c"})
        self.assertTrue(self.q('ASK { :r3 rdf:reifies <<( :c :supersededBy :d )>> ; :status "retired" }'))

    def test_n_quads_serializes_triple_terms(self):
        dump = self.store.dump(format=ox.RdfFormat.N_QUADS).decode()
        self.assertIn("<<( <http://e/c> <http://e/supersededBy> <http://e/d> )>>", dump)

    @unittest.skipUnless(callable(getattr(ox.Store, "checked_update", None)), "needs the patched checked_update binding")
    def test_checked_update_accepts_triple_terms_and_rejects_by_path_check(self):
        with TemporaryDirectory() as tmp:
            store = ox.Store(tmp)
            accepted, _ = store.checked_update(P + 'INSERT DATA { :a :supersededBy :b ~ :r1 {| :status "live" |} }',
                                               [(P + "ASK { ?r rdf:reifies <<( :a :supersededBy :b )>> }", "true")])
            self.assertTrue(accepted)
            accepted, _ = store.checked_update(P + "INSERT DATA { :b :supersededBy :a ~ :r2 }",
                                               [(P + "ASK { :a :supersededBy+ :a }", "false")])
            self.assertFalse(accepted, "a candidate creating a supersession cycle must be rejected")

    def test_our_snapshot_rejects_triple_terms_today(self):
        # snapshot() scans with view.query and rejects the term before it reads anything else,
        # so a bare view over this store is enough to show the gap.
        from luria_sdk.transport import snapshot
        view = type("View", (), {"query": lambda _, text: self.store.query(text)})()
        with self.assertRaisesRegex(ValueError, "unsupported RDF terms"):
            snapshot(view)


if __name__ == "__main__":
    print("pyoxigraph", ox.__version__)
    unittest.main(verbosity=2)
