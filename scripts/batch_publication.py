"""Ordered multi-contribution publication using existing native review/apply.

A batch is one exact Git target and one authorized chain of distinct native
transactions. No new native transaction mode, implicit approval, or bypass
of candidate checks. All work is on disposable records.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from authorization import MAX_BATCH, batch_packet, packet, verify_batch, verify
from simple_substrate import Conflict
import submissions


def review_order(record, git_head, out, ids=None):
    """Prepare an exact ordered chain; default is a bounded suggested batch.

    Prefer ordinary intents before profile amendments, break ties by UUID,
    retry blocked submissions after successful steps. Explicit orders fail
    closed on any ineligible member. Never rewrite submitted bytes.
    """
    from publish_record import generate, read, write, require, verify_baseline
    raw = submissions.load(record)
    submissions.validate_dependencies(raw)
    config = read(record/"publication.json")
    verify_baseline(record/"baseline", config)
    explicit = ids is not None
    if explicit:
        require(2 <= len(ids) <= MAX_BATCH and len(ids)==len(set(ids))
                and all(id in raw for id in ids), "invalid explicit batch order")
        pending = list(ids)
    else:
        # Format 1 profile additions follow ordinary intents; dependency
        # failures are revisited against each successful intermediate state.
        pending = sorted(raw, key=lambda id: (json.loads(raw[id]).get("profile") is not None, id))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        baseline = record/"baseline"
        steps = []
        archives = []
        skipped = {}
        attempts = 0
        while pending and len(steps) < MAX_BATCH:
            progress = False
            for id in list(pending):
                attempts += 1
                dest = root/str(attempts)
                try:
                    result = generate(baseline, config, record/"submitted"/(id+".json"), dest)
                except (Conflict, ValueError) as exc:
                    if explicit:
                        raise
                    skipped[id] = str(exc)
                    continue
                arc = dest/"contributions"/id
                reviewed = read(arc/"review.json")
                steps.append({"packet":packet(raw[id], reviewed, git_head), "result":result})
                archives.append(arc)
                baseline = dest/"baseline"
                pending.remove(id)
                skipped.pop(id, None)
                progress = True
                break
            if not progress:
                break
        if len(steps) < 2:
            return None
        p = batch_packet(git_head, steps)
        out.mkdir(parents=True, exist_ok=False)
        shutil.copytree(baseline, out/"baseline")
        for arc in archives:
            shutil.copytree(arc, out/"contributions"/arc.name)
        write(out/"packet.json", {"state":"reviewed","packet":p})
        write(out/"summary.json", {"order":[s["packet"]["id"] for s in steps],
              "steps":[{"id":s["packet"]["id"],"action":s["packet"]["review"]["action"],
                        "identity":s["packet"]["review"]["identity"],
                        "delta":s["packet"]["review"]["delta"],"result":s["result"]}
                       for s in steps],
              "not_selected":{id:skipped.get(id,"batch limit") for id in pending}})
        return p


def replay_batch(base, head, out, *, base_sha, config, extra, changes, base_subs, new_archive):
    """Verify whole-chain authorization, exact submitted bytes and replay.

    All step archives carry the identical batch authorization. A prefix,
    subset, reorder or mix of batch and single authorizations is invalid.
    Only the final baseline and every exact step receipt become published.
    """
    from publish_record import generate, read, write, files, require
    ids = {p.split("/")[0] for p in extra}
    require(len(ids)>=2, "batch requires multiple contributions")
    expected = {id+"/"+name for id in ids
                for name in ("contribution.json","review.json","receipt.json","authorization.json")}
    require(extra==expected, "incomplete or extra batch archive files")
    first = sorted(ids)[0]
    auth_bytes = new_archive[first+"/authorization.json"]
    require(all(new_archive[id+"/authorization.json"]==auth_bytes for id in ids),
            "batch members must carry identical authorization")
    auth = json.loads(auth_bytes)
    steps = verify_batch(auth)
    order = [step["packet"]["id"] for step in steps]
    require(set(order)==ids, "batch authorization must match all integrated members")
    require(base_sha is not None and auth["packet"]["git_head"]==base_sha,
            "authorization Git head differs from actual target; request fresh review")
    require(not changes.touched, "a batch cannot also add or change submissions")
    require(set(changes.withdrawn)==ids, "batch must remove exactly its integrated submissions")
    require(all(id in base_subs and base_subs[id]==new_archive[id+"/contribution.json"]
                for id in ids), "batch archive differs from submitted bytes")
    require(steps[0]["packet"]["integration_base"]==read(base/"baseline/base.json"),
            "batch starts at wrong native base")
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        baseline = base/"baseline"
        for n, step in enumerate(steps):
            id = step["packet"]["id"]
            arc = head/"contributions"/id
            reviewed = read(arc/"review.json")
            require(verify(auth, (arc/"contribution.json").read_bytes(), reviewed)==step["packet"],
                    "batch member review differs")
            require(read(baseline/"base.json")==step["packet"]["integration_base"],
                    "batch replay base differs")
            dest = Path(tmp)/str(n)
            result = generate(baseline, config, arc/"contribution.json", dest,
                              review_file=arc/"review.json")
            require(result==step["result"], "batch replay successor differs")
            replayed = dest/"contributions"/id
            (replayed/"authorization.json").write_bytes(auth_bytes)
            require(files(replayed)==files(arc), "batch receipt differs from replay")
            shutil.copytree(replayed, out/"contributions"/id)
            baseline = dest/"baseline"
            print("PUBLICATION_BATCH_STEP_VERIFIED "+id+" "+json.dumps(result,sort_keys=True),flush=True)
        require(files(baseline)==files(head/"baseline"), "batch final snapshot or projections differ")
        shutil.copytree(baseline, out/"baseline")
    print("PUBLICATION_BATCH_REPLAY_VERIFIED "+json.dumps({"order":order,"result":result},sort_keys=True),flush=True)
    return result


def stage_batch(repo, auth):
    """Stage or recover exactly the authorized chain, never mutate main."""
    import os
    from integrate_submission import (git, ref, checkout_record, published,
                                      optional_ref, transact_ref)
    from publish_record import files, read, write, require, validate_pr
    from authorization import digest, canonical
    steps = verify_batch(auth)
    order = [s["packet"]["id"] for s in steps]
    sha = ref(repo)
    with TemporaryDirectory() as tmp:
        root = Path(tmp); record = root/"record"
        checkout_record(repo, sha, record)
        statuses = [published(record,id) for id in order]
        if any(statuses):
            require(all(statuses),"batch has only partially published members")
            require(all(s["authorization"]==auth and s["receipt"]["result"]==step["result"]
                        for s,step in zip(statuses,steps)), "published batch differs from authorization")
            require(ref(repo)==sha,"fetched main changed during recovery")
            return {"state":"published","order":order,"receipts":[s["receipt"] for s in statuses],
                    "authority_head":read(record/"baseline/base.json")}
        require(sha==auth["packet"]["git_head"],"fetched authoritative Git head changed; request fresh review")
        candidate = root/"candidate"
        fresh = review_order(record,sha,candidate,order)
        require(fresh==auth["packet"],"fresh batch review differs from authorization")
        head = root/"head"; shutil.copytree(record,head)
        shutil.copytree(candidate/"baseline",head/"baseline",dirs_exist_ok=True)
        shutil.copytree(candidate/"contributions",head/"contributions",dirs_exist_ok=True)
        for id in order:
            write(head/"contributions"/id/"authorization.json",auth)
            (head/"submitted"/(id+".json")).unlink()
        validate_pr(record,head,root/"verify",base_sha=sha)
        require(ref(repo)==sha,"fetched main changed during staging")
        old,new=files(record),files(head)
        env={**os.environ,"GIT_INDEX_FILE":str(root/"index")}
        git(repo,"read-tree",sha,env=env)
        for path in sorted(set(old)|set(new)):
            if old.get(path)==new.get(path):continue
            name="project-record/"+path
            if path not in new:
                git(repo,"update-index","--force-remove","--",name,env=env)
            else:
                oid=git(repo,"hash-object","-w","--stdin",data=new[path]).decode().strip()
                git(repo,"update-index","--add","--cacheinfo","100644,"+oid+","+name,env=env)
        tree=git(repo,"write-tree",env=env).decode().strip()
        name="refs/heads/integrate-batch/"+digest(canonical(auth["packet"]))[:24]+"/"+sha[:12]
        existing=optional_ref(repo,name)
        if existing:
            require(git(repo,"rev-list","--parents","-n","1",existing).decode().split()==[existing,sha],
                    "candidate branch has unexpected parent")
            require(git(repo,"rev-parse",existing+"^{tree}").decode().strip()==tree,
                    "candidate branch has different content")
            oid=existing
        else:
            oid=git(repo,"commit-tree",tree,"-p",sha,"-m","Integrate ordered batch "+", ".join(order)).decode().strip()
        transact_ref(repo,sha,name,oid,existing)
        return {"state":"candidate","order":order,"branch":name.removeprefix("refs/heads/"),
                "commit":oid,"git_base":sha,"result":read(head/"baseline/base.json"),"reused":bool(existing)}


def main():
    from integrate_submission import checkout_record, ref
    from publish_record import print_chunks, require
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path.cwd())
    p.add_argument("--git-head",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--id",action="append",help="explicit ordered member; repeat (2–8)")
    a=p.parse_args()
    require(ref(a.repo)==a.git_head,"fetched main differs")
    with TemporaryDirectory() as tmp:
        record=Path(tmp)/"record"
        checkout_record(a.repo,a.git_head,record)
        result=review_order(record,a.git_head,a.output,a.id)
        require(result is not None,"fewer than two eligible members")
        require(ref(a.repo)==a.git_head,"fetched main changed")
    print_chunks(a.output)


if __name__=="__main__":
    main()
