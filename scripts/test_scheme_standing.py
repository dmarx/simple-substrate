"""Project acceptance of the scheme/standing distinction on a disposable replica."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import read
from test_publish_record import rejected
from simple_substrate import Store, entity_iri
from luria_sdk import restore, load, review, apply, invoke, preview, first_identity
from luria_sdk.runtime import field, PREFIX, uid
from pyoxigraph import Literal

ROOT=Path(__file__).resolve().parents[1]/"project-record"
REVISION="621d6f1f-7adb-47a7-a6fe-7ef510e9a2b6"


def main():
    base=read(ROOT/"baseline/base.json")
    identities=read(ROOT/"baseline/index.json")["identities"]
    with TemporaryDirectory() as tmp:
        dbpath=Path(tmp)/"db"
        restore(dbpath,base,(ROOT/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
        with Store(dbpath) as db:
            with db.read() as r:prior=load(r)
            if "GUIDELINE" not in prior["catalog"]["schemes"]:
                c=read(ROOT/"submitted"/(REVISION+".json"))
                reviewed=review(db,c)
                assert reviewed["eligible"] and reviewed["identity"]==str(first_identity(REVISION))
                apply(db,c,reviewed)
            with db.read() as r:
                p=load(r)
                assert "PROPOSAL" not in p["catalog"]["schemes"]
                assert {"GUIDELINE","POLICY"}<=set(p["catalog"]["schemes"])
                assert all(p["actions"][k]==v for k,v in prior["actions"].items())
                assert all(p["views"][k]==v for k,v in prior["views"].items())
                assert p["checks"]==prior["checks"]
                id=first_identity(REVISION)
                status=next(iter(r.values(id,field("status")))).value
                assert r.values(id,field("code"))==frozenset([Literal("GL-001")])
                assert r.values(id,"urn:luria:surface:v1:scheme")==frozenset([Literal("GUIDELINE")])
                if "GUIDELINE" not in prior["catalog"]["schemes"]:assert status=="Proposed"
                params={"role":"contributor"}
                refs=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
                assert len(refs)==1
                ref=str(uid(refs[0]["ref"]))
                members=lambda name: {e["reference"] for e in preview(r,name,params)["entries"]}
                assert (ref in members("proposed-knowledge"))==(status=="Proposed")
                assert ref not in members("governing-knowledge") and ref in members("guidelines")
            data={"condition":"Fixture scope","evidence":[identities["OBS-006"]]}
            guide_data=data
            if "grounds" in p["catalog"]["schemes"]["GUIDELINE"]["fields"]:
                judgement=invoke(db,"propose-judgement",{"title":"Fixture judgement","body":"Fixture interpretation",
                    "scope":"Fixture","source":"Fixture","evidence":data["evidence"]},actor="Fixture",reason="Fixture")
                guide_data={"condition":data["condition"],"grounds":[str(judgement)]}
            guide=invoke(db,"propose-guideline",{**guide_data,"title":"Fixture guideline","body":"Fixture guideline body"},actor="Fixture",reason="Fixture")
            policy=invoke(db,"propose-policy",{**data,"title":"Fixture policy","body":"Fixture policy body"},actor="Fixture",reason="Fixture")
            decision=invoke(db,"propose-decision",{**data,"title":"Fixture decision","body":"Fixture decision body"},actor="Fixture",reason="Fixture")
            with db.read() as r:
                for id,prefix in ((guide,"GL-"),(policy,"POL-"),(decision,"DEC-")):
                    assert next(iter(r.values(id,field("code")))).value.startswith(prefix)
                proposed=preview(r,"proposed-knowledge",params)["text"]
                for body in ("Fixture guideline body","Fixture policy body","Fixture decision body"):assert body in proposed
                assert "Fixture policy body" not in preview(r,"governing-knowledge",params)["text"]
            for stem,id in (("guideline",guide),("policy",policy)):
                rejected(lambda:invoke(db,"adopt-"+stem,{"entry":str(id)},actor="Fixture",reason="Missing basis"),"conditional field required: basis")
                invoke(db,"record-"+stem+"-basis",{"entry":str(id),"value":"Fixture adoption basis"},actor="Fixture",reason="Record basis")
                invoke(db,"adopt-"+stem,{"entry":str(id)},actor="Fixture",reason="Explicit adoption")
            with db.read() as r:
                proposed=preview(r,"proposed-knowledge",params)["text"]
                governing=preview(r,"governing-knowledge",params)["text"]
                assert "Fixture guideline body" not in proposed and "Fixture policy body" not in proposed
                assert "Fixture policy body" in governing and "Fixture guideline body" not in governing
                assert "Fixture decision body" in proposed
                assert "Fixture guideline body" in preview(r,"guidelines",params)["text"]
    print("SCHEME_STANDING_CONVENTIONS_OK",flush=True)


if __name__=="__main__":main()
