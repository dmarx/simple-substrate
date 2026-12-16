"""Branch draft preparation and the no-preparation-on-main boundary."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from mechanism_fixture import copy_record,FIXTURE
from publish_record import files,read,write,validate_pr
from prepare_record_branch import prepare_branch
from test_publish_record import observation,submit,rejected,quiet
from luria_sdk import intent

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);base=copy_record(root/"base",FIXTURE)
        desc=read(base/"baseline/base.json")
        a=intent(desc,actor="Fixture",reason="New branch-local intent",action="observe",
                 inputs={"code":"TEST-PREP-A","title":"A","body":"Fixture","source":"CI"},rebase=True)
        b=intent(desc,actor="Fixture",reason="Existing dependent submission",action="observe",
                 inputs={"code":"TEST-PREP-B","title":"B","body":"Fixture","source":"CI"},
                 rebase=True,depends_on=[a["id"]])
        c=observation(desc,"TEST-PREP-C")
        submit(base,b);submit(base,c)
        before=files(base);drafts=root/"drafts";drafts.mkdir()
        write(drafts/(a["id"]+".json"),a);write(drafts/"order.json",[a["id"],b["id"]])
        out=root/"delta"
        m=prepare_branch(base,drafts,out,base_sha="a"*40,author_sha="b"*40)
        assert m["order"]==[a["id"],b["id"]] and m["result"]["generation"]==desc["generation"]+2
        assert m["removed"]==["submitted/"+b["id"]+".json"]
        assert files(base)==before
        assert files(out/"project-record").keys()==m["files"].keys()
        assert all(sha256(data).hexdigest()==m["files"][p] for p,data in files(out/"project-record").items())
        candidate=root/"candidate";shutil.copytree(base,candidate)
        shutil.copytree(out/"project-record",candidate,dirs_exist_ok=True)
        for path in m["removed"]:(candidate/path).unlink()
        log=quiet(lambda:validate_pr(base,candidate,root/"replay",allow_new_submissions=False))
        assert "PUBLICATION_DIRECT_REPLAY_VERIFIED" in log
        assert not (candidate/"submitted"/(a["id"]+".json")).exists()
        assert (candidate/"submitted"/(c["id"]+".json")).read_bytes()==before["submitted/"+c["id"]+".json"]
        # Preparation-only trees must not pass actual-target publication validation.
        wrong=root/"wrong";shutil.copytree(base,wrong);shutil.copytree(drafts,wrong/"drafts")
        rejected(lambda:validate_pr(base,wrong,root/"wrong-out",allow_new_submissions=False),"drafts must not enter")
        shutil.rmtree(wrong/"drafts");submit(wrong,a)
        rejected(lambda:validate_pr(base,wrong,root/"wrong-submission",allow_new_submissions=False),"branch preparation")
        # Reject an unordered extra file, duplicate order, dependency inversion.
        write(drafts/"extra.json",a)
        rejected(lambda:prepare_branch(base,drafts,root/"extra",base_sha="a"*40,author_sha="b"*40),"unexpected draft")
        (drafts/"extra.json").unlink()
        write(drafts/"order.json",[a["id"],a["id"]])
        rejected(lambda:prepare_branch(base,drafts,root/"duplicate",base_sha="a"*40,author_sha="b"*40),"duplicate")
        write(drafts/"order.json",[b["id"],a["id"]])
        rejected(lambda:prepare_branch(base,drafts,root/"inverted",base_sha="a"*40,author_sha="b"*40))
        assert not (root/"inverted").exists() and files(base)==before
    print("BRANCH_PREPARATION_TESTS_OK",flush=True)

if __name__=="__main__":main()
