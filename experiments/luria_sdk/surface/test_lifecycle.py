"""Configured lifecycle and reviewed correction across replicas."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
from pyoxigraph import Store as NativeStore,Literal
from simple_substrate import Store, Conflict, Rejected, entity_iri
from catalog import normalize
from probe import profile,author,term,ACTOR
from runtime import invoke,install,preview,capture,PREFIX,uid,predicate,field,EX
from transport import snapshot,restore,contribution,review,apply
import os

NATIVE=hasattr(NativeStore,"checked_update")
ROOT=Path(os.environ["NUCLEATION_FIXTURE"])

def body_ref(r,id):
    rows=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
    assert len(rows)==1
    return uid(rows[0]["ref"])

def premises(r,source):
    return [(uid(row["a"]),uid(row["t"])) for row in r.query(PREFIX+"SELECT ?a ?t WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(source))+" ; ss:predicate <"+predicate("rests_on")+"> ; ss:target ?t }")]

class LifecycleSurface(unittest.TestCase):
    def setup_record(self,db,strict=False):
        cat=normalize(ROOT);p=profile("nucleation",cat,strict)
        install(db,p,actor=ACTOR)
        a,b,c=author(db,"nucleation",cat)
        return cat,p,a,b,c

    def test_correction_withdrawal_and_body_history(self):
        with Store() as db:
            cat,p,a,b,c=self.setup_record(db)
            params={k:v[0] for k,v in p["views"]["brief"]["parameters"].items()}
            _,source,rendered=capture(db,"brief",params,actor=ACTOR)
            with db.read() as r:
                before=r.generation;old=body_ref(r,b);edge,target=premises(r,b)[0]
                self.assertEqual(target,a)
                captured=r.material(rendered).text
            new=invoke(db,"correct-premise",{"assertion":str(edge),"target":str(c)},actor=ACTOR,reason="Correct mistaken premise")
            ref=invoke(db,"revise-claim",{"entry":str(b),"reference":str(old),"body":"Corrected claim."},actor=ACTOR,reason="Correct wording")
            with db.read() as r:
                self.assertEqual(premises(r,b),[(new,c)])
                self.assertTrue(r.entity(edge).retired)
                self.assertTrue(r.entity(old).retired)
                self.assertEqual(body_ref(r,b),ref)
                self.assertEqual(r.material(old).text,"Claim B text.")
                self.assertEqual(r.material(ref).text,"Corrected claim.")
                self.assertEqual(r.material(rendered).text,captured)
                self.assertIn("Corrected claim.",preview(r,"brief",params)["text"])
                self.assertNotIn("Claim B text.",preview(r,"brief",params)["text"])
            with db.read(at=before) as r:
                self.assertFalse(r.entity(edge).retired)
                self.assertFalse(r.entity(old).retired)
            with self.assertRaises(Conflict):
                invoke(db,"revise-claim",{"entry":str(b),"reference":str(old),"body":"Stale"},actor=ACTOR,reason="Stale revision")
            invoke(db,"withdraw-premise",{"assertion":str(new)},actor=ACTOR,reason="Withdraw premise")
            with db.read() as r:
                self.assertEqual(premises(r,b),[])
                self.assertTrue(r.entity(new).retired)
            invoke(db,"reassess-claim",{"entry":str(b),"value":"Proposed"},actor=ACTOR,reason="Reassess standing")
            with db.read() as r:self.assertEqual(r.values(b,field("status")),frozenset([Literal("Proposed")]))

    @unittest.skipUnless(NATIVE,"native review required")
    def test_portable_correction_exact_and_veto(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            with Store(root/"a") as db:
                cat,p,a,b,c=self.setup_record(db,True)
                with db.read() as r:
                    edge,_=premises(r,b)[0];old=body_ref(r,b)
                    base,data=snapshot(r)
                restore(root/"b",base,data,trusted_sha256=base["sha256"])
                change=contribution(base,actor=ACTOR,reason="Reviewed body correction",action="revise-claim",inputs={"entry":str(b),"reference":str(old),"body":"Reviewed revision. 😀"})
                inspected=review(db,change)
                self.assertTrue(inspected["eligible"])
                with db.read() as r:self.assertEqual(snapshot(r),(base,data))
                receipt=apply(db,change,inspected)
                with db.read() as r:accepted=snapshot(r)
            with Store(root/"b") as db:
                self.assertEqual(review(db,change),inspected)
                self.assertEqual(apply(db,change,inspected),receipt)
                with db.read() as r:
                    self.assertEqual(snapshot(r),accepted)
                    self.assertTrue(r.entity(old).retired)
                    self.assertEqual(r.material(UUID(receipt["identity"])).text,"Reviewed revision. 😀")
                    base,data=snapshot(r)
                correction=contribution(base,actor=ACTOR,reason="Correct premise",action="correct-premise",inputs={"assertion":str(edge),"target":str(c)})
                reviewed=review(db,correction)
                self.assertTrue(reviewed["eligible"])
                apply(db,correction,reviewed)
                with db.read() as r:
                    self.assertTrue(r.entity(edge).retired)
                    self.assertEqual(premises(r,b)[0][1],c)

if __name__=="__main__":unittest.main()
