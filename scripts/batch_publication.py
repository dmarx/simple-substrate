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
from authorization import batch_packet, packet, verify_batch, verify
from simple_substrate import Conflict
import submissions


def label_conflicts(view, parsed):
    """Find exact impending collisions in the installed native grammar.

    Explicit-only create actions may claim the same scalar text field that
    another create action allocates. Ask the actual allocator, not the
    display index or a hardcoded code/prefix convention. A claim is only a
    scheduling hint; eligibility and uniqueness still require native review.
    """
    from luria_sdk import load
    from luria_sdk.runtime import allocate_label
    profile = load(view)
    actions = profile["actions"]
    schemes = profile["catalog"]["schemes"]
    automatic = {}
    explicit = {}
    for id, contribution in parsed.items():
        invocation = contribution.get("action")
        if not isinstance(invocation, dict):
            continue
        name = invocation.get("name")
        inputs = invocation.get("inputs")
        if not isinstance(name, str) or not isinstance(inputs, dict):
            continue
        action = actions.get(name)
        if not action or action["operation"] != "create":
            continue
        spec = action.get("allocate_label")
        if spec is not None:
            automatic[id] = spec
        else:
            fields = schemes[action["scheme"]]["fields"]
            raw = {**action.get("fixed", {}),
                   **{k: inputs[k] for k in action["inputs"] if k in inputs}}
            for k, value in raw.items():
                field = fields[k]
                if field["kind"] == "text" and not field["many"] and isinstance(value, str):
                    explicit.setdefault((k, value), []).append(id)
    predicted = {}
    conflicts = {}
    for id, spec in automatic.items():
        key = (spec["field"], spec["prefix"], spec["width"])
        if key not in predicted:
            predicted[key] = allocate_label(view, spec)
        value = predicted[key]
        claims = explicit.get((spec["field"], value), ())
        if claims:
            conflicts[id] = (spec["field"], value, frozenset(claims))
    return conflicts


def suggested_candidates(pending, conflicts, deps, committed):
    """Prefer ready explicit claims only at an exact collision.

    Keep the existing order otherwise. Try competing explicit claims in
    that order; a failed claim must not reserve a label or prevent trying
    the automatic candidate. No dependency or authority is inferred.
    """
    seen = set()
    for id in pending:
        if id in seen:
            continue
        if id in conflicts and all(d in committed for d in deps[id]):
            field, label, claims = conflicts[id]
            for claimant in pending:
                if (claimant in claims and claimant not in seen
                        and all(d in committed for d in deps[claimant])):
                    seen.add(claimant)
                    yield claimant, {"automatic": id, "claimant": claimant,
                                     "field": field, "label": label}
        seen.add(id)
        yield id, None


def review_order(record, git_head, out, ids=None):
    """Prepare an exact ordered chain; default considers the entire inbox.

    Prefer ordinary intents before profile amendments, break ties by UUID,
    and let ready explicit label claims precede a conflicting automatic
    allocation. Retry blocked submissions after successful steps. Explicit
    orders fail closed on any ineligible member. Never rewrite submitted bytes.
    """
    from publish_record import generate, read, write, require, inspect_baseline, CandidateChecksFailed
    from time import perf_counter
    started = perf_counter()
    raw = submissions.load(record)
    submissions.validate_dependencies(raw)
    config = read(record/"publication.json")
    explicit = ids is not None
    # Only validated format-3 and dependent format-1 envelopes have this
    # native prerequisite contract. The suggested scheduler is advisory:
    # missing membership is a necessary-condition failure, not a complete
    # diagnosis. Explicit review still executes native review for every member.
    parsed = {id:json.loads(data) for id,data in raw.items()}
    deps = {id:c.get("depends_on",[]) if c.get("format") in (1,3) else []
            for id,c in parsed.items()}
    conflicts = {}
    def inspect_labels(view):
        nonlocal conflicts
        conflicts = label_conflicts(view, parsed)
    _,committed = inspect_baseline(record/"baseline",config,
                                    {d for ds in deps.values() for d in ds} if not explicit else (),
                                    on_read=None if explicit else inspect_labels)
    if explicit:
        require(len(ids)>=2 and len(ids)==len(set(ids))
                and all(id in raw for id in ids), "invalid explicit batch order")
        pending = list(ids)
    else:
        # Preserve existing priority and retry eligible conflicts after
        # successful steps. Do not restore/review known missing dependencies.
        pending = sorted(raw, key=lambda id: (parsed[id].get("profile") is not None, id))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        baseline = record/"baseline"
        steps = []
        archives = []
        skipped = {}
        failed_checks = {}
        deferred = {}
        attempts = 0
        deferrals = 0
        label_preemptions = []
        while pending:
            progress = False
            candidates = ((id, None) for id in pending) if explicit else suggested_candidates(pending, conflicts, deps, committed)
            for id, preference in candidates:
                if not explicit:
                    missing=[d for d in deps[id] if d not in committed]
                    if missing:
                        # The history is append-only along this disposable
                        # chain. Only successful generated commits extend it.
                        deferred[id]=missing
                        skipped[id]="awaiting committed dependencies: "+", ".join(missing)
                        failed_checks.pop(id,None)
                        deferrals += 1
                        continue
                    deferred.pop(id,None)
                attempts += 1
                dest = root/str(attempts)
                try:
                    result = generate(baseline, config, record/"submitted"/(id+".json"), dest,
                                      on_successor=None if explicit else inspect_labels)
                except (Conflict, ValueError) as exc:
                    if explicit:
                        raise
                    skipped[id] = str(exc)
                    if isinstance(exc,CandidateChecksFailed):
                        failed_checks[id]=exc.findings
                    else:
                        failed_checks.pop(id,None)
                    continue
                arc = dest/"contributions"/id
                reviewed = read(arc/"review.json")
                steps.append({"packet":packet(raw[id], reviewed, git_head), "result":result})
                archives.append(arc)
                baseline = dest/"baseline"
                pending.remove(id)
                skipped.pop(id, None)
                failed_checks.pop(id,None)
                committed.add(id)
                if preference is not None:
                    label_preemptions.append(preference)
                progress = True
                break
            if not progress:
                break
        metrics={"native_review_attempts":attempts,"dependency_deferrals":deferrals,
                 "selected":len(steps),"remaining":len(pending),
                 "label_preemptions":len(label_preemptions),
                 "elapsed_seconds":round(perf_counter()-started,3)}
        print("BATCH_REVIEW_METRICS "+json.dumps(metrics,sort_keys=True),flush=True)
        if len(steps) < 2:
            # Keep the existing no-batch return contract; metrics remain in logs.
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
              "not_selected":{id:skipped[id] for id in pending},
              "dependency_deferred":{id:deferred[id] for id in pending if id in deferred},
              "label_preemptions":label_preemptions,
              "failed_checks":{id:failed_checks[id] for id in pending if id in failed_checks},
              "metrics":metrics})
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
    p.add_argument("--id",action="append",help="explicit ordered member; repeat (at least two)")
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
