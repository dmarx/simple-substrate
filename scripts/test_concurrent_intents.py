"""Concurrent intents against the actual published project, with native checks."""
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import sys
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import generate,validate_pr,read,write
from test_publish_record import quiet,submit,integrate,rejected
from luria_sdk import intent,first_identity,review_difference,Blocked,review,apply,restore,snapshot,load,contribution
from luria_sdk.runtime import field,effective_fields
from simple_substrate import Store,Conflict
from pyoxigraph import Literal

ROOT=Path(__file__).resolve().parents[1]/"project-record"

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);record=root/"record";shutil.copytree(ROOT,record)
        if (record/"submitted").exists():shutil.rmtree(record/"submitted")
        desc=read(record/"baseline/base.json");config=read(record/"publication.json")
        native=root/"db"
        restore(native,desc,(record/"baseline/base.nq").read_bytes(),trusted_sha256=desc["sha256"])
        with Store(native) as db:
            with db.read() as r:p=load(r)
            # Exercise label allocation using a disposable action, never
            # overwrite a live declaration. The actual published profile can
            # already contain observe-auto (as of G19).
            name="test-fixture-observe-auto"
            while name in p["actions"]:name+="-fixture"
            new=deepcopy(p)
            new["actions"][name]={"operation":"create","scheme":"OBSERVATION","inputs":["source"],"required":["source"],"fixed":{"status":"Observed"},"allocate_label":{"field":"code","prefix":"OBS-","width":3}}
            amendment=contribution(desc,actor="Test",reason="Opt in to fixture label allocation",profile=new)
            apply(db,amendment,review(db,amendment))
            with db.read() as r:
                base,data=snapshot(r)
                installed=load(r)
                assert all(installed["actions"][k]==v for k,v in p["actions"].items())
                assert installed["actions"][name]==new["actions"][name]
            def obs(title):
                return intent(base,actor="Test",reason=title,action=name,inputs={"title":title,"body":"Fixture only","source":"CI"},rebase=True)
            a=obs("Concurrent A");b=obs("Concurrent B")
            ids=read(record/"baseline/index.json")["identities"]
            # Stable identity, not the mutable historical PROP-003 label.
            mvp="bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
            assert mvp in ids.values()
            # Dependency is explicit; permanent target is knowable before A exists.
            d=intent(base,actor="Test",reason="Evaluate",action="record-evaluation-evidence",inputs={"source":mvp,"target":str(first_identity(a["id"]))},depends_on=[a["id"]],rebase=True)
            try:review(db,d)
            except Blocked:pass
            else:raise AssertionError("dependency not blocked")
            ra=review(db,a);rb=review(db,b)
            assert ra["identity"]==str(first_identity(a["id"]))
            assert rb["identity"]==str(first_identity(b["id"]))
            apply(db,a,ra)
            rejected(lambda:apply(db,b,rb),"review differs")
            fresh=review(db,b)
            assert fresh["authored_base"]==base and fresh["rebased"] and fresh["base"]["generation"]==base["generation"]+1
            assert fresh["identity"]==rb["identity"]
            diff=review_difference(rb,fresh);assert diff["materially_changed"] and "delta" in diff["changed"]
            apply(db,b,fresh)
            apply(db,d,review(db,d))
            with db.read() as r:
                labels=[next(iter(r.values(first_identity(c["id"]),field("code")))).value for c in (a,b)]
                assert labels[0]!=labels[1] and int(labels[1].split("-")[-1])==int(labels[0].split("-")[-1])+1
                current,_=snapshot(r)
            # False inspected hashes, stale profile, replay, and field guard.
            forged=obs("Forged");forged["base"]={**base,"sha256":"0"*64}
            rejected(lambda:review(db,forged),"inspected snapshot")
            rejected(lambda:review(db,a),"already committed")
            entry=mvp
            # The live decision may already have an approval basis. Guard
            # the actual inspected effective value, not historical absence.
            with db.read() as r:
                fields=load(r)["catalog"]["schemes"]["DECISION"]["fields"]
                before=effective_fields(r,UUID(entry),fields).get("basis")
            guard={"entry":entry,"scheme":"DECISION","field":"basis","equals":before}
            first="Test only" if before!="Test only" else "Test only (changed)"
            competing="Other" if before!="Other" else "Other (changed)"
            edit=intent(current,actor="Test",reason="Basis",action="record-approval-basis",inputs={"entry":entry,"value":first},requires=[guard],rebase=True)
            other=intent(current,actor="Test",reason="Basis other",action="record-approval-basis",inputs={"entry":entry,"value":competing},requires=[guard],rebase=True)
            # Both can be reviewed on their common inspected base.
            reviewed=review(db,edit)
            assert review(db,other)["eligible"]
            apply(db,edit,reviewed)
            rejected(lambda:review(db,other),"field precondition failed")
            with db.read() as r:
                assert effective_fields(r,UUID(entry),fields).get("basis")==first
            # Historical review never changes the immutable draft.
            assert b["base"]==base
        # Exercise Git publication with stale v3 draft, no profile changes.
        x=intent(desc,actor="Test",reason="X",action="observe",inputs={"code":"TEST-X","title":"X","body":"X","source":"CI"},rebase=True)
        y=intent(desc,actor="Test",reason="Y",action="observe",inputs={"code":"TEST-Y","title":"Y","body":"Y","source":"CI"},rebase=True)
        dep=intent(desc,actor="Test",reason="D",action="record-evaluation-evidence",inputs={"source":mvp,"target":str(first_identity(x["id"]))},depends_on=[x["id"]],rebase=True)
        submitted=root/"submitted";shutil.copytree(record,submitted)
        for c in (x,y,dep):submit(submitted,c)
        log=quiet(lambda:validate_pr(record,submitted,root/"candidates"))
        assert "SUBMISSION_DEPENDENCY_CHAIN_OK "+dep["id"] in log
        accepted=integrate(root,submitted,x["id"],"accepted")
        log=quiet(lambda:validate_pr(submitted,accepted,root/"replay"))
        assert "SUBMISSION_ELIGIBLE "+y["id"] in log and "SUBMISSION_ELIGIBLE "+dep["id"] in log
        second=integrate(root,accepted,y["id"],"second")
        quiet(lambda:validate_pr(accepted,second,root/"replay2"))
        third=integrate(root,second,dep["id"],"third")
        quiet(lambda:validate_pr(second,third,root/"replay3"))
        assert read(third/"baseline/base.json")["generation"]==desc["generation"]+3
        import submissions
        one=deepcopy(x);two=deepcopy(y);one["depends_on"]=[two["id"]];two["depends_on"]=[one["id"]]
        rejected(lambda:submissions.validate_dependencies({c["id"]:json.dumps(c).encode() for c in (one,two)}),"dependency cycle")
    print("CONCURRENT_INTENTS_OK",flush=True)

if __name__=="__main__":main()
