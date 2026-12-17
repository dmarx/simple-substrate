"""Review submitted contributions and verify publications against a trusted Git base.

Project projection is configuration; all mutation uses the installed SDK.
This wrapper does not authorize a merge, mutate a source checkout or sign
a receipt. Any number of contributions may be submitted as
submitted/<contribution id>.json; each publication integrates one contribution or an ordered chain against
the exact current baseline. Historical authorization-bearing publications
retain their original verification path.
"""
import argparse
from hashlib import sha256
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from pyoxigraph import Literal
from simple_substrate import Store, Conflict
from luria_sdk import load, preview, snapshot, restore, review, apply
from luria_sdk.runtime import uid, GENERATION, SELECTION, VIEW, PARAMETERS, DIGEST
from luria_sdk.transport import satisfied
from luria_sdk.concurrent import Blocked, validate as validate_intent
from luria_sdk.documents import render_documents

import sys
# -I does not add this script's directory to sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
import submissions
from submissions import SUBMITTED
from authorization import verify as verify_authorization


def read(path):return json.loads(path.read_text(encoding="utf-8"))


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def files(path):
    return {p.relative_to(path).as_posix():p.read_bytes() for p in path.rglob("*") if p.is_file()}


def require(condition,message):
    if not condition:raise Conflict(message)


def committed_checks(r):
    for rule in load(r).get("checks",[]):
        value=r.query(rule["query"])
        result={"kind":"ask","value":value} if type(value) is bool else {"kind":"rows","rows":value}
        require(satisfied(rule["expect"],result),"committed policy failure: "+rule.get("name","unnamed"))


def selected_view(profile,spec):
    """Resolve an explicit publication slot without rewriting a native view."""
    name=spec["name"]
    preferred=spec.get("preferred_view")
    preferences=spec.get("preferred_views")
    if "preferred_views" in spec:
        require("preferred_view" not in spec,"ambiguous preferred views")
        require(isinstance(preferences,list) and bool(preferences)
                and all(isinstance(v,str) and bool(v) for v in preferences)
                and len(preferences)==len(set(preferences)),"invalid preferred views")
    elif preferred is not None:
        require(isinstance(preferred,str) and bool(preferred),"invalid preferred view")
        preferences=[preferred]
    else:
        preferences=[]
    name=next((v for v in preferences if v in profile["views"]),name)
    require(name in profile["views"],"publication view is not installed: "+name)
    return name


def projections(r,descriptor,config,previous_index):
    require(config["format"]==1,"unsupported publication config")
    spec=config["index"]
    rows=r.query(spec["query"])
    identities={}
    for row in rows:
        key=row[spec["key"]]
        require(isinstance(key,Literal),"index key must be literal")
        require(key.value not in identities,"duplicate publication index key")
        identities[key.value]=str(uid(row[spec["identity"]]))
    require(len(set(identities.values()))==len(identities),"duplicate indexed identity")
    entries=[{k:None if v is None else str(v) for k,v in row.items()} for row in rows]
    index={"base":descriptor,"entries":entries,"identities":identities}
    # Plain values for human documents; the index keeps its historical form.
    plain=[{"code":row[spec["key"]].value,"id":identities[row[spec["key"]].value],
            **{k:row[k].value for k in ("scheme","status","title") if isinstance(row.get(k),Literal)}}
           for row in rows]
    sections={}
    profile=load(r)
    for v in config["views"]:
        name=v["name"]
        require(name not in sections,"duplicate publication view")
        sections[name]=preview(r,selected_view(profile,v),v["parameters"])
    capture_status={}
    for key,name in config.get("captures",{}).items():
        capture=previous_index[key]
        id=UUID(capture["identity"])
        rendered=r.material(UUID(capture["rendered"])).text
        r.material(UUID(capture["sources"]))
        def one(predicate):
            values=r.values(id,predicate)
            require(len(values)==1,"ambiguous capture descriptor")
            return next(iter(values)).value
        generation=int(one(GENERATION));refs=json.loads(one(SELECTION))
        current=sections[name]
        index[key]=capture
        capture_status[key]={"inspected_generation":generation,
            "matches_current_selection":refs==[e["reference"] for e in current["entries"]],
            "matches_current_text":rendered==current["text"],
            "matches_current_profile":one(DIGEST)==descriptor["profile"],
            "matches_current_view":one(VIEW)==current["view"] and json.loads(one(PARAMETERS))==current["parameters"]}
    index["capture_status"]=capture_status
    text="# Project context\n\nGeneration "+str(descriptor["generation"])+". Derived views, not an independent authority. Historical captures are listed separately in index.json.\n\n"+"\n".join(v["text"] for v in sections.values())
    docs={}
    if "documents" in config:
        docs=render_documents(r,descriptor,plain,config["documents"])
        index["documents"]={k:sha256(v.encode("utf-8")).hexdigest() for k,v in docs.items()}
    return index,text,docs


