"""Independent replay and guarded staging of ordered native publications."""
from copy import deepcopy
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from authorization import authorize, canonical, digest
from batch_publication import review_order
from integrate_submission import git, ref, stage, AUTHORITY, checkout_record
from publish_record import read, write, validate_pr
from test_publish_record import submit, rejected, quiet
from luria_sdk import intent

ROOT=Path(__file__).resolve().parents[1]/"project-record"


def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp); repo=root/"repo"; repo.mkdir()
        git(repo,"init","-q","-b","main")
        git(repo,"config","user.name","Fixture")
        git(repo,"config","user.email","fixture@example.invalid")
        record=repo/"project-record"; shutil.copytree(ROOT,record)
        if (record/"submitted").exists():shutil.rmtree(record/"submitted")
        base=read(record/"baseline/base.json")
        def observation(code,depends=()):
            return intent(base,id=uuid4(),actor="Fixture",reason="Batch review fixture",
                          action="observe",inputs={"code":code,"title":code,"body":"Fixture only","source":"CI"},
                          rebase=True,depends_on=list(depends))
        a=observation("TEST-BATCH-A")
        b=observation("TEST-BATCH-B",[a["id"]])
        c=observation("TEST-BATCH-C")
        for item in (a,b,c):submit(record,item)
        git(repo,"add",".");git(repo,"commit","-qm","Fixture main")
        head=git(repo,"rev-parse","HEAD").decode().strip()
        git(repo,"update-ref",AUTHORITY,head)
        order=[a["id"],b["id"]]
        # Reversed dependencies cannot be reviewed in an explicit order.
        rejected(lambda:review_order(record,head,root/"wrong-order",list(reversed(order))))
        p=review_order(record,head,root/"plan",order)
        assert [s["packet"]["id"] for s in p["steps"]]==order
        assert p["steps"][0]["packet"]["integration_base"]==base
        assert p["steps"][1]["packet"]["integration_base"]==p["steps"][0]["result"]
        assert p["steps"][1]["result"]["generation"]==base["generation"]+2
        assert all(s["packet"]["review"]["eligible"] for s in p["steps"])
        proposed=review_order(record,head,root/"suggested")
        suggested=[s["packet"]["id"] for s in proposed["steps"]]
        assert set(suggested)=={a["id"],b["id"],c["id"]}
        assert suggested.index(a["id"])<suggested.index(b["id"])
        auth=authorize(p,actor="Fixture reviewer",reason="Exact ordered batch")
        # Approval is content bound; an altered digest or chain fails.
        tampered=deepcopy(auth);tampered["packet"]["steps"][0]["packet"]["review"]["delta"]["added"]+=1
        rejected(lambda:stage(repo,tampered),"digest differs")
        reversed_auth=deepcopy(auth);reversed_auth["packet"]["steps"].reverse()
        reversed_auth["packet_sha256"]=digest(canonical(reversed_auth["packet"]))
        rejected(lambda:stage(repo,reversed_auth),"discontinuous")
        (repo/"dirty.txt").write_text("untouched")
        before=git(repo,"status","--porcelain")
        first=stage(repo,auth); second=stage(repo,auth)
        assert first["commit"]==second["commit"] and second["reused"]
        assert ref(repo)==head and git(repo,"status","--porcelain")==before
        candidate=root/"candidate";checkout_record(repo,first["commit"],candidate)
        assert (candidate/"submitted"/(c["id"]+".json")).is_file()
        assert all(not (candidate/"submitted"/(id+".json")).exists() for id in order)
        log=quiet(lambda:validate_pr(record,candidate,root/"replay",base_sha=head))
        assert log.count("PUBLICATION_BATCH_STEP_VERIFIED")==2
        assert "PUBLICATION_BATCH_REPLAY_VERIFIED" in log
        rejected(lambda:validate_pr(record,candidate,root/"wrong-target",base_sha="0"*40),"Git head differs")
        # Prefix publication under a batch authorization is invalid even if
        # the first step has a valid native review.
        prefix=root/"prefix";shutil.copytree(record,prefix)
        from publish_record import generate
        single=root/"single";generate(record/"baseline",read(record/"publication.json"),
                  record/"submitted"/(a["id"]+".json"),single)
        shutil.copytree(single/"baseline",prefix/"baseline",dirs_exist_ok=True)
        shutil.copytree(single/"contributions",prefix/"contributions",dirs_exist_ok=True)
        write(prefix/"contributions"/a["id"]/"authorization.json",auth)
        (prefix/"submitted"/(a["id"]+".json")).unlink()
        rejected(lambda:validate_pr(record,prefix,root/"prefix-out",base_sha=head),"batch authorization")
        # No hidden withdrawal, partial authorization, changed archived intent,
        # or altered final snapshot may pass.
        hidden=root/"hidden";shutil.copytree(candidate,hidden)
        (hidden/"submitted"/(c["id"]+".json")).unlink()
        rejected(lambda:validate_pr(record,hidden,root/"hidden-out",base_sha=head),"remove exactly")
        mismatch=root/"mismatch";shutil.copytree(candidate,mismatch)
        ap=mismatch/"contributions"/b["id"]/"authorization.json"
        modified=deepcopy(auth);modified["reason"]="different authorization"
        write(ap,modified)
        rejected(lambda:validate_pr(record,mismatch,root/"mismatch-out",base_sha=head),"identical authorization")
        altered=root/"altered";shutil.copytree(candidate,altered)
        cp=altered/"contributions"/b["id"]/"contribution.json"
        cp.write_bytes(cp.read_bytes()+b"\n")
        rejected(lambda:validate_pr(record,altered,root/"altered-out",base_sha=head),"submitted bytes")
        corrupt=root/"corrupt";shutil.copytree(candidate,corrupt)
        nq=corrupt/"baseline/base.nq";nq.write_bytes(nq.read_bytes()+b"\n")
        rejected(lambda:validate_pr(record,corrupt,root/"corrupt-out",base_sha=head),"final snapshot")
        # Main changes before staging must invalidate the entire authorization.
        git(repo,"commit","--allow-empty","-qm","Unrelated Git head")
        moved=git(repo,"rev-parse","HEAD").decode().strip()
        git(repo,"update-ref",AUTHORITY,moved,head)
        rejected(lambda:stage(repo,auth),"head changed")
        # Simulate merge of exact candidate instead, then recover every receipt.
        git(repo,"update-ref",AUTHORITY,first["commit"],moved)
        recovered=stage(repo,auth)
        assert recovered["state"]=="published" and recovered["order"]==order
        assert recovered["receipts"][-1]["result"]==p["steps"][-1]["result"]
    print("ORDERED_BATCH_PUBLICATION_OK",flush=True)


if __name__=="__main__":main()
