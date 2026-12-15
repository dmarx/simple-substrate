"""Project acceptance of the scheme/standing distinction on a disposable replica."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import read, selected_view
from test_publish_record import rejected
from simple_substrate import Store
from luria_sdk import restore, load, review, apply, invoke, preview, first_identity
from luria_sdk.runtime import field, PREFIX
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
                assert r.values(first_identity(REVISION),field("status"))==frozenset([Literal("Proposed")])
                assert r.values(first_identity(REVISION),field("code"))==frozenset([Literal("GL-001")])
                assert r.values(first_identity(REVISION),"urn:luria:surface:v1:scheme")==frozenset([Literal("GUIDELINE")])
                params={"role":"contributor"}
                proposed=preview(r,"proposed-knowledge",params)["text"]
                assert "Test fixture naming convention" in proposed
                assert "Test fixture naming convention" not in preview(r,"governing-knowledge",params)["text"]
                assert selected_view(p,{"name":"proposals","preferred_view":"proposed-knowledge"})=="proposed-knowledge"
                assert selected_view(p,{"name":"governing","preferred_view":"governing-knowledge"})=="governing-knowledge"
            data={"condition":"Fixture scope","evidence":[identities["OBS-006"]]}
            guide=invoke(db,"propose-guideline",{**data,"title":"Fixture guideline","body":"Fixture guideline body"},actor="Fixture",reason="Fixture")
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