def open_base(path,db):
    desc=read(path/"base.json")
    index=read(path/"index.json")
    require(index["base"]==desc,"base index descriptor differs")
    restore(db,desc,(path/"base.nq").read_bytes(),trusted_sha256=desc["sha256"])
    return desc,index


def inspect_baseline(path,config,dependency_ids=()):
    """Verify the exact baseline and read requested commit membership in that replica."""
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"db"
        desc,index=open_base(path,db)
        with Store(db) as store,store.read() as r:
            committed_checks(r)
            derived,text,docs=projections(r,desc,config,index)
            for k in ("base","entries","identities"):
                require(derived[k]==index[k],"baseline index differs: "+k)
            # Earlier bootstrap projections predate the reusable format.
            if "capture_status" in index:
                require(derived==index,"derived index differs")
                require(text==(path/"CONTEXT.md").read_text(encoding="utf-8"),"derived context differs")
            for name,expected in docs.items():
                require((path/name).is_file(),"derived document missing: "+name)
                require((path/name).read_text(encoding="utf-8")==expected,"derived document differs: "+name)
            require(snapshot(r)==(desc,(path/"base.nq").read_bytes()),"baseline roundtrip differs")
            committed={id for id in dependency_ids if r.find_commit(UUID(id)) is not None}
        return desc,committed


def verify_baseline(path,config):
    return inspect_baseline(path,config)[0]


class CandidateChecksFailed(Conflict):
    """Preserve failed native check findings for advisory diagnostics."""
    def __init__(self,reviewed):
        super().__init__("native candidate has failed checks")
        self.findings={"base":reviewed["base"],"candidate_profile":reviewed["candidate_profile"],
                       "checks":[c for c in reviewed["checks"] if not c["satisfied"]]}


def generate(base,config,contribution,out,review_file=None):
    """Generate a candidate publication of one contribution file.

    review_file, when given and present, must equal the fresh native review.
    """
    c=read(contribution)
    id=str(UUID(c["id"]))
    require(id==c["id"],"noncanonical contribution id")
    out.mkdir(parents=True,exist_ok=False)
    dest=out/"baseline";dest.mkdir()
    archive=out/"contributions"/id;archive.mkdir(parents=True)
    with TemporaryDirectory() as tmp:
        path=Path(tmp);db=path/"db"
        desc,index=open_base(base,db)
        # Historically anchored additive v1 amendments have a bounded reconciliation
        # path in native review; ordinary v1 actions and migrations stay exact-base.
        if c.get("format")!=3 and not (c.get("format")==1 and c.get("profile") is not None):
            require(c["base"]==desc,"contribution is not based on the current baseline")
        with Store(db) as store:
            with store.read() as r:
                committed_checks(r)
                original,_,_=projections(r,desc,config,index)
                require(original["identities"]==index["identities"],"base identities differ")
            reviewed=review(store,c)
            if review_file is not None and review_file.exists():
                require(read(review_file)==reviewed,"supplied review differs")
            if not reviewed["eligible"]:raise CandidateChecksFailed(reviewed)
            with store.read() as r:
                require(snapshot(r)==(desc,(base/"base.nq").read_bytes()),"review changed baseline")
            receipt=apply(store,c,reviewed)
            with store.read() as r:
                committed_checks(r)
                new,data=snapshot(r)
                require(new["generation"]==desc["generation"]+1 and new["head"]==id,"wrong successor")
                next_index,context,docs=projections(r,new,config,index)
        (dest/"base.nq").write_bytes(data)
        write(dest/"base.json",new);write(dest/"index.json",next_index)
        (dest/"CONTEXT.md").write_text(context,encoding="utf-8")
        for name,text in docs.items():(dest/name).write_text(text,encoding="utf-8")
        # Preserve the exact submitted draft. Review and receipt use our
        # stable JSON serialization; review equality is semantic.
        (archive/"contribution.json").write_bytes(contribution.read_bytes())
        write(archive/"review.json",reviewed)
        write(archive/"receipt.json",{"base":desc,"result":new,"native_receipt":receipt})
        # verify_baseline restores a separate replica, checks the exact
        # descriptor/bytes and validates committed checks and projections.
        # A second restore of the same freshly written bytes adds no witness.
        require(verify_baseline(dest,config)==new,"successor descriptor differs")
    return new


