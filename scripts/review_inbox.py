"""Read-only authoritative review artifacts for collaborators without local Git."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from integrate_submission import git,checkout_record
from publish_record import generate,verify_baseline,read,write,print_chunks,require,CandidateChecksFailed
from authorization import packet
from luria_sdk import Blocked
from simple_substrate import Conflict
import submissions

def review_inbox(repo,sha,out):
    """The caller selects a trusted authoritative Git commit; no ref mutation."""
    out.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as tmp:
        record=Path(tmp)/"record";checkout_record(repo,sha,record)
        config=read(record/"publication.json")
        desc=verify_baseline(record/"baseline",config)
        states={}
        for id,raw in submissions.load(record).items():
            source=record/"submitted"/(id+".json")
            dest=out/id
            try:
                result=generate(record/"baseline",config,source,dest)
            except (Conflict,ValueError) as e:
                if dest.exists():shutil.rmtree(dest)
                states[id]={"state":"blocked" if isinstance(e,Blocked) else "not_ready","reason":str(e)}
                if isinstance(e,CandidateChecksFailed):states[id]["failed_checks"]=e.findings
                continue
            reviewed=read(dest/"contributions"/id/"review.json")
            write(dest/"packet.json",{"state":"reviewed","packet":packet(raw,reviewed,sha)})
            states[id]={"state":"reviewed","result":result}
        batch=None
        if len(states)>=2:
            from batch_publication import review_order
            plan=review_order(record,sha,out/"batch")
            if plan is not None:
                batch={"state":"reviewed","order":[s["packet"]["id"] for s in plan["steps"]],
                       "result":plan["steps"][-1]["result"],"packet":"batch/packet.json"}
        report={"authority":"refs/heads/main","git_head":sha,"native_head":desc,"submissions":states}
        if batch is not None:report["batch"]=batch
        write(out/"inbox.json",report)
        return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path.cwd())
    p.add_argument("--git-head",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    # Workflow supplies github.sha and checks github.ref separately. The
    # local command trusts that the caller selected the authoritative commit.
    require(git(a.repo,"rev-parse","HEAD").decode().strip()==a.git_head,"checkout differs from requested authoritative commit")
    review_inbox(a.repo,a.git_head,a.output)
    print_chunks(a.output)
if __name__=="__main__":main()
