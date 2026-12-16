# scripts/test_publish_record.py
"""Test submitted, integrated, amended, invalid and stale publications against pinned G17 inputs."""
import io
import json
from contextlib import redirect_stdout
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import shutil
from copy import deepcopy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import generate, validate_pr, read, write
from luria_sdk import contribution, restore, load
from authorization import packet,authorize
from simple_substrate import Store, Conflict

from mechanism_fixture import FIXTURE, copy_record

ROOT=FIXTURE


def rejected(fn,expect=""):
    try:fn()
    except (Conflict,ValueError) as e:
        assert expect in str(e),(expect,str(e))
        return
    raise AssertionError("expected rejection")


def observation(desc,code):
    return contribution(desc,actor="Test fixture",reason="Exercise "+code,action="observe",
        inputs={"code":code,"title":"Temporary "+code,"body":"Fixture only.","source":"CI"})


def submit(record,c):
    path=record/"submitted"/(c["id"]+".json");write(path,c);return path


def integrate(path,before,id,name):
    """What an owner commits: the candidate for one submission, with its submission removed."""
    after=path/name;shutil.copytree(before,after)
    out=path/(name+"-candidate")
    generate(before/"baseline",read(before/"publication.json"),before/"submitted"/(id+".json"),out)
    shutil.copytree(out/"baseline",after/"baseline",dirs_exist_ok=True)
    shutil.copytree(out/"contributions",after/"contributions",dirs_exist_ok=True)
    archive=after/"contributions"/id
    write(archive/"authorization.json",authorize(packet((archive/"contribution.json").read_bytes(),read(archive/"review.json"),"0"*40),actor="Fixture reviewer",reason="Test only"))
    (after/"submitted"/(id+".json")).unlink()
    return after


def quiet(fn):
    buf=io.StringIO()
    with redirect_stdout(buf):fn()
    return buf.getvalue()


def main():
    config=read(ROOT/"publication.json")
    with TemporaryDirectory() as tmp:
        path=Path(tmp);base=copy_record(path/"base",ROOT)
        desc=read(base/"baseline/base.json")

        # Two independent submissions in one PR: each reviewed, each gets a candidate.
        a=observation(desc,"TEST-A");b=observation(desc,"TEST-B")
        submitted=path/"submitted";shutil.copytree(base,submitted)
        submit(submitted,a);submit(submitted,b)
        log=quiet(lambda:validate_pr(base,submitted,path/"submit-out"))
        assert log.count("PUBLICATION_CANDIDATE_OK")==2,log
        assert (path/"submit-out"/a["id"]/"baseline/base.nq").exists()
        assert (path/"submit-out"/b["id"]/"baseline/base.nq").exists()

        # Integrate A with B still open: verify the transition without speculative work.
        accepted=integrate(path,submitted,a["id"],"accepted")
        with patch("publish_record.report",side_effect=AssertionError("unexpected advisory review")):
            log=quiet(lambda:validate_pr(submitted,accepted,path/"replay"))
            assert "PUBLICATION_REPLAY_VERIFIED" in log,log
            log=quiet(lambda:validate_pr(accepted,accepted,path/"noop"))
            assert "BASELINE_UNCHANGED" in log,log
        # Explicit diagnostics still identify stale submissions without failing.
        log=quiet(lambda:validate_pr(accepted,accepted,path/"advisory",review_unchanged=True))
        assert "SUBMISSION_NOT_READY "+b["id"] in log,log

        # Integration must remove its submission and archive exactly what was submitted.
        kept=path/"kept";shutil.copytree(accepted,kept);submit(kept,a)
        rejected(lambda:validate_pr(submitted,kept,path/"kept-out"),"still in submitted")
        edited=path/"edited";shutil.copytree(accepted,edited)
        archived=edited/"contributions"/a["id"]/"contribution.json"
        archived.write_bytes(archived.read_bytes()+b"\n")
        rejected(lambda:validate_pr(submitted,edited,path/"edited-out"),"differs from its submission")
        # Integration cannot carry a new submission too.
        extra=path/"extra";shutil.copytree(accepted,extra);submit(extra,observation(read(accepted/"baseline/base.json"),"TEST-C"))
        rejected(lambda:validate_pr(submitted,extra,path/"extra-out"),"cannot also add")

        # A new submission must be based on the current baseline.
        stale=path/"stale";shutil.copytree(accepted,stale);submit(stale,observation(desc,"TEST-STALE"))
        rejected(lambda:validate_pr(accepted,stale,path/"stale-out"),"not based on the current baseline")
        # A file name that is not the contribution id, and the retired pending/ slot.
        misnamed=path/"misnamed";shutil.copytree(base,misnamed)
        write(misnamed/"submitted"/(b["id"]+".json"),a)
        rejected(lambda:validate_pr(base,misnamed,path/"misnamed-out"),"does not match the file name")
        legacy=path/"legacy";shutil.copytree(base,legacy);write(legacy/"pending"/"contribution.json",a)
        rejected(lambda:validate_pr(base,legacy,path/"legacy-out"),"pending/ is no longer read")

        # Reject a modified old receipt, a changed snapshot and a changed review.
        # The pinned fixture has no archived receipts. A's genuinely integrated
        # receipt is now an old receipt relative to the next transition.
        tampered=path/"tampered-old";shutil.copytree(accepted,tampered)
        old=tampered/"contributions"/a["id"]/"receipt.json"
        old.write_bytes(old.read_bytes()+b" ")
        rejected(lambda:validate_pr(accepted,tampered,path/"bad-archive"),"existing receipt archive changed")
        data=(accepted/"baseline/base.nq").read_bytes()
        (accepted/"baseline/base.nq").write_bytes(data+b"\n")
        rejected(lambda:validate_pr(submitted,accepted,path/"bad-snapshot"))
        (accepted/"baseline/base.nq").write_bytes(data)
        review=read(path/"submit-out"/a["id"]/"contributions"/a["id"]/"review.json")
        review["eligible"]=False;bad_review=write_review(path/"bad-review.json",review)
        rejected(lambda:generate(base/"baseline",config,submitted/"submitted"/(a["id"]+".json"),path/"bad-review",review_file=bad_review),"supplied review differs")

        # Add a project-defined action and invoke it atomically.
        native=path/"native"
        restore(native,desc,(base/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
        with Store(native) as db,db.read() as r:profile=load(r)
        profile=deepcopy(profile)
        profile["actions"]["observe-fixture"]=deepcopy(profile["actions"]["observe"])
        amended=contribution(desc,actor="Test fixture",reason="Exercise profile amendment",
            action="observe-fixture",inputs={"code":"TEST-AMENDMENT","title":"Temporary amendment observation","body":"Fixture only.","source":"CI"},profile=profile)
        d=generate(base/"baseline",config,write_review(path/"amended.json",amended),path/"amended")
        assert d["profile"]!=desc["profile"]
        assert read(path/"amended/baseline/index.json")["capture_status"]["governing_capture"]["matches_current_profile"] is False
    print("REUSABLE_PUBLICATION_TESTS_OK",flush=True)


def write_review(path,value):
    write(path,value);return path


if __name__=="__main__":main()
