"""Verify bounded migration and actual evaluation view on disposable records."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import json
from pyoxigraph import Literal
from simple_substrate import Store, Conflict, entity_iri
from luria_sdk import install,invoke,load,preview,snapshot,restore,revision_contribution,contribution,review,apply
from luria_sdk.runtime import PREFIX,field,uid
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

def project_view(root):
    desc=read(ROOT/"baseline/base.json");idx=read(ROOT/"baseline/index.json")
    restore(root/"project",desc,(ROOT/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
    with Store(root/"project") as db:
        with db.read() as r:
            p=load(r)
            assert "record-evaluation-evidence" in p["actions"]
            result=preview(r,"evaluation-evidence",{"role":"reader"})
            assert "not endorsements or acceptance judgments" in result["text"]
            id=UUID(idx["identities"]["OBS-005"])
            rows=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
            assert len(rows)==1 and str(uid(rows[0]["ref"])) in [e["reference"] for e in result["entries"]]
            assert "The generation-14 project publication" in result["text"]
            mvp="bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
            assert mvp in idx["identities"].values()
            assert r.values(UUID(mvp),field("status"))==frozenset([Literal("Proposed")])
        with db.read(at=16) as r:assert "record-evaluation-evidence" not in load(r)["actions"]
    print("EVALUATION_VIEW_OK",flush=True)

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        root=Path(tmp);migration(root);project_view(root)
    print("BOUNDED_REVISION_OK",flush=True)