def report(baseline,config,head,ids):
    """Status of submissions a PR does not touch. Informational, never fatal.

    Under exact-base review, integrating one contribution makes every other
    open submission stale; that must not turn the authoritative branch red.
    """
    with TemporaryDirectory() as tmp:
        for id in ids:
            try:
                generate(baseline,config,head/SUBMITTED/(id+".json"),Path(tmp)/id)
                print("SUBMISSION_ELIGIBLE "+id,flush=True)
            except (Conflict,ValueError) as e:
                print("SUBMISSION_NOT_READY "+id+": "+str(e),flush=True)


def print_chunks(out):
    for p,data in sorted(files(out).items()):
        text=data.decode("utf-8")
        for i in range(0,len(text),2400):
            print("PUBLICATION_NEXT_CHUNK "+json.dumps({"path":p,"offset":i,"text":text[i:i+2400]},ensure_ascii=True),flush=True)


def projected_files(baseline,config,previous_index):
    """Every baseline file derivable from an exact native snapshot and config."""
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"db"
        desc,_=open_base(baseline,db)
        with Store(db) as store,store.read() as r:
            committed_checks(r)
            index,context,docs=projections(r,desc,config,previous_index)
        out=Path(tmp)/"out"
        write(out/"index.json",index)
        (out/"CONTEXT.md").write_text(context,encoding="utf-8")
        for name,text in docs.items():(out/name).write_text(text,encoding="utf-8")
        result=files(out)
    for name in ("base.nq","base.json"):result[name]=(baseline/name).read_bytes()
    return result


def mirrors(config):
    """{repository path: baseline document} for configured document mirrors."""
    return {d["mirror"]:d["path"] for d in config.get("documents",[]) if "mirror" in d}


def verify_mirrors(record,config):
    """Each mirror, relative to the record's parent, equals its baseline document."""
    for mirror,name in sorted(mirrors(config).items()):
        path=record.parent/mirror
        require(path.is_file(),"document mirror missing: "+mirror)
        require(path.read_bytes()==(record/"baseline"/name).read_bytes(),
                "document mirror differs: "+mirror+" (run scripts/refresh_projections.py)")


def refresh_projections(base,head,config,*,extra,changes):
    """Regenerated derived files over an unchanged native snapshot.

    Projection code or configuration may change outside a native transition;
    the head baseline must then equal, byte for byte, what the head
    configuration derives from the unchanged snapshot and the base index.
    """
    require(not extra and not changes.touched and not changes.withdrawn,
            "projection refresh cannot carry native archives or submissions")
    expected=projected_files(base/"baseline",config,read(base/"baseline/index.json"))
    actual=files(head/"baseline")
    for name in sorted(expected.keys()|actual.keys()):
        if name.endswith(".md") and name!="CONTEXT.md":
            require(name in actual,"derived document missing: "+name)
            require(actual[name]==expected.get(name),"derived document differs: "+name)
        require(actual.get(name)==expected.get(name),"derived projection differs: "+name)
    verify_baseline(head/"baseline",config)
    print("PROJECTION_REFRESH_VERIFIED "+json.dumps(read(head/"baseline/base.json"),sort_keys=True),flush=True)


