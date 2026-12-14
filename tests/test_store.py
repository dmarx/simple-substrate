import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from pyoxigraph import Literal,NamedNode
from fancydoc import (Fragment,FragmentAddress,CompositionAddress,Interval,
    Selection,from_fragment,from_composition,materialize,replace_range,
    MaterialChange,Placement,MaterialRange,TraceStep,Conflict as MaterialConflict,
    UnavailableMaterial,MaterialError)
from simple_substrate import Store,Conflict,Missing,SubstrateError,Assertion,MaterialReference,entity_iri,NS

P="urn:test:supports"
TITLE="urn:test:title"
ROLE="urn:test:rationale"


class StoreTests(unittest.TestCase):
    def test_identity_parallel_and_meta_assertions(self):
        with Store() as db:
            with db.transaction() as t:
                a,b=t.create(),t.create()
                x,y=t.connect(a,P,b),t.connect(a,P,b)
                z=t.connect(x,"urn:test:reviews",y)
                t.set_values(x,TITLE,["first",7,True])
                self.assertEqual(t.entity(z),Assertion(z,x,NamedNode("urn:test:reviews"),y))
                self.assertEqual(t.values(x,TITLE),frozenset([Literal("first"),Literal(7),Literal(True)]))
            with db.read() as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(r.entity(x),Assertion(x,a,NamedNode(P),b))
                rows=r.query(f"PREFIX ss: <{NS}> SELECT ?a WHERE {{ ?a a ss:Assertion ; ss:source {entity_iri(a)} ; ss:predicate <{P}> ; ss:target {entity_iri(b)} . }}")
                self.assertEqual({row["a"] for row in rows},{entity_iri(x),entity_iri(y)})
                self.assertTrue(r.query(f"ASK {{ {entity_iri(z)} ?p ?o }}"))
            with db.transaction() as t:t.set_values(x,TITLE,[])
            with db.read() as r:self.assertEqual(r.values(x,TITLE),frozenset())

    def test_material_atomic_pin_and_reuse(self):
        with Store() as db:
            f=Fragment.introduce("a😀é\nβ",("Alice","Bob"),source="urn:source:1")
            comp=uuid4()
            with db.transaction() as t:
                owner=t.create()
                a=t.apply(materialize(from_fragment(f)+from_fragment(f),comp,new_fragments=(f,)))
                pin=t.attach(owner,ROLE,Selection(a,(Interval(1,3),Interval(6,8))))
                self.assertEqual(t.material(pin).render(t),"😀é😀é")
            with db.read() as r:
                old=r.current(comp)
                self.assertEqual(r.fragment(f.id),f)
                self.assertEqual(r.material(pin).render(r),"😀é😀é")
            g=Fragment.introduce("prefix ","Carol")
            with db.transaction() as t:
                b=t.apply(replace_range(old,0,0,from_fragment(g),new_fragments=(g,)))
                new=t.attach(owner,ROLE,b)
            with db.read() as r:
                self.assertEqual(r.head(comp),2)
                self.assertEqual(r.composition(a),old)
                self.assertEqual(r.material(pin).render(r),"😀é😀é")
                self.assertEqual(r.material(new).render(r),"prefix "+f.text*2)
                self.assertEqual(r.current(comp).placements[1:],old.placements)
                self.assertEqual(r.entity(pin),MaterialReference(pin,owner,NamedNode(ROLE),a,(Interval(1,3),Interval(6,8))))
                rows=r.query(f"PREFIX ss: <{NS}> SELECT ?f WHERE {{ ?f a ss:Fragment }}")
                self.assertEqual(len(rows),2)

    def test_history_lineage_and_stale(self):
        with Store() as db:
            f=Fragment.introduce("abcdef","A")
            c,d=uuid4(),uuid4()
            with db.transaction() as t:
                a=t.apply(materialize(from_fragment(f),c,new_fragments=(f,)))
                b=t.apply(materialize(from_composition(t.composition(a))[1:4],d))
                owner=t.create()
                ref=t.attach(owner,ROLE,b)
            with db.read() as r:
                self.assertEqual(r.material(ref).render(r),"bcd")
                self.assertEqual(r.composition(b).placements[0].lineage[0].address,a)
                self.assertEqual(r.generation,1)
            with self.assertRaises(MaterialConflict):
                with db.transaction() as t:t.apply(MaterialChange(c,None,(),()))
            with db.read() as r:self.assertEqual(r.generation,1)

    def test_rollback_and_caught_failure_poison(self):
        with Store() as db:
            a=uuid4();c=uuid4()
            f=Fragment.introduce("x","A")
            with self.assertRaises(RuntimeError):
                with db.transaction() as t:
                    t.create(id=a)
                    t.apply(materialize(from_fragment(f),c,new_fragments=(f,)))
                    raise RuntimeError("abort")
            with db.read() as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)
                with self.assertRaises(UnavailableMaterial):r.fragment(f.id)
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:
                    t.create(id=a)
                    try:t.connect(a,P,uuid4())
                    except Missing:pass
            with db.read() as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)

    def test_immutable_descriptor_and_bounds(self):
        with Store() as db:
            f=Fragment.introduce("abcd","A");c=uuid4()
            with db.transaction() as t:
                a=t.apply(materialize(from_fragment(f),c,new_fragments=(f,)))
                owner=t.create()
            with db.read() as r:p=r.composition(a).placements[0]
            forged=Placement(p.id,MaterialRange(f.id,Interval(0,2)))
            with self.assertRaises(MaterialConflict):
                with db.transaction() as t:t.apply(MaterialChange(c,1,(),(forged,)))
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.attach(owner,ROLE,Selection(a,(Interval(0,5),)))
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.set_values(owner,NS+"source",["counterfeit"])
            with db.read() as r:self.assertEqual(r.head(c),1)

    def test_reopen_empty_and_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            c=uuid4()
            with Store(path) as db:
                with db.transaction() as t:
                    a=t.create();b=t.create()
                    t.set_values(a,TITLE,["雪\n\t\"\\😀"])
                    x=t.connect(a,P,b)
                    address=t.apply(MaterialChange(c,None,(),()))
                    ref=t.attach(x,ROLE,address)
                with db.transaction() as t:t.set_values(a,TITLE,["雪\n\t\"\\😀"])
                db.flush()
            with Store(path) as db, db.read() as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(r.values(a,TITLE),frozenset([Literal("雪\n\t\"\\😀")]))
                self.assertEqual(r.material(ref).render(r),"")
                self.assertEqual(r.entity(x).target,b)
                self.assertEqual(r.composition(address).placements,())

    def test_scope_not_transferable(self):
        with Store() as db:
            with db.transaction() as t:
                a=t.create()
                with ThreadPoolExecutor(max_workers=1) as pool:
                    with self.assertRaises(SubstrateError):pool.submit(t.entity,a).result()
                    with self.assertRaises(SubstrateError):pool.submit(t.create).result()
                self.assertEqual(t.entity(a).id,a)
            with db.read() as r:self.assertEqual(r.generation,1)

    def test_uncertain_acknowledgement_requires_reopen(self):
        # Fault injection at the commit boundary: the real update succeeds
        # but the caller observes an error. Do not infer rollback.
        class LostAck:
            def __init__(self,db):self.db=db
            def __getattr__(self,k):return getattr(self.db,k)
            def update(self,query):
                self.db.update(query)
                raise OSError("simulated lost acknowledgement")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            id=uuid4()
            with Store(path) as db:
                db._db=LostAck(db._db)
                with self.assertRaises(OSError):
                    with db.transaction() as t:t.create(id=id)
                with self.assertRaises(SubstrateError):
                    with db.read():pass
            with Store(path) as db, db.read() as r:
                self.assertEqual(r.entity(id).id,id)
                self.assertEqual(r.generation,1)

    def test_scopes_and_serialized_writers(self):
        with Store() as db:
            with db.transaction() as t:
                a=t.create()
                with self.assertRaises(SubstrateError):t.query("ASK {}")
                with self.assertRaises(SubstrateError):
                    with db.read():pass
            with self.assertRaises(SubstrateError):t.entity(a)
            def writer(i):
                with db.transaction() as tx:
                    id=tx.create();tx.set_values(id,TITLE,[i]);return id
            with ThreadPoolExecutor(max_workers=4) as pool:
                ids=list(pool.map(writer,range(16)))
            with db.read() as r:
                self.assertEqual(r.generation,17)
                self.assertEqual(len(set(ids)),16)
                for i,id in enumerate(ids):self.assertEqual(r.values(id,TITLE),frozenset([Literal(i)]))


if __name__=="__main__":unittest.main()
