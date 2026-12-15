"""Prepare and stage one authorized integration using the fetched main ref.

No pushes, merges, checkout edits or main-ref writes. The local ref guard
is atomic; protected-main required checks must guard the remote transition.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID
import shutil

sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import generate,validate_pr,verify_baseline,open_base,read,write,files,require
from authorization import packet,authorize,verify,digest
from luria_sdk.concurrent import historical_hash
from luria_sdk.transport import snapshot
from simple_substrate import Store, Conflict
from pyoxigraph import Literal
import submissions

AUTHORITY="refs/remotes/origin/main"

def git(repo,*args,data=None,env=None):
    return subprocess.run(["git","-C",str(repo),*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,env=env).stdout

def ref(repo,name=AUTHORITY):
    return git(repo,"rev-parse","--verify",name).decode().strip()

def optional_ref(repo,name):
    result=subprocess.run(["git","-C",str(repo),"show-ref","--verify","--hash",name],capture_output=True)
    if result.returncode==1 or result.returncode==128:return None
    result.check_returncode();return result.stdout.decode().strip()

def checkout_record(repo,sha,out):
    # Read exact committed blobs without relying on the caller's worktree.
    for line in git(repo,"ls-tree","-rz",sha,"--","project-record").split(b"\0"):
        if not line:continue
        meta,name=line.split(b"\t",1);mode,kind,oid=meta.decode().split()
        path=Path(name.decode())
        require(mode=="100644" and kind=="blob" and path.parts[0]=="project-record" and ".." not in path.parts,"unsupported record tree entry")
        dest=out.joinpath(*path.parts[1:]);dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(git(repo,"cat-file","blob",oid))
    require((out/"baseline/base.json").is_file(),"main record not found")

def canonical_id(id):
    require(str(UUID(id))==id,"noncanonical contribution UUID")
    return id

def published(record,id):
    """Recover publication from trusted native history plus archived receipt."""
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"db"
        desc,index=open_base(record/"baseline",db)
        with Store(db) as store,store.read() as r:
            commit=r.find_commit(UUID(id))
            archives=[p.parent for p in (record/"contributions").glob("*/contribution.json") if read(p)["id"]==id]
            require(len(archives)<=1,"duplicate archived contribution")
            if commit is None:
                require(not archives,"archive without native commit")
                return None
            require(len(archives)==1,"native commit without contribution archive")
            archive=archives[0];receipt=read(archive/"receipt.json");result=receipt["result"]
            require(id not in submissions.load(record),"published contribution still submitted")
            require(receipt["native_receipt"]["commit"]==id and result["head"]==id and result["generation"]==commit.generation,"receipt does not identify native commit")
            h,profiles=historical_hash(r,commit.generation)
            require(h==result["sha256"] and profiles=={str(Literal(result["profile"]))},"receipt result not reachable from authoritative state")
            auth=archive/"authorization.json"
            if auth.exists():verify(read(auth),(archive/"contribution.json").read_bytes(),read(archive/"review.json"))
            return {"state":"published","id":id,"authority_head":desc,"receipt":receipt,
                    "submission_sha256":digest((archive/"contribution.json").read_bytes()),
                    "authorization":read(auth) if auth.exists() else None}

def review_packet(repo,id,expected):
    canonical_id(id);sha=ref(repo)
    require(sha==expected,"fetched authoritative Git head changed")
    with TemporaryDirectory() as tmp:
        root=Path(tmp);record=root/"record";checkout_record(repo,sha,record)
        status=published(record,id)
        if status:
            require(ref(repo)==sha,"fetched authoritative Git head changed during recovery")
            return status
        config=read(record/"publication.json");source=record/"submitted"/(id+".json")
        require(source.is_file(),"contribution not submitted on main")
        verify_baseline(record/"baseline",config)
        generate(record/"baseline",config,source,root/"candidate")
        reviewed=read(root/"candidate/contributions"/id/"review.json")
        require(ref(repo)==sha,"fetched authoritative Git head changed during review")
        return {"state":"reviewed","packet":packet(source.read_bytes(),reviewed,sha)}

def transact_ref(repo,sha,name,oid,existing):
    # Verify the fetched authority and create/verify candidate in one ref transaction.
    change=("verify "+name+" "+oid if existing else "create "+name+" "+oid)
    data=("start\nverify "+AUTHORITY+" "+sha+"\n"+change+"\nprepare\ncommit\n").encode()
    git(repo,"update-ref","--stdin",data=data)

def stage(repo,auth):
    if auth.get("format")==2:
        from batch_publication import stage_batch
        return stage_batch(repo,auth)
    p=auth["packet"];id=canonical_id(p["id"]);sha=ref(repo)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);record=root/"record";checkout_record(repo,sha,record)
        status=published(record,id)
        if status:
            require(status["submission_sha256"]==p["submission_sha256"] and status["authorization"]==auth,"published contribution differs from requested authorization")
            require(ref(repo)==sha,"fetched authoritative Git head changed during recovery")
            return status
        require(sha==p["git_head"],"fetched authoritative Git head changed; request fresh review")
        source=record/"submitted"/(id+".json")
        require(source.is_file(),"contribution not submitted on main")
        verify(auth,source.read_bytes(),p["review"])
        config=read(record/"publication.json")
        approved=root/"review.json";write(approved,p["review"])
        generate(record/"baseline",config,source,root/"candidate",review_file=approved)
        head=root/"head";shutil.copytree(record,head)
        candidate=root/"candidate"
        shutil.copytree(candidate/"baseline",head/"baseline",dirs_exist_ok=True)
        shutil.copytree(candidate/"contributions",head/"contributions",dirs_exist_ok=True)
        write(head/"contributions"/id/"authorization.json",auth)
        (head/"submitted"/(id+".json")).unlink()
        # Verify the exact same transition the PR check will verify.
        validate_pr(record,head,root/"verify",base_sha=sha)
        # Re-check the fetched head before preparing Git objects as well as
        # atomically in the ref transaction below.
        require(ref(repo)==sha,"fetched authoritative Git head changed during staging")
        old,new=files(record),files(head)
        env={**os.environ,"GIT_INDEX_FILE":str(root/"index")}
        git(repo,"read-tree",sha,env=env)
        for path in sorted(set(old)|set(new)):
            if old.get(path)==new.get(path):continue
            name="project-record/"+path
            if path not in new:git(repo,"update-index","--force-remove","--",name,env=env)
            else:
                oid=git(repo,"hash-object","-w","--stdin",data=new[path]).decode().strip()
                git(repo,"update-index","--add","--cacheinfo","100644,"+oid+","+name,env=env)
        tree=git(repo,"write-tree",env=env).decode().strip()
        name="refs/heads/integrate/"+id+"/"+sha[:12]
        existing=optional_ref(repo,name)
        if existing:
            require(git(repo,"rev-list","--parents","-n","1",existing).decode().split()==[existing,sha],"candidate branch has unexpected parent")
            require(git(repo,"rev-parse",existing+"^{tree}").decode().strip()==tree,"candidate branch has different content")
            oid=existing
        else:
            oid=git(repo,"commit-tree",tree,"-p",sha,"-m","Integrate contribution "+id).decode().strip()
        transact_ref(repo,sha,name,oid,existing)
        return {"state":"candidate","id":id,"branch":name.removeprefix("refs/heads/"),"commit":oid,
                "git_base":sha,"result":read(head/"baseline/base.json"),"reused":bool(existing)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path.cwd())
    sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("review");q.add_argument("id");q.add_argument("--expected-git-head",required=True)
    q=sub.add_parser("authorize");q.add_argument("--packet",type=Path,required=True);q.add_argument("--actor",required=True);q.add_argument("--reason",required=True)
    q=sub.add_parser("stage");q.add_argument("--authorization",type=Path,required=True)
    q=sub.add_parser("status");q.add_argument("id")
    a=p.parse_args()
    try:
        if a.cmd=="review":result=review_packet(a.repo,a.id,a.expected_git_head)
        elif a.cmd=="authorize":
            obj=read(a.packet);result=authorize(obj["packet"],actor=a.actor,reason=a.reason)
        elif a.cmd=="stage":
            # Validation logs go to stderr, leaving stdout machine-readable.
            from contextlib import redirect_stdout
            with redirect_stdout(sys.stderr):result=stage(a.repo,read(a.authorization))
        else:
            id=canonical_id(a.id);sha=ref(a.repo)
            with TemporaryDirectory() as tmp:
                record=Path(tmp)/"record";checkout_record(a.repo,sha,record)
                result=published(record,id) or {"state":"submitted" if id in submissions.load(record) else "unknown","id":id,"git_head":sha}
                require(ref(a.repo)==sha,"fetched authoritative Git head changed")
        print(json.dumps(result,indent=2,sort_keys=True,ensure_ascii=False))
        return 0
    except (Conflict,ValueError,KeyError,TypeError,OSError,subprocess.CalledProcessError) as e:
        print(str(e),file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
