"""Verify bounded migration and actual evaluation view on disposable records."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import json
from pyoxigraph import Literal
from simple_substrate import Store, Conflict, entity_iri
from luria_sdk import install,invoke,load,preview,snapshot,restore,revision_contribution,contribution,review,apply
from luria_sdk.runtime import PREFIX,field,uid,SCHEME,DIGEST,BODY
from luria_sdk.revision import expected_profile

ROOT=Path(__file__).resolve().parents[1]/"project-record"
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def rejected(fn):
    try:fn()
    except (Conflict,ValueError):return
    raise AssertionError("expected rejection")

def migration(root):
    p={"format":1,"catalog":{"schemes":{"ITEM":{"title":"Item","fields":{
        "state":{"kind":"vocabulary","many":False,"closed":True,"terms":{"Draft":{},"Done":{}},"default":"Draft"}}}},"views":{}},
        "actions":{"file":{"operation":"create","scheme":"ITEM","inputs":[],"fixed":{"state":"Draft"}},
                   "finish":{"operation":"set-field","scheme":"ITEM","field":"state","from":["Draft"],"to":"Done"}},
        "views":{},"templates":{},"checks":[{"query":PREFIX+"SELECT ?id WHERE { ?id <"+field("state")+"> 'Blocked' }","expect":"empty"}]}
    with Store(root/"a") as db:
        install(db,p,actor="Fixture")
        ids=[invoke(db,"file",{"title":str(i),"body":"Text"},actor="Fixture",reason="File") for i in range(3)]
        invoke(db,"finish",{"entry":str(ids[2])},actor="Fixture",reason="Finish")
        with db.read() as r:base,data=snapshot(r)
        rename={"scheme":"ITEM","field":"state","from":"Draft","to":"Pending"}
        new,changed=expected_profile(p,rename)
        assert changed==["file","finish"]
        assert new["actions"]["file"]["fixed"]["state"]=="Pending"
        assert new["actions"]["finish"]["from"]==["Pending"]
        assert new["catalog"]["schemes"]["ITEM"]["fields"]["state"]["default"]=="Pending"
        c=revision_contribution(base,actor="Fixture",reason="Explicit term rename",profile=new,migration=rename)
        reviewed=review(db,c)
        assert reviewed["format"]==2 and reviewed["eligible"]
        assert set(reviewed["amendment"]["affected_entries"])=={str(ids[0]),str(ids[1])}
        assert reviewed["amendment"]["existing_values"]==3
        assert reviewed["delta"]["added"]==reviewed["delta"]["removed"]==4
        with db.read() as r:assert snapshot(r)==(base,data)
        wrong=deepcopy(new);wrong["actions"]["file"]["fixed"]["state"]="Done"
        rejected(lambda:review(db,revision_contribution(base,actor="Fixture",reason="Extra change",profile=wrong,migration=rename)))
        rejected(lambda:review(db,contribution(base,actor="Fixture",reason="Unmarked edit",profile=new)))
        bad={**rename,"to":"Blocked"};badp,_=expected_profile(p,bad)
        b=revision_contribution(base,actor="Fixture",reason="Veto test",profile=badp,migration=bad)
        bad_review=review(db,b)
        assert not bad_review["eligible"] and len(bad_review["checks"][0]["result"]["rows"])==2
        rejected(lambda:apply(db,b,bad_review))
        with db.read() as r:assert snapshot(r)==(base,data)
        dependent=deepcopy(p)
        dependent["checks"].append({"query":PREFIX+"ASK { ?id <"+field("state")+"> 'Draft' }","expect":None})
        rejected(lambda:expected_profile(dependent,rename))
        tampered=deepcopy(reviewed);tampered["amendment"]["affected_entries"]=[]
        rejected(lambda:apply(db,c,tampered))
        receipt=apply(db,c,reviewed)
        with db.read() as r:
            accepted=snapshot(r)
            assert load(r)==new
            assert r.values(ids[0],field("state"))==frozenset([Literal("Pending")])
            assert r.values(ids[2],field("state"))==frozenset([Literal("Done")])
        with db.read(at=base["generation"]) as r:
            assert load(r)==p and r.values(ids[0],field("state"))==frozenset([Literal("Draft")])
        rejected(lambda:apply(db,c,reviewed))
    restore(root/"b",base,data,trusted_sha256=base["sha256"])
    with Store(root/"b") as db:
        assert review(db,c)==reviewed and apply(db,c,reviewed)==receipt
        with db.read() as r:assert snapshot(r)==accepted
        invoke(db,"finish",{"entry":str(ids[0])},actor="Fixture",reason="New guard works")
        new_id=invoke(db,"file",{"title":"New","body":"Text"},actor="Fixture",reason="New fixed term")
        with db.read() as r:assert r.values(new_id,field("state"))==frozenset([Literal("Pending")])

def reclassify(root):
    # Rehearse with the actual installed project grammar, in a disposable
    # replica. No fixture name assumes an unoccupied production label.
    desc=read(ROOT/"baseline/base.json");idx=read(ROOT/"baseline/index.json")
    restore(root/"move",desc,(ROOT/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
    with Store(root/"move") as db:
        with db.read() as r:
            old=load(r)
        p=deepcopy(old)
        scheme="TEST_FIXTURE_PRINCIPLE"
        while scheme in p["catalog"]["schemes"]:scheme+="_FIXTURE"
        p["catalog"]["schemes"][scheme]=deepcopy(p["catalog"]["schemes"]["POLICY"])
        p["catalog"]["schemes"][scheme]["title"]="Fixture principle"
        with db.read() as r:base,_=snapshot(r)
        add=contribution(base,actor="Fixture",reason="Install compatible target scheme",profile=p)
        apply(db,add,review(db,add))
        # A real protocol has a typed POLICY link; refusing the move is
        # required even though the two field dictionaries match exactly.
        policy=idx["identities"]["POL-001"]
        with db.read() as r:base,data=snapshot(r)
        blocked={"kind":"reclassify-entry","entry":policy,"from":"POLICY","to":scheme}
        rejected(lambda:review(db,revision_contribution(base,actor="Fixture",reason="Would invalidate protocol",profile=p,migration=blocked)))
        with db.read() as r:assert snapshot(r)==(base,data)
        entry=invoke(db,"propose-policy",{"title":"Fixture of enduring principle","body":"Preserve my exact body and evidence.",
            "condition":"Fixture applicability","evidence":[idx["identities"]["OBS-004"]]},actor="Fixture",reason="File disposable policy")
        with db.read() as r:
            base,data=snapshot(r)
            ref=uid(r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(entry))+" ; ss:role sf:body }")[0]["ref"])
            body=r.material(ref)
            before={k:r.values(entry,k) for k in (field("code"),field("status"),DIGEST)}
            edges=r.query(PREFIX+"SELECT ?a WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(entry))+" }")
        move={"kind":"reclassify-entry","entry":str(entry),"from":"POLICY","to":scheme}
        unchanged,_=expected_profile(p,move)
        assert unchanged==p
        c=revision_contribution(base,actor="Fixture",reason="Explicit new classification",profile=unchanged,migration=move)
        reviewed=review(db,c)
        assert reviewed["eligible"] and reviewed["delta"]["added"]==reviewed["delta"]["removed"]==1
        assert reviewed["amendment"]["affected_entries"]==[str(entry)]
        assert {w["assertion"] for w in reviewed["amendment"]["incident_typed_references"]}=={str(uid(row["a"])) for row in edges}
        with db.read() as r:assert snapshot(r)==(base,data)
        bad=deepcopy(p);bad["catalog"]["schemes"][scheme]["fields"]["extra"]={"kind":"text","many":False}
        rejected(lambda:review(db,revision_contribution(base,actor="Fixture",reason="Unauthorized profile edit",profile=bad,migration=move)))
        rejected(lambda:expected_profile(bad,move))
        tampered=deepcopy(reviewed);tampered["amendment"]["incident_typed_references"]=[]
        rejected(lambda:apply(db,c,tampered))
        receipt=apply(db,c,reviewed)
        with db.read() as r:
            accepted=snapshot(r)
            assert r.values(entry,SCHEME)==frozenset([Literal(scheme)])
            assert {k:r.values(entry,k) for k in before}==before
            assert r.material(ref)==body
            assert r.query(PREFIX+"SELECT ?a WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(entry))+" }")==edges
        with db.read(at=base["generation"]) as r:
            assert r.values(entry,SCHEME)==frozenset([Literal("POLICY")])
            assert r.material(ref)==body
        rejected(lambda:apply(db,c,reviewed))
    restore(root/"move-replica",base,data,trusted_sha256=base["sha256"])
    with Store(root/"move-replica") as db:
        assert review(db,c)==reviewed and apply(db,c,reviewed)==receipt
        with db.read() as r:assert snapshot(r)==accepted
    print("ENTRY_RECLASSIFICATION_OK",flush=True)


def project_view(root):
    desc=read(ROOT/"baseline/base.json");idx=read(ROOT/"baseline/index.json")
    restore(root/"project",desc,(ROOT/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
    with Store(root/"project") as db:
        with db.read() as r:
            p=load(r)
            assert "record-evaluation-evidence" in p["actions"]
            mvp="bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
            assert mvp in idx["identities"].values()
            # Standing can change by authorized publication; the evaluation
            # view itself is advisory and must not change that standing.
            before=r.values(UUID(mvp),field("status"))
            indexed=next(e for e in idx["entries"] if e["id"]==str(entity_iri(UUID(mvp))))
            assert before==frozenset([Literal(json.loads(indexed["status"]))])
            result=preview(r,"evaluation-evidence",{"role":"reader"})
            assert "not endorsements or acceptance judgments" in result["text"]
            id=UUID(idx["identities"]["OBS-005"])
            rows=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
            assert len(rows)==1 and str(uid(rows[0]["ref"])) in [e["reference"] for e in result["entries"]]
            assert "The generation-14 project publication" in result["text"]
            assert r.values(UUID(mvp),field("status"))==before
        with db.read(at=16) as r:assert "record-evaluation-evidence" not in load(r)["actions"]
    print("EVALUATION_VIEW_OK",flush=True)

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        root=Path(tmp);migration(root);project_view(root);reclassify(root)
    print("BOUNDED_REVISION_OK",flush=True)
