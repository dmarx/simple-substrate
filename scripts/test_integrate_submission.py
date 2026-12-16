"""Test real local Git ref transactions and recovery, on disposable records."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import shutil
import json
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from integrate_submission import git,ref,stage,review_packet,AUTHORITY,checkout_record,published
from authorization import authorize
from publish_record import read,write,validate_pr
from test_publish_record import observation,submit,rejected,quiet
from luria_sdk import intent
from review_inbox import review_inbox

from mechanism_fixture import FIXTURE, copy_record

ROOT=FIXTURE

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);repo=root/"repo";repo.mkdir()
        git(repo,"init","-q","-b","main")
        git(repo,"config","user.name","CI fixture");git(repo,"config","user.email","fixture@example.invalid")
        record=copy_record(repo/"project-record",ROOT)
        base=read(record/"baseline/base.json")
        a=observation(base,"TEST-INTEGRATOR-A")
        b=intent(base,actor="Fixture",reason="Concurrent B",action="observe",inputs={"code":"TEST-INTEGRATOR-B","title":"B","body":"Fixture","source":"CI"},rebase=True)
        for c in (a,b):submit(record,c)
        git(repo,"add",".");git(repo,"commit","-qm","Fixture main")
        head=git(repo,"rev-parse","HEAD").decode().strip()
        git(repo,"update-ref",AUTHORITY,head)
        a_packet=review_packet(repo,a["id"],head)["packet"]
        b_packet=review_packet(repo,b["id"],head)["packet"]
        inbox=root/"inbox"
        report=review_inbox(repo,head,inbox)
        assert report["submissions"][a["id"]]["state"]=="reviewed"
        assert read(inbox/a["id"]/"packet.json")["packet"]==a_packet
        assert read(inbox/b["id"]/"packet.json")["packet"]==b_packet
        auth=authorize(a_packet,actor="Fixture reviewer",reason="Reviewed exact effects")
        b_auth=authorize(b_packet,actor="Fixture reviewer",reason="Reviewed exact effects")
        tamper=deepcopy(auth);tamper["packet"]["review"]["delta"]["added"]+=1
        rejected(lambda:stage(repo,tamper),"authorization")
        # Dirty caller checkout stays untouched; no main ref advance.
        (repo/"dirty.txt").write_text("untouched")
        before=git(repo,"status","--porcelain")
        first=stage(repo,auth);second=stage(repo,auth)
        assert first["commit"]==second["commit"] and second["reused"]
        assert ref(repo)==head and git(repo,"rev-parse","HEAD").decode().strip()==head
        assert git(repo,"status","--porcelain")==before
        candidate=root/"candidate";checkout_record(repo,first["commit"],candidate)
        assert a["id"] not in {p.stem for p in (candidate/"submitted").glob("*.json")}
        assert (candidate/"submitted"/(b["id"]+".json")).is_file()
        rejected(lambda:validate_pr(record,candidate,root/"wrong-target",base_sha="0"*40),"authorization Git head differs")
        missing=root/"missing";shutil.copytree(candidate,missing)
        # Authorization is now optional for new publications. A missing native
        # receipt remains invalid; historical authorization archives are immutable.
        (missing/"contributions"/a["id"]/"receipt.json").unlink()
        rejected(lambda:validate_pr(record,missing,root/"missing-out"),"archive")
        # Simulate owner accepting the integration and fetching main.
        git(repo,"update-ref",AUTHORITY,first["commit"],head)
        recovered=stage(repo,auth)
        assert recovered["state"]=="published" and recovered["receipt"]["result"]==first["result"]
        rejected(lambda:stage(repo,b_auth),"head changed")
        renewed=authorize(review_packet(repo,b["id"],first["commit"])["packet"],actor="Fixture reviewer",reason="Reviewed rebased effects")
        assert renewed["packet"]["review"]["rebased"]
        next=stage(repo,renewed)
        assert next["result"]["generation"]==base["generation"]+2
        git(repo,"update-ref",AUTHORITY,next["commit"],first["commit"])
        assert stage(repo,renewed)["state"]=="published"
        assert stage(repo,auth)["state"]=="published" # recover older receipt
    print("SERIALIZED_INTEGRATOR_OK",flush=True)

if __name__=="__main__":main()
