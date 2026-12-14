"""History uses the real embedded database, not a replay mock."""
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4
from pyoxigraph import NamedNode,Literal,Triple
from simple_substrate import Store,Conflict,Missing,SubstrateError,entity_iri,NS,Selection,Interval

P="urn:test:title"
R="urn:test:quote"

def snapshot(r):
    return frozenset(r.query(f"CONSTRUCT {{ ?s ?p ?o }} WHERE {{ ?s ?p ?o FILTER (?s != <{NS}store>) }}"))

class HistoryTests(unittest.TestCase):
    def test_exact_net_deltas_and_local_historical_reads(self):
        with Store() as db:
            with db.read() as r:before=snapshot(r)
            id=uuid4()
            with db.transaction(actor="Alice",message="introduce",id=id,expected_generation=0) as t:
                a,b=t.create(),t.create()
                x=t.connect(a,"urn:test:rel",b)
                t.set_values(a,P,["first",7])
                f=t.introduce("abcd","Alice")
                c=t.compose([f])
                ref=t.attach(x,R,c)
            with db.read() as r:
                one=snapshot(r)
                delta=r.changes(1)
                self.assertEqual(delta.added,one-before)
                self.assertEqual(delta.removed,before-one)
                self.assertEqual(r.commit(1).id,id)
                self.assertEqual(r.find_commit(id),r.commit(1))
                self.assertIsNone(r.find_commit(uuid4()))
                self.assertEqual(r.commit(1).actor,"Alice")
                self.assertEqual(r.commit(1).message,"introduce")
            with db.transaction(expected_generation=1) as t:
                t.set_values(a,P,["temporary"])
                t.set_values(a,P,["second",True])
                g=t.introduce("!","Bob")
                revised=t.replace(c,2,2,[g])
                new_ref=t.attach(a,R,revised)
            with db.read() as r:
                two=snapshot(r)
                self.assertEqual(r.changes(2).added,two-one)
                self.assertEqual(r.changes(2).removed,one-two)
                self.assertEqual(r.material(new_ref).text,"ab!cd")
                self.assertIsNone(r.commit(2).actor)
            with db.transaction() as t:t.set_values(a,P,["first",7])
            with db.read() as r:
                three=snapshot(r)
                self.assertEqual(r.changes(3).added,three-two)
                self.assertEqual(r.changes(3).removed,two-three)
                self.assertEqual(r.values(a,P),frozenset([Literal("first"),Literal(7)]))
            with db.read(at=0) as r:
                self.assertEqual(r.generation,0)
                with self.assertRaises(Missing):r.entity(a)
                with self.assertRaises(Missing):r.fragment(f.fragment)
                self.assertIsNone(r.head(c.composition))
            with db.read(at=1) as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(r.values(a,P),frozenset([Literal("first"),Literal(7)]))
                self.assertEqual(r.material(ref).text,"abcd")
                self.assertEqual(r.head(c.composition),1)
                with self.assertRaises(Missing):r.entity(new_ref)
                with self.assertRaises(Missing):r.composition(revised)
                with self.assertRaises(Missing):r.commit(2)
                with self.assertRaises(SubstrateError):r.query("ASK {}")
            with db.read(at=2) as r:
                self.assertEqual(r.values(a,P),frozenset([Literal("second"),Literal(True)]))
                self.assertEqual(r.material(ref).text,"abcd")
                self.assertEqual(r.material(new_ref).text,"ab!cd")
                self.assertEqual(r.head(c.composition),2)
            with db.read(at=3) as r:self.assertEqual(r.values(a,P),frozenset([Literal("first"),Literal(7)]))

    def test_noop_rollback_stale_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db";cid=uuid4()
            with Store(path) as db:
                with db.transaction(id=cid) as t:
                    a=t.create();t.set_values(a,P,["a"])
                with db.transaction() as t:
                    t.set_values(a,P,["b"])
                    t.set_values(a,P,["a"])
                with self.assertRaises(RuntimeError):
                    with db.transaction() as t:
                        t.set_values(a,P,["aborted"])
                        raise RuntimeError("abort")
                with self.assertRaises(Conflict):
                    with db.transaction(expected_generation=0):pass
                with self.assertRaises(Conflict):
                    with db.transaction(id=cid):pass
                with self.assertRaises(Missing):
                    with db.read(at=2):pass
                with db.transaction() as t:t.set_values(a,P,[])
                db.flush()
            with Store(path) as db:
                with db.read() as r:
                    self.assertEqual(r.generation,2)
                    self.assertEqual(r.commit(1).id,cid)
                    self.assertEqual(r.changes(2).added,frozenset())
                    self.assertEqual(r.changes(2).removed,frozenset([Triple(entity_iri(a),NamedNode(P),Literal("a"))]))
                    self.assertEqual(r.values(a,P),frozenset())
                    self.assertFalse(r.query(f"ASK {{ {entity_iri(a)} <{P}> ?v }}"))
                    self.assertTrue(r.query(f"ASK {{ GRAPH <{NS}delta/1/add> {{ {entity_iri(a)} <{P}> ?v }} }}"))
                with db.read(at=1) as r:self.assertEqual(r.values(a,P),frozenset([Literal("a")]))

    def test_typed_literal_normalization_and_exact_noop(self):
        xsd="http://www.w3.org/2001/XMLSchema#"
        integer=NamedNode(xsd+"integer")
        boolean=NamedNode(xsd+"boolean")
        with Store() as db:
            with db.transaction() as t:
                a=t.create()
                t.set_values(a,P,[Literal("01",datatype=integer),Literal(1),
                                  Literal("1",datatype=boolean),Literal(True)])
                self.assertEqual(t.values(a,P),frozenset([Literal(1),Literal(True)]))
            with db.read() as r:
                first=snapshot(r)
                self.assertEqual(r.changes(1).added,first)
                self.assertEqual(r.values(a,P),frozenset([Literal(1),Literal(True)]))
            with db.transaction() as t:
                t.set_values(a,P,[Literal("+1",datatype=integer),Literal("true",datatype=boolean)])
            with db.read() as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(snapshot(r),first)
            with db.transaction() as t:t.set_values(a,P,[])
            with db.read() as r:self.assertEqual(r.changes(2).removed,first-snapshot(r))
            with db.read(at=1) as r:self.assertEqual(r.values(a,P),frozenset([Literal(1),Literal(True)]))

    def test_ack_failure_history_atomic(self):
        class LostAck:
            def __init__(self,db):self.db=db
            def __getattr__(self,k):return getattr(self.db,k)
            def update(self,q):
                self.db.update(q)
                raise OSError("lost acknowledgement")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"db";cid=uuid4()
            with Store(path) as db:
                db._db=LostAck(db._db)
                with self.assertRaises(OSError):
                    with db.transaction(id=cid) as t:
                        a=t.create()
                        f=t.introduce("hello","A")
                        ref=t.attach(a,R,f)
            with Store(path) as db, db.read() as r:
                self.assertEqual(r.generation,1)
                self.assertEqual(r.find_commit(cid),r.commit(1))
                self.assertEqual(r.material(ref).text,"hello")
                self.assertEqual(r.changes(1).added,snapshot(r))

if __name__=="__main__":unittest.main()
