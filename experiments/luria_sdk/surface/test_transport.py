"""Actual native checked-update transport, on two independent local replicas."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from pyoxigraph import Store as NativeStore
from simple_substrate import Store, Conflict, CapabilityUnavailable
from catalog import normalize
from probe import profile, author, term, ACTOR
from runtime import install, load, preview, capture, invoke, predicate, PREFIX, uid, field
from transport import snapshot, restore, contribution, review, apply

NATIVE=hasattr(NativeStore,"checked_update")


def roots():
    import os
    return Path(os.environ["LURIA_FIXTURE"]),Path(os.environ["NUCLEATION_FIXTURE"])


class TransportTests(unittest.TestCase):
    def test_snapshot_and_trust_boundary(self):
        luria,_=roots()
        cat=normalize(luria);p=profile("luria",cat)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            with Store(path/"a") as db:
                install(db,p,actor=ACTOR);author(db,"luria",cat)
                with db.read() as r:descriptor,data=snapshot(r)
            with self.assertRaises(Conflict):
                restore(path/"bad",descriptor,data+b"\n",trusted_sha256=descriptor["sha256"])
            self.assertFalse((path/"bad").exists())
            restore(path/"b",descriptor,data,trusted_sha256=descriptor["sha256"])
            with self.assertRaises(Conflict):
                restore(path/"b",descriptor,data,trusted_sha256=descriptor["sha256"])
            with Store(path/"b") as db,db.read() as r:
                self.assertEqual(snapshot(r),(descriptor,data))
            with Store(path/"b") as db,db.read(at=1) as r:self.assertEqual(load(r),p)

    @unittest.skipUnless(NATIVE,"requires native checked updates")
    def test_review_apply_and_conflict(self):
        luria,_=roots()
        cat=normalize(luria);p=profile("luria",cat,True)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            with Store(path/"a") as db:
                install(db,p,actor=ACTOR);author(db,"luria",cat)
                with db.read() as r:base,data=snapshot(r)
            for name in ("b","divergent"):
                restore(path/name,base,data,trusted_sha256=base["sha256"])
            inputs={"title":"New decision","body":"A Unicode passage 😀.\n", "tags":[term(cat,"ADR","tags")]}
            c=contribution(base,actor=ACTOR,reason="Reviewed contribution",action="file-decision",inputs=inputs)
            # JSON transport roundtrip (ordering may change).
            c=json.loads(json.dumps(c,sort_keys=True))
            with Store(path/"a") as a:
                inspected=review(a,c)
                self.assertTrue(inspected["eligible"])
                self.assertGreater(inspected["delta"]["added"],0)
                with a.read() as r:self.assertEqual(snapshot(r),(base,data))
                tampered=deepcopy(inspected);tampered["delta"]["added"]+=1
                with self.assertRaises(Conflict):apply(a,c,tampered)
                with a.read() as r:self.assertEqual(snapshot(r),(base,data))
                receipt=apply(a,c,inspected)
                with a.read() as r:
                    self.assertEqual(r.find_commit(__import__("uuid").UUID(c["id"])).generation,base["generation"]+1)
                    accepted=snapshot(r)
                with self.assertRaises(Conflict):apply(a,c,inspected)
            with Store(path/"b") as b:
                self.assertEqual(review(b,c),inspected)
                self.assertEqual(apply(b,c,inspected),receipt)
                with b.read() as r:self.assertEqual(snapshot(r),accepted)
            with Store(path/"divergent") as db:
                invoke(db,"file-decision",{**inputs,"title":"Divergent"},actor=ACTOR,reason="Another branch")
                with db.read() as r:
                    self.assertEqual(r.generation,base["generation"]+1)
                    current=snapshot(r)[0]
                # A forged generation/head does not establish the same base.
                other=deepcopy(c);other["base"]={**current,"sha256":base["sha256"]}
                with self.assertRaises(Conflict):review(db,other)
            with Store(path/"a") as a:
                with a.read() as r:base2,_=snapshot(r)
                bad=contribution(base2,actor=ACTOR,reason="Duplicate",action="file-decision",inputs=inputs)
                rejected=review(a,bad)
                self.assertFalse(rejected["eligible"])
                self.assertTrue(rejected["checks"][0]["result"]["rows"])
                with self.assertRaises(Conflict):apply(a,bad,rejected)
                with a.read() as r:self.assertEqual(snapshot(r),accepted)

    @unittest.skipUnless(NATIVE,"requires native checked updates")
    def test_amendment_and_action_are_one_commit(self):
        _,root=roots()
        cat=normalize(root)
        relation=cat["schemes"]["CLAIM"]["fields"].pop("corroborates")
        p=profile("nucleation",cat,True)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)
            with Store(path/"a") as a:
                install(a,p,actor=ACTOR);first,second,third=author(a,"nucleation",cat)
                params={k:v[0] for k,v in p["views"]["brief"]["parameters"].items()}
                _,source,output=capture(a,"brief",params,actor=ACTOR)
                with a.read() as r:
                    old_text=r.material(output).text
                    base,data=snapshot(r)
                new=deepcopy(p)
                new["catalog"]["schemes"]["CLAIM"]["fields"]["corroborates"]=relation
                new["actions"]["corroborate"]={"label":"Record independent evidence","operation":"link","scheme":"CLAIM","field":"corroborates"}
                c=contribution(base,actor=ACTOR,reason="Distinguish evidence from dependence",profile=new,action="corroborate",inputs={"source":str(third),"target":str(first)})
                inspected=review(a,c)
                self.assertTrue(inspected["eligible"])
                self.assertEqual(inspected["amendment"]["added_fields"]["CLAIM"]["fields"],["corroborates"])
                self.assertEqual(inspected["delta"]["removed"],2)
                with a.read() as r:self.assertEqual(snapshot(r),(base,data))
                restore(path/"b",base,data,trusted_sha256=base["sha256"])
                apply(a,c,inspected)
                with a.read() as r:
                    accepted=snapshot(r)
                    self.assertEqual(load(r),new)
                    self.assertEqual(r.material(output).text,old_text)
                    rows=r.query(PREFIX+"SELECT ?s ?p ?t WHERE { ?e a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t }")
                    self.assertEqual({(uid(row["s"]),row["p"].value,uid(row["t"])) for row in rows},
                        {(second,predicate("rests_on"),first),(third,predicate("corroborates"),first)})
                with a.read(at=base["generation"]) as r:self.assertEqual(load(r),p)
            with Store(path/"b") as b:
                self.assertEqual(review(b,c),inspected)
                apply(b,c,inspected)
                with b.read() as r:self.assertEqual(snapshot(r),accepted)

    @unittest.skipIf(NATIVE,"stock binding only")
    def test_review_fails_closed(self):
        luria,_=roots()
        cat=normalize(luria)
        with Store() as db:
            install(db,profile("luria",cat),actor=ACTOR)
            with db.read() as r:base,data=snapshot(r)
            c=contribution(base,actor=ACTOR,reason="Not executable without native checks",action="file-decision",inputs={"title":"New","body":"Text","tags":[term(cat,"ADR","tags")]})
            with self.assertRaises(CapabilityUnavailable):review(db,c)
            with db.read() as r:self.assertEqual(snapshot(r),(base,data))

if __name__=="__main__":unittest.main()
