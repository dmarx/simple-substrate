import unittest
from simple_substrate import Store, Conflict, SubstrateError, NS, entity_iri
from pyoxigraph import Literal, Store as NativeStore

class Lifecycle(unittest.TestCase):
    def test_retirement_preserves_descriptor_and_history(self):
        with Store() as db:
            with db.transaction() as t:
                a=t.create();b=t.create();c=t.create()
                e=t.connect(a,"urn:test:p",b)
                meta=t.connect(c,"urn:test:comments",e)
                t.set_values(e,"urn:test:note",["old"])
                f=t.introduce("Original","Alice")
                ref=t.attach(a,"urn:test:body",f)
            with db.transaction() as t:
                t.retire(e);t.retire(ref)
                replacement=t.connect(a,"urn:test:p",c)
                new=t.attach(a,"urn:test:body",t.introduce("Correction","Bob"))
                self.assertTrue(t.entity(e).retired)
            with db.read() as r:
                self.assertTrue(r.entity(e).retired)
                self.assertEqual(r.entity(e).target,b)
                self.assertEqual(r.entity(meta).target,e)
                self.assertEqual(r.values(e,"urn:test:note"),frozenset([Literal("old")]))
                self.assertEqual(r.material(ref).text,"Original")
                self.assertEqual(r.material(new).text,"Correction")
                self.assertTrue(r.entity(ref).retired)
                q=f"SELECT ?a WHERE {{ ?a a <{NS}Assertion> ; <{NS}predicate> <urn:test:p> }}"
                self.assertEqual({row["a"] for row in r.query(q)},{entity_iri(replacement)})
                self.assertEqual(len(r.changes(2).removed),2)
            with db.read(at=1) as r:
                self.assertFalse(r.entity(e).retired)
                self.assertFalse(r.entity(ref).retired)
            with self.assertRaises(Conflict):
                with db.transaction() as t:t.retire(e)
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.retire(a)

    @unittest.skipUnless(hasattr(NativeStore,"checked_update"),"requires native binding")
    def test_veto_does_not_retire(self):
        from simple_substrate import Rejected
        with Store() as db:
            with db.transaction() as t:
                a=t.create();b=t.create();e=t.connect(a,"urn:test:p",b)
            with self.assertRaises(Rejected):
                with db.transaction() as t:
                    t.retire(e)
                    t.check("ASK {}",expect="false")
            with db.read() as r:
                self.assertFalse(r.entity(e).retired)
                self.assertEqual(r.generation,1)

if __name__=="__main__":unittest.main()
