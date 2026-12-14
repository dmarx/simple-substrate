import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from pyoxigraph import Literal,NamedNode
from simple_substrate import (Store,Conflict,Missing,SubstrateError,Assertion,
    MaterialReference,entity_iri,NS,Fragment,FragmentAddress,CompositionAddress,
    Selection,Interval,Origin)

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

    def test_native_fragment_and_exact_material(self):
        with Store() as db:
            comp=uuid4()
            with db.transaction() as t:
                owner=t.create()
                f=t.introduce("a😀é\nβ",("Alice","Bob"),source="urn:source:1")
                direct=t.attach(owner,ROLE,Selection(f,(Interval(1,3),)))
                a=t.compose([f,f],id=comp)
                pin=t.attach(owner,ROLE,Selection(a,(Interval(1,3),Interval(6,8))))
                self.assertEqual(t.material(direct).text,"😀é")
                self.assertEqual(t.material(pin).text,"😀é😀é")
                spans=t.material(pin).spans
                self.assertEqual([s.interval for s in spans],[Interval(1,3)]*2)
                self.assertNotEqual(spans[0].occurrence.placement,spans[1].occurrence.placement)
            with db.read() as r:
                old=r.current(comp)
                self.assertEqual(r.fragment(f.fragment),Fragment(f.fragment,"a😀é\nβ",("Alice","Bob"),"urn:source:1"))
            with db.transaction() as t:
                g=t.introduce("prefix ","Carol")
                b=t.replace(a,0,0,[g])
                new=t.attach(owner,ROLE,b)
            with db.read() as r:
                self.assertEqual(r.head(comp),2)
                self.assertEqual(r.composition(a),old)
                self.assertEqual(r.material(pin).text,"😀é😀é")
                self.assertEqual(r.material(new).text,"prefix "+"a😀é\nβ"*2)
                self.assertEqual(r.current(comp).placements[1:],old.placements)
                self.assertEqual(r.entity(pin),MaterialReference(pin,owner,NamedNode(ROLE),a,(Interval(1,3),Interval(6,8))))
                rows=r.query(f"PREFIX ss: <{NS}> SELECT ?f WHERE {{ ?f a ss:Fragment }}")
                self.assertEqual(len(rows),2)

    def test_immediate_origin_split_and_stale(self):
        with Store() as db:
            with db.transaction() as t:
                f=t.introduce("abcdef","A")
                a=t.compose([f])
                b=t.compose([Selection(a,(Interval(1,4),))])
                p=t.composition(a).placements[0]
                self.assertEqual(t.composition(b).placements[0].origin,Origin(a,p.id,Interval(1,4)))
            with db.transaction() as t:
                g=t.introduce("!","B")
                c=t.replace(a,2,4,[g])
            with db.read() as r:
                self.assertEqual(r.resolve(b).text,"bcd")
                self.assertEqual(r.resolve(c).text,"ab!ef")
                first,middle,last=r.composition(c).placements
                self.assertEqual(first.origin,Origin(a,p.id,Interval(0,2)))
                self.assertEqual(last.origin,Origin(a,p.id,Interval(4,6)))
                self.assertIsNone(middle.origin)
                self.assertNotEqual(first.id,p.id)
                self.assertNotEqual(first.id,last.id)
                self.assertEqual(r.resolve(a).text,"abcdef")
            with self.assertRaises(Conflict):
                with db.transaction() as t:t.replace(a,0,1,[])
            with db.read() as r:self.assertEqual(r.generation,2)

    def test_rollback_and_caught_failure_poison(self):
        with Store() as db:
            a,c,f=uuid4(),uuid4(),uuid4()
            with self.assertRaises(RuntimeError):
                with db.transaction() as t:
                    t.create(id=a)
                    address=t.introduce("x","A",id=f)
                    t.compose([address],id=c)
                    raise RuntimeError("abort")
            with db.read() as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)
                with self.assertRaises(Missing):r.fragment(f)
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:
                    t.create(id=a)
                    try:t.connect(a,P,uuid4())
                    except Missing:pass
            with db.read() as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)

    def test_immutable_identity_and_bounds(self):
        with Store() as db:
            with db.transaction() as t:
                f=t.introduce("abcd","A")
                a=t.compose([f])
                owner=t.create()
                self.assertEqual(t.introduce("abcd","A",id=f.fragment),f)
            with self.assertRaises(Conflict):
                with db.transaction() as t:t.introduce("changed","A",id=f.fragment)
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.attach(owner,ROLE,Selection(a,(Interval(0,5),)))
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.compose([Selection(f,(Interval(0,5),))])
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.set_values(owner,NS+"source",["counterfeit"])
            with self.assertRaises(SubstrateError):
                with db.transaction() as t:t.introduce("x",["bad\x00"])
            with self.assertRaises(Conflict):
                with db.transaction() as t:t.compose([],id=a.composition)
            with db.read() as r:self.assertEqual(r.head(a.composition),1)

    def test_edit_oracle_and_detached_material(self):
        import random
        rng=random.Random(7)
        with Store() as db:
            with db.transaction() as t:
                f=t.introduce("aé😀","A")
                a=t.compose([f,f])
            # Independent per-character oracle for exact leaf correspondence.
            expected=[(f.fragment,i,c) for i,c in enumerate("aé😀")]*2
            for step in range(25):
                start=rng.randrange(len(expected)+1)
                end=rng.randrange(start,len(expected)+1)
                text=rng.choice(["x","雪😀",""])
                if start==end and not text:text="!"
                with db.transaction() as t:
                    g=t.introduce(text,"B")
                    a=t.replace(a,start,end,[g])
                expected[start:end]=[(g.fragment,i,c) for i,c in enumerate(text)]
                with db.read() as r:m=r.resolve(a)
                self.assertEqual(m.text,"".join(c for _,_,c in expected))
                actual=[(span.fragment,i) for span in m.spans for i in range(span.interval.start,span.interval.end)]
                self.assertEqual(actual,[(f,i) for f,i,_ in expected])
                self.assertEqual(sum(len(s.output) for s in m.spans),len(expected))

    def test_reopen_empty_and_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            c=uuid4()
            with Store(path) as db:
                with db.transaction() as t:
                    a=t.create();b=t.create()
                    t.set_values(a,TITLE,["雪\n\t\"\\😀"])
                    x=t.connect(a,P,b)
                    address=t.compose([],id=c)
                    empty=t.introduce("","A")
                    empty_ref=t.attach(x,ROLE,empty)
                    ref=t.attach(x,ROLE,address)
                with db.transaction() as t:t.set_values(a,TITLE,["雪\n\t\"\\😀"])
                db.flush()
            with Store(path) as db, db.read() as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(r.values(a,TITLE),frozenset([Literal("雪\n\t\"\\😀")]))
                self.assertEqual(r.material(ref).text,"")
                self.assertEqual(r.entity(x).target,b)
                self.assertEqual(r.composition(address).placements,())
                self.assertEqual(r.material(empty_ref).text,"")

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
