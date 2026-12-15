"""Create an actual reviewable requirement contribution, not a second authority."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from catalog import normalize
from probe import profile,term,ACTOR
from runtime import install,invoke,field,PREFIX,uid,preview,capture
from transport import snapshot,restore,contribution,review,apply
from simple_substrate import Store
from pyoxigraph import Store as NativeStore,Literal

def main():
    assert hasattr(NativeStore,"checked_update")
    root=Path(os.environ["LURIA_FIXTURE"])
    out=Path(os.environ["MVP_ARTIFACTS"]);out.mkdir(parents=True,exist_ok=True)
    proposal=json.loads(Path(__file__).with_name("mvp_requirements.json").read_text())["proposal"]
    cat=normalize(root)
    p=profile("luria",cat,True)
    # Project-defined standing; the contribution itself is still Proposed.
    p["actions"]["propose-requirements"]={"label":"Propose acceptance requirements","operation":"create",
        "scheme":"ADR","inputs":["tags"],"required":["tags"],"fixed":{"status":"Proposed"}}
    p["views"]["requirements"]={"parameters":{"role":["reader","writer"]},
       "query":PREFIX+"SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme 'ADR' ; <"+field("status")+"> 'Proposed' . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?ref",
       "template":"brief"}
    def write(name,value):(out/name).write_text(json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf-8")
    with TemporaryDirectory() as tmp:
        path=Path(tmp)
        with Store(path/"a") as db:
            install(db,p,actor="MVP profile bootstrap")
            with db.read() as r:base,data=snapshot(r)
            (out/"base.nq").write_bytes(data);write("base.json",base)
            c=contribution(base,actor="Assistant (requirements transcription)",reason=proposal["reason"],action="propose-requirements",inputs={
                "title":proposal["title"],"body":proposal["body"],"tags":[term(cat,"ADR","tags")]})
            write("contribution.json",c)
            inspected=review(db,c);assert inspected["eligible"];write("review.json",inspected)
            with db.read() as r:assert snapshot(r)==(base,data)
            # CI acceptance is a fixture operation, not actual owner endorsement.
            receipt=apply(db,c,inspected);write("fixture-receipt.json",receipt)
            with db.read() as r:
                accepted=snapshot(r)
                assert preview(r,"requirements",{"role":"reader"})["entries"][0]["text"]==proposal["body"]
            # Never publish the fixture-accepted dataset as a governing record.
        restore(path/"b",base,data,trusted_sha256=base["sha256"])
        with Store(path/"b") as db:
            assert review(db,c)==inspected
            assert apply(db,c,inspected)==receipt
            with db.read() as r:assert snapshot(r)==accepted
    print("MVP_REQUIREMENTS_REVIEW_OK")

if __name__=="__main__":main()