def validate_pr(base,head,out,*,base_sha=None,review_unchanged=False):
    """Base and head directories must come from actual Git trees."""
    config=read(head/"publication.json")
    # The head baseline itself is verified by the path below; its mirrors must copy it.
    verify_mirrors(head,config)
    old=files(base/"baseline");new=files(head/"baseline")
    old_archive=files(base/"contributions");new_archive=files(head/"contributions")
    require(all(new_archive.get(k)==v for k,v in old_archive.items()),"existing receipt archive changed")
    extra=set(new_archive)-set(old_archive)
    require(bool(old),"bootstrap uses the separate original verification path")
    # The authoritative base is verified under its own configuration.
    base_config=read(base/"publication.json") if (base/"publication.json").exists() else config
    verify_baseline(base/"baseline",base_config)
    config_changed=base_config!=config
    base_subs=submissions.load(base);head_subs=submissions.load(head)
    changes=submissions.compare(base_subs,head_subs)
    submissions.validate_dependencies(head_subs)
    for id in changes.withdrawn:print("SUBMISSION_WITHDRAWN "+id,flush=True)
    if old!=new and all(old.get(k)==new.get(k) for k in ("base.nq","base.json")):
        refresh_projections(base,head,config,extra=extra,changes=changes)
        return
    if old==new:
        require(not extra,"archive cannot advance without baseline")
        if config_changed:
            # A configuration edit must leave verifiable projections; one
            # that changes derived output regenerates them (projection refresh).
            verify_baseline(head/"baseline",config)
        if changes.touched and (base/"publication.json").exists():
            require((base/"publication.json").read_bytes()==(head/"publication.json").read_bytes(),"separate publication config edits")
        # For a newly authored composition with a single terminal intent
        # covering every added member, materialize the declared closure once.
        # This is the PR's actual unit of work, not a speculative inbox batch.
        # Keep the old individual review behavior for unrelated work, edits to
        # existing submissions, or blocked external dependencies.
        if len(changes.added)>1 and not changes.changed and not changes.withdrawn:
            added={id:head_subs[id] for id in changes.added}
            parents={dep for raw in added.values()
                     for dep in json.loads(raw).get("depends_on",[]) if dep in added}
            terminals=set(added)-parents
            if len(terminals)==1:
                terminal=next(iter(terminals))
                order=submissions.dependency_order(added,terminal)
                if set(order)==set(added):
                    from direct_publication import prepare
                    with TemporaryDirectory() as tmp:
                        candidate=Path(tmp)/"candidate"
                        try:
                            result=prepare(base,[head/SUBMITTED/(id+".json") for id in order],candidate)
                        except Blocked:
                            # Keep blocked drafts reviewable; don't emit an
                            # apparently publishable prefix of this composition.
                            pass
                        else:
                            dest=out/terminal
                            shutil.copytree(candidate/"baseline",dest/"baseline")
                            for id in order:
                                shutil.copytree(candidate/"contributions"/id,dest/"contributions"/id)
                            print("SUBMISSION_DEPENDENCY_CHAIN_OK "+terminal+" "+json.dumps({"order":order,"result":result},sort_keys=True),flush=True)
                            if review_unchanged:
                                report(base/"baseline",config,head,changes.unchanged)
                            print_chunks(out)
                            return
        # Other added or changed submissions retain individual review.
        for id in changes.touched:
            try:
                result=generate(base/"baseline",config,head/SUBMITTED/(id+".json"),out/id)
            except Blocked as e:
                c=read(head/SUBMITTED/(id+".json"))
                if c.get("format")!=3 and not (c.get("format")==1 and "depends_on" in c):raise
                # Submission is not publication. A present dependency chain
                # must also be reviewed together, without publishing a prefix.
                # Truly external missing dependencies can remain blocked.
                order=submissions.dependency_order(head_subs,id)
                if len(order)>1:
                    with TemporaryDirectory() as tmp:
                        baseline=base/"baseline"
                        try:
                            for member in order:
                                dest=Path(tmp)/member
                                result=generate(baseline,config,head/SUBMITTED/(member+".json"),dest)
                                baseline=dest/"baseline"
                        except Blocked as blocked:
                            print("SUBMISSION_BLOCKED "+id+": "+str(blocked),flush=True)
                        else:
                            print("SUBMISSION_DEPENDENCY_CHAIN_OK "+id+" "+json.dumps({"order":order,"result":result},sort_keys=True),flush=True)
                else:
                    print("SUBMISSION_BLOCKED "+id+": "+str(e),flush=True)
                continue
            print("PUBLICATION_CANDIDATE_OK "+id+" "+json.dumps(result,sort_keys=True),flush=True)
        if review_unchanged:
            report(base/"baseline",config,head,changes.unchanged)
        if changes.touched:print_chunks(out)
        else:print("BASELINE_UNCHANGED",flush=True)
        return
    require((base/"publication.json").exists() and (base/"publication.json").read_bytes()==(head/"publication.json").read_bytes(),"publication config changed with integration")
    ids={p.split("/")[0] for p in extra}
    if extra and not any(p.endswith("/authorization.json") for p in extra):
        from direct_publication import replay_direct
        replay_direct(base,head,out,config=config,extra=extra,changes=changes,
                      base_subs=base_subs,new_archive=new_archive)
        if review_unchanged:
            report(head/"baseline",config,head,changes.unchanged)
        return
    if len(ids)>1:
        from batch_publication import replay_batch
        replay_batch(base,head,out,base_sha=base_sha,config=config,extra=extra,
                     changes=changes,base_subs=base_subs,new_archive=new_archive)
        if review_unchanged:
            report(head/"baseline",config,head,changes.unchanged)
        return
    require(len(ids)==1,"exactly one new contribution receipt required")
    id=ids.pop()
    require(id==str(UUID(id)),"new archive must be contribution UUID")
    require(extra=={id+"/"+name for name in ("contribution.json","review.json","receipt.json","authorization.json")},"incomplete or extra archive files")
    submissions.check_integration(id,changes,base_subs,new_archive[id+"/contribution.json"])
    require(id in base_subs,"integration requires submission on authoritative base")
    archived=head/"contributions"/id
    auth=read(archived/"authorization.json")
    require(auth.get("format")==1,"a batch authorization cannot publish a single member")
    authorized=verify_authorization(auth,(archived/"contribution.json").read_bytes(),read(archived/"review.json"))
    if base_sha is not None:require(authorized["git_head"]==base_sha,"authorization Git head differs from actual target; request fresh review")
    result=generate(base/"baseline",config,archived/"contribution.json",out,review_file=archived/"review.json")
    (out/"contributions"/id/"authorization.json").write_bytes((archived/"authorization.json").read_bytes())
    require(files(out/"baseline")==new,"candidate snapshot or projections differ from replay")
    require(files(out/"contributions")=={k:new_archive[k] for k in extra},"candidate receipt differs from replay")
    print("PUBLICATION_REPLAY_VERIFIED "+json.dumps(result,sort_keys=True),flush=True)
    if review_unchanged:
        report(head/"baseline",config,head,changes.unchanged)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--record",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--target-branch",default="main")
    p.add_argument("--base-sha",required=True,help="actual target Git commit")
    p.add_argument("--review-unchanged",action="store_true",help="Opt in to expensive advisory review of untouched submissions")
    a=p.parse_args()
    require(a.target_branch=="main" or files(a.base)==files(a.record),"record changes must target authoritative main")
    validate_pr(a.base.resolve(),a.record.resolve(),a.output.resolve(),base_sha=a.base_sha,review_unchanged=a.review_unchanged)

if __name__=="__main__":main()
