"""Independent replay and guarded staging of ordered native publications."""
import argparse
import json
from time import perf_counter
from copy import deepcopy
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from uuid import UUID, uuid4

sys.path.insert(0,str(Path(__file__).resolve().parent))
from authorization import authorize, canonical, digest
from batch_publication import review_order
from integrate_submission import git, ref, stage, AUTHORITY, checkout_record
from publish_record import read, write, validate_pr
from test_publish_record import submit, rejected, quiet
from luria_sdk import intent

from mechanism_fixture import FIXTURE, LIVE, copy_record, describe

ROOT=FIXTURE


def main(source=ROOT):
    with TemporaryDirectory() as tmp:
        root=Path(tmp); repo=root/"repo"; repo.mkdir()
        git(repo,"init","-q","-b","main")
        git(repo,"config","user.name","Fixture")
        git(repo,"config","user.email","fixture@example.invalid")
        record=copy_record(repo/"project-record",source)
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


def dependent_amendment(source=ROOT):
    """Create two constituents and the dependent object in one publication."""
    from luria_sdk import contribution, restore, load, first_identity
    from simple_substrate import Store
    from publish_record import generate
    import submissions
    with TemporaryDirectory() as tmp:
        root=Path(tmp); before=copy_record(root/"before",source)
        base=read(before/"baseline/base.json")
        dbpath=root/"profile-db"
        restore(dbpath,base,(before/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
        with Store(dbpath) as db,db.read() as r:p=deepcopy(load(r))
        # Avoid incidental collisions with live grammar.
        suffix=uuid4().hex
        component="TEST_COMPONENT_"+suffix
        composite="TEST_COMPOSITE_"+suffix
        create_component="test-component-"+suffix
        create_composite="test-composite-"+suffix
        fields={"code":{"kind":"text","many":False,"required":False},
                "status":{"kind":"vocabulary","many":False,"closed":True,"terms":{"Described":{}}}}
        p["catalog"]["schemes"][component]={"title":"Fixture component","fields":deepcopy(fields)}
        p["catalog"]["schemes"][composite]={"title":"Fixture composite","fields":{**deepcopy(fields),
            "parts":{"kind":"reference","many":True,"required":True,"targets":[component,"OBSERVATION"]}}}
        p["actions"][create_component]={"label":"Fixture component","operation":"create",
            "scheme":component,"inputs":[],"required":[],"fixed":{"status":"Described"},
            "allocate_label":{"field":"code","prefix":"FIX-C-"+suffix+"-","width":3}}
        p["actions"][create_composite]={"label":"Fixture composite","operation":"create",
            "scheme":composite,"inputs":["parts"],"required":["parts"],"fixed":{"status":"Described"},
            "allocate_label":{"field":"code","prefix":"FIX-P-"+suffix+"-","width":3}}
        a=contribution(base,actor="Fixture",reason="Introduce grammar and part",
                       action=create_component,inputs={"title":"Part A","body":"Fixture"},profile=p)
        b=intent(base,actor="Fixture",reason="Independent part",
                 action="observe",inputs={"code":"TEST-PART-"+suffix,"title":"Part B","body":"Fixture","source":"CI"},
                 rebase=True,allow_profile_extension=True)
        c=contribution(base,actor="Fixture",reason="Compose parts",action=create_composite,
                       inputs={"title":"Composite","body":"Fixture","parts":[str(first_identity(a["id"])),str(first_identity(b["id"]))]},
                       profile=p,depends_on=[a["id"],b["id"]])
        submitted=root/"submitted";shutil.copytree(before,submitted)
        for item in (a,b,c):submit(submitted,item)
        head="a"*40
        config=read(before/"publication.json")
        rejected(lambda:generate(before/"baseline",config,submitted/"submitted"/(c["id"]+".json"),root/"blocked"),
                 "awaiting committed dependencies")
        log=quiet(lambda:validate_pr(before,submitted,root/"submission-review",base_sha=head))
        assert "SUBMISSION_DEPENDENCY_CHAIN_OK "+c["id"] in log
        # Authoring profile is retained even when the declarations were installed by A.
        order=[a["id"],b["id"],c["id"]]
        pck=review_order(submitted,head,root/"batch",order)
        assert pck["steps"][-1]["packet"]["review"]["depends_on"]==c["depends_on"]
        assert pck["steps"][-1]["packet"]["review"]["reconciled"]
        assert pck["steps"][-1]["result"]["generation"]==base["generation"]+3
        assert pck["steps"][-1]["result"]["profile"]==pck["steps"][0]["result"]["profile"]
        assert pck["steps"][-1]["packet"]["review"]["identity"]==str(first_identity(c["id"]))
        proposed=review_order(submitted,head,root/"suggested")
        ids=[s["packet"]["id"] for s in proposed["steps"]]
        assert set(ids)==set(order) and ids[-1]==c["id"]
        rejected(lambda:review_order(submitted,head,root/"reversed",[c["id"],a["id"],b["id"]]),"dependencies")
        bad=deepcopy(c);bad["depends_on"]=[c["id"]]
        rejected(lambda:submissions.validate_dependencies({bad["id"]:__import__("json").dumps(bad).encode()}),"dependencies")
        bad=deepcopy(c);bad["action"]["inputs"]["parts"]=[str(uuid4())]
        invalid=root/"invalid";shutil.copytree(submitted,invalid);submit(invalid,bad)
        rejected(lambda:validate_pr(before,invalid,root/"invalid-review",base_sha=head))
        auth=authorize(pck,actor="Fixture reviewer",reason="One reviewed composition")
        candidate=root/"candidate";shutil.copytree(submitted,candidate)
        shutil.copytree(root/"batch"/"baseline",candidate/"baseline",dirs_exist_ok=True)
        shutil.copytree(root/"batch"/"contributions",candidate/"contributions",dirs_exist_ok=True)
        for id in order:
            write(candidate/"contributions"/id/"authorization.json",auth)
            (candidate/"submitted"/(id+".json")).unlink()
        log=quiet(lambda:validate_pr(submitted,candidate,root/"replay",base_sha=head))
        assert log.count("PUBLICATION_BATCH_STEP_VERIFIED")==3
        assert read(candidate/"baseline/base.json")==pck["steps"][-1]["result"]
    print("DEPENDENT_AMENDMENT_BATCH_OK",flush=True)


def larger_proposal_batch():
    """Nine proposals in one review/approval, including a nine-member closure.

    The G17 fixture deliberately supplies a stable grammar and evidence
    source, independent of subsequent live adoption and scheme changes.
    Nine is the first case the former ceiling rejected, not a new maximum.
    """
    from authorization import verify_batch
    from publish_record import files
    fixture=FIXTURE
    with TemporaryDirectory() as tmp:
        root=Path(tmp); before=copy_record(root/"before",fixture)
        base=read(before/"baseline/base.json")
        assert base["generation"]==17
        evidence=read(before/"baseline/index.json")["identities"]["OBS-001"]
        suffix=uuid4().hex
        submitted=root/"submitted";shutil.copytree(before,submitted)
        order=[]
        for n in range(9):
            code=f"TEST-LARGE-BATCH-{suffix}-{n}"
            # Eight independent proposals and one depending on all eight.
            c=intent(base,actor="Fixture",reason="Stage without arbitrary count cap",
                     action="propose",inputs={"code":code,"title":code,
                     "body":"Disposable proposal, not adopted.","condition":"Fixture only",
                     "evidence":[evidence]},rebase=True,
                     depends_on=order.copy() if n==8 else [])
            submit(submitted,c);order.append(c["id"])
        head="a"*40
        original=files(submitted)
        log=quiet(lambda:validate_pr(before,submitted,root/"submission-review",base_sha=head))
        assert log.count("PUBLICATION_CANDIDATE_OK")==8
        assert "SUBMISSION_DEPENDENCY_CHAIN_OK "+order[-1] in log
        # Suggested and explicit review must cover the entire eligible set.
        suggested=review_order(submitted,head,root/"suggested")
        suggested_order=[s["packet"]["id"] for s in suggested["steps"]]
        assert len(suggested_order)==9 and set(suggested_order)==set(order)
        assert suggested_order[-1]==order[-1]
        assert read(root/"suggested"/"summary.json")["not_selected"]=={}
        plan=review_order(submitted,head,root/"explicit",order)
        assert [s["packet"]["id"] for s in plan["steps"]]==order
        for n,step in enumerate(plan["steps"]):
            assert step["packet"]["integration_base"]==(base if n==0 else plan["steps"][n-1]["result"])
            assert step["result"]["generation"]==base["generation"]+n+1
            assert step["packet"]["review"]["eligible"]
        assert files(submitted)==original
        auth=authorize(plan,actor="Fixture reviewer",reason="Approve all nine separate native transitions")
        assert verify_batch(auth)==plan["steps"]
        candidate=root/"candidate";shutil.copytree(submitted,candidate)
        shutil.copytree(root/"explicit"/"baseline",candidate/"baseline",dirs_exist_ok=True)
        shutil.copytree(root/"explicit"/"contributions",candidate/"contributions",dirs_exist_ok=True)
        for id in order:
            write(candidate/"contributions"/id/"authorization.json",auth)
            (candidate/"submitted"/(id+".json")).unlink()
        log=quiet(lambda:validate_pr(submitted,candidate,root/"replay",base_sha=head))
        assert log.count("PUBLICATION_BATCH_STEP_VERIFIED")==9
        assert "PUBLICATION_BATCH_REPLAY_VERIFIED" in log
        assert read(candidate/"baseline/base.json")==plan["steps"][-1]["result"]
        assert files(submitted)==original
        idx=read(candidate/"baseline/index.json")
        entries=[e for e in idx["entries"] if suffix in e["code"]]
        assert len(entries)==9 and all(e["status"]=='"Proposed"' for e in entries)
    print("UNBOUNDED_BATCH_REVIEW_OK",flush=True)


def dependency_scheduler():
    """Compare exact successful packets and prove the deferred work was avoided."""
    from publish_record import files, generate
    from unittest.mock import patch
    import publish_record
    with TemporaryDirectory() as tmp:
        root=Path(tmp);record=copy_record(root/"record")
        base=read(record/"baseline/base.json")
        # Fixed IDs put the dependent and external-blocked intent ahead of
        # their predecessors, ensuring the test would catch the old retry loop.
        def obs(n, deps=(), code=None):
            return intent(base,id=UUID(int=n),actor="Fixture",reason="Dependency scheduling",
                          action="observe",inputs={"code":code or "TEST-SCHED-"+str(n),
                          "title":"Fixture","body":"Fixture","source":"CI"},
                          rebase=True,depends_on=list(deps))
        a=obs(10); b=obs(1,[a["id"]]); missing=str(UUID(int=100))
        external=obs(2,[missing]); downstream=obs(3,[external["id"]])
        # A prerequisite already in native history is not a pending dependency.
        historic=obs(11,[base["head"]])
        # Duplicate code fails native checks, not dependency readiness.
        collision=obs(12,code="TEST-SCHED-10")
        for c in (a,b,external,downstream,historic,collision):submit(record,c)
        original=files(record);head="a"*40
        order=[a["id"],b["id"],historic["id"]]
        with patch.object(publish_record,"generate",wraps=generate) as calls:
            p=review_order(record,head,root/"suggested")
            attempted=[call.args[2].stem for call in calls.call_args_list]
        assert attempted==order+[collision["id"]],attempted
        summary=read(root/"suggested"/"summary.json")
        assert summary["metrics"]["native_review_attempts"]==4
        assert summary["metrics"]["dependency_deferrals"]>0
        assert summary["dependency_deferred"]=={external["id"]:[missing],downstream["id"]:[external["id"]]}
        assert summary["failed_checks"][collision["id"]]["checks"]
        assert summary["failed_checks"][collision["id"]]["base"]==p["steps"][-1]["result"]
        explicit=review_order(record,head,root/"explicit",order)
        assert p==explicit
        assert files(root/"suggested"/"baseline")==files(root/"explicit"/"baseline")
        assert files(root/"suggested"/"contributions")==files(root/"explicit"/"contributions")
        assert files(record)==original
        # Explicit bad order is still a native rejection, not a deferral.
        with patch.object(publish_record,"generate",wraps=generate) as calls:
            rejected(lambda:review_order(record,head,root/"bad-order",[b["id"],a["id"]]),"dependencies")
            assert calls.call_count==1
    print("DEPENDENCY_SCHEDULER_OK",flush=True)



def label_collision_scheduler():
    """An automatic allocation must not steal a ready explicit claim."""
    from luria_sdk import restore, load, contribution, first_identity
    from luria_sdk.runtime import allocate_label
    from simple_substrate import Store
    from publish_record import files, generate
    from unittest.mock import patch
    import publish_record
    with TemporaryDirectory() as tmp:
        root=Path(tmp); record=copy_record(root/"record")
        base=read(record/"baseline/base.json")
        dbpath=root/"profile-db"
        restore(dbpath,base,(record/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
        with Store(dbpath) as db,db.read() as r:
            p=deepcopy(load(r))
        # Introduce an allocator through ordinary reviewed profile amendment,
        # not by assuming the pinned fixture or live grammar contains one.
        name="test-label-collision-auto"
        while name in p["actions"]:name+="-fixture"
        spec={"field":"code","prefix":"TEST-LABEL-","width":3}
        p["actions"][name]={"label":"Fixture auto","operation":"create",
                             "scheme":"OBSERVATION","inputs":["source"],"required":["source"],
                             "fixed":{"status":"Observed"},"allocate_label":spec}
        amendment=contribution(base,actor="Fixture",reason="Install test allocator",profile=p)
        source=submit(record,amendment)
        generate(record/"baseline",read(record/"publication.json"),source,root/"amended")
        shutil.copytree(root/"amended"/"baseline",record/"baseline",dirs_exist_ok=True)
        source.unlink()
        base=read(record/"baseline/base.json")
        dbpath=root/"amended-db"
        restore(dbpath,base,(record/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
        with Store(dbpath) as db,db.read() as r:
            claimed=allocate_label(r,spec)
        def obs(n,action,code=None,deps=(),valid=True):
            inputs={"title":"Fixture","body":"Fixture only","source":"CI"}
            if code is not None:inputs["code"]=code
            if not valid:del inputs["source"]
            return intent(base,id=UUID(int=n),actor="Fixture",reason="Collision test",
                          action=action,inputs=inputs,rebase=True,depends_on=list(deps))
        auto=obs(1,name)
        claim=obs(5,"observe",claimed)
        dependent=obs(2,"observe","TEST-DEPENDENT",[claim["id"]])
        invalid=obs(3,"observe",claimed,valid=False)
        blocked=obs(4,"observe",claimed,[str(UUID(int=100))])
        unrelated=obs(6,"observe","TEST-OTHER")
        for c in (auto,claim,dependent,invalid,blocked,unrelated):submit(record,c)
        original=files(record); head="a"*40
        with patch.object(publish_record,"generate",wraps=generate) as calls:
            packet=review_order(record,head,root/"suggested")
            attempted=[call.args[2].stem for call in calls.call_args_list]
        order=[s["packet"]["id"] for s in packet["steps"]]
        assert order==[claim["id"],auto["id"],dependent["id"],unrelated["id"]],order
        assert attempted[:2]==[invalid["id"],claim["id"]],attempted
        summary=read(root/"suggested"/"summary.json")
        assert summary["label_preemptions"]==[{"automatic":auto["id"],"claimant":claim["id"],
                                                "field":"code","label":claimed}]
        assert blocked["id"] in summary["dependency_deferred"]
        assert invalid["id"] in summary["not_selected"]
        idx=read(root/"suggested"/"baseline/index.json")["identities"]
        assert idx[claimed]==str(first_identity(claim["id"]))
        assert any(k!=claimed and k.startswith(spec["prefix"]) and v==str(first_identity(auto["id"]))
                   for k,v in idx.items())
        assert files(record)==original
        # Explicit order retains its semantics; the reversed collision is
        # rejected by the real native uniqueness check, not the scheduler.
        rejected(lambda:review_order(record,head,root/"collision",[auto["id"],claim["id"]]),
                 "failed checks")
        exact=review_order(record,head,root/"explicit",order)
        assert packet==exact
        assert files(root/"suggested"/"baseline")==files(root/"explicit"/"baseline")
        assert files(root/"suggested"/"contributions")==files(root/"explicit"/"contributions")
        # Invalid and externally blocked claims are not permanent reservations.
        (record/"submitted"/(claim["id"]+".json")).unlink()
        (record/"submitted"/(dependent["id"]+".json")).unlink()
        fallback=review_order(record,head,root/"fallback")
        assert [s["packet"]["id"] for s in fallback["steps"]]==[auto["id"],unrelated["id"]]
        assert read(root/"fallback"/"baseline/index.json")["identities"][claimed]==str(first_identity(auto["id"]))
        assert read(root/"fallback"/"summary.json")["label_preemptions"]==[]
    print("LABEL_COLLISION_SCHEDULER_OK",flush=True)


def timed(name, source, fn):
    context=describe(source)
    start=perf_counter()
    fn()
    result={"case":name, **context, "elapsed_seconds":round(perf_counter()-start,3)}
    print("MECHANISM_TIMING "+json.dumps(result,sort_keys=True),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-live",action="store_true",
                        help="also execute the two formerly live-record cases on the current record")
    args=parser.parse_args()
    timed("ordered_batch/pinned",ROOT,main)
    timed("dependent_amendment/pinned",ROOT,dependent_amendment)
    timed("nine_member/pinned",ROOT,larger_proposal_batch)
    timed("dependency_scheduler/pinned",ROOT,dependency_scheduler)
    timed("label_collision_scheduler/pinned",ROOT,label_collision_scheduler)
    if args.compare_live:
        timed("ordered_batch/live",LIVE,lambda:main(LIVE))
        timed("dependent_amendment/live",LIVE,lambda:dependent_amendment(LIVE))
