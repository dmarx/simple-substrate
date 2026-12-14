"""Optional native checked-update boundary; stock wheels fail closed."""
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from pyoxigraph import Store as NativeStore, Literal
from simple_substrate import (Store, CapabilityUnavailable, Rejected,
                              Missing, SubstrateError, NS, entity_iri)

HAS_NATIVE=callable(getattr(NativeStore,"checked_update",None))
P="urn:test:status"


class StockBoundary(unittest.TestCase):
    @unittest.skipIf(HAS_NATIVE,"patched binding installed")
    def test_missing_capability_poisons_transaction(self):
        with Store() as db:
            with self.assertRaises(SubstrateError):
                with db.transaction() as tx:
                    a=tx.create()
                    with self.assertRaises(CapabilityUnavailable):
                        tx.check("ASK {}",expect="true")
            with db.read() as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)


@unittest.skipUnless(HAS_NATIVE,"requires native checked_update")
class NativeChecks(unittest.TestCase):
    def test_veto_and_advisory_repair_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            cid=uuid4()
            with Store(path) as db:
                with db.transaction() as tx:
                    a=tx.create()
                    tx.set_values(a,P,["active"])
                    f=tx.introduce("abcd","Alice")
                    comp=tx.compose([f])
                    pin=tx.attach(a,"urn:test:quote",comp)
                q=f"SELECT ?s WHERE {{ ?s <{P}> \"inactive\" }}"
                generation=f"PREFIX ss: <{NS}> SELECT ?n WHERE {{ ss:store ss:generation ?n }}"
                with self.assertRaises(Rejected) as failure:
                    with db.transaction(id=cid) as tx:
                        tx.set_values(a,P,["inactive"])
                        g=tx.introduce("!","Bob")
                        candidate=tx.replace(comp,2,2,[g])
                        ref=tx.attach(a,"urn:test:quote",candidate)
                        tx.check(q,expect="empty")
                        tx.check(generation)
                        self.assertIsNone(tx.results)
                self.assertFalse(tx.accepted)
                self.assertEqual(tx.results,failure.exception.results)
                self.assertEqual(tx.results[0],(["s"],[[entity_iri(a)]]))
                self.assertEqual(tx.results[1],(["n"],[[Literal(2)]]))
                with db.read() as r:
                    self.assertEqual(r.generation,1)
                    self.assertIsNone(r.find_commit(cid))
                    self.assertEqual(r.material(pin).text,"abcd")
                    with self.assertRaises(Missing):r.entity(ref)
                    with self.assertRaises(Missing):r.composition(candidate)
                    with self.assertRaises(Missing):r.fragment(g.fragment)
                # Same UUID can be reused because rejected commit never existed.
                with db.transaction(id=cid) as tx:
                    tx.set_values(a,P,["inactive"])
                    g=tx.introduce("!","Bob")
                    candidate=tx.replace(comp,2,2,[g])
                    ref=tx.attach(a,"urn:test:quote",candidate)
                    tx.check(q)
                self.assertTrue(tx.accepted)
                self.assertEqual(tx.results[0],(["s"],[[entity_iri(a)]]))
                with db.transaction() as tx:
                    tx.set_values(a,P,["active"])
                    tx.check(q,expect="empty")
                self.assertTrue(tx.accepted)
                self.assertEqual(tx.results[0],(["s"],[]))
                db.flush()
            with Store(path) as db:
                with db.read() as r:
                    self.assertEqual(r.generation,3)
                    self.assertEqual(r.find_commit(cid).generation,2)
                    self.assertEqual(r.material(ref).text,"ab!cd")
                    self.assertEqual(r.material(pin).text,"abcd")
                with db.read(at=2) as r:self.assertEqual(r.values(a,P),frozenset([Literal("inactive")]))

    def test_checked_noop_and_late_mutation(self):
        with Store() as db:
            with db.transaction() as tx:
                tx.check("ASK { ?s <urn:test:status> 'active' }",expect="true")
                a=tx.create();tx.set_values(a,P,["active"])
            self.assertTrue(tx.accepted)
            with db.transaction() as tx:
                tx.check("ASK {}",expect="true")
            self.assertTrue(tx.accepted)
            self.assertEqual(tx.results,(True,))
            with self.assertRaises(Rejected):
                with db.transaction() as tx:tx.check("ASK {}",expect="false")
            with db.read() as r:self.assertEqual(r.generation,1)

    def test_error_fail_stop_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db";cid=uuid4()
            with Store(path) as db:
                with self.assertRaises(SyntaxError):
                    with db.transaction(id=cid) as tx:
                        a=tx.create()
                        tx.check("not a SPARQL query")
                self.assertIsNone(tx.accepted)
                with self.assertRaises(SubstrateError):
                    with db.read():pass
            with Store(path) as db, db.read() as r:
                self.assertEqual(r.generation,0)
                self.assertIsNone(r.find_commit(cid))
                with self.assertRaises(Missing):r.entity(a)

if __name__=="__main__":unittest.main()
