"""Test ordinary, amended, invalid and stale publications against the real record."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import shutil
from copy import deepcopy
from uuid import UUID

sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import generate, validate_pr, read, write, files
from luria_sdk import contribution, restore, load
from simple_substrate import Store, Conflict

ROOT=Path(__file__).resolve().parents[1]/"project-record"

def rejected(fn):
    try:fn()
    except (Conflict,ValueError):return
    raise AssertionError("expected rejection")

def main():
    config=read(ROOT/"publication.json")
    with TemporaryDirectory() as tmp:
        path=Path(tmp);base=path/"base";shutil.copytree(ROOT,base)
        # Use the actual checked-out publication, excluding an unaccepted draft.
        if (base/"pending").exists():shutil.rmtree(base/"pending")
        desc=read(base/"baseline/base.json")
        draft=path/"draft";shutil.copytree(base,draft)
        pending=draft/"pending"
        c=contribution(desc,actor="Test fixture",reason="Exercise reusable publication",
           action="observe",inputs={"code":"TEST-REUSABLE","title":"Temporary observation","body":"Fixture only.","source":"CI"})
        write(pending/"contribution.json",c)
        result=generate(base/"baseline",config,pending,path/"candidate")
        assert result["generation"]==desc["generation"]+1
        accepted=path/"accepted";shutil.copytree(base,accepted)
        shutil.copytree(path/"candidate/baseline",accepted/"baseline",dirs_exist_ok=True)
        shutil.copytree(path/"candidate/contributions",accepted/"contributions",dirs_exist_ok=True)
        validate_pr(base,accepted,path/"replay")
        # Reject modified old receipt, changed snapshot, stale draft and changed review.
        old_receipts=list((base/"contributions").rglob("receipt.json"))
        if old_receipts:
            old=old_receipts[0].relative_to(base)
            original=(accepted/old).read_bytes()
            (accepted/old).write_bytes(original+b" ")
            rejected(lambda:validate_pr(base,accepted,path/"bad-archive"))
            (accepted/old).write_bytes(original)
        data=(accepted/"baseline/base.nq").read_bytes()
        (accepted/"baseline/base.nq").write_bytes(data+b"\n")
        rejected(lambda:validate_pr(base,accepted,path/"bad-snapshot"))
        (accepted/"baseline/base.nq").write_bytes(data)
        rejected(lambda:generate(accepted/"baseline",config,pending,path/"stale"))
        review=read(path/"candidate/contributions"/c["id"]/"review.json")
        review["eligible"]=False;write(pending/"review.json",review)
        rejected(lambda:generate(base/"baseline",config,pending,path/"bad-review"))
        # Add a project-defined action and invoke it atomically.
        native=path/"native"
        restore(native,desc,(base/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
        with Store(native) as db,db.read() as r:profile=load(r)
        profile=deepcopy(profile)
        profile["actions"]["observe-fixture"]=deepcopy(profile["actions"]["observe"])
        amended=contribution(desc,actor="Test fixture",reason="Exercise profile amendment",
            action="observe-fixture",inputs={"code":"TEST-AMENDMENT","title":"Temporary amendment observation","body":"Fixture only.","source":"CI"},profile=profile)
        other=path/"other";write(other/"contribution.json",amended)
        d=generate(base/"baseline",config,other,path/"amended")
        assert d["profile"]!=desc["profile"]
        assert read(path/"amended/baseline/index.json")["capture_status"]["governing_capture"]["matches_current_profile"] is False
    print("REUSABLE_PUBLICATION_TESTS_OK",flush=True)

if __name__=="__main__":main()
