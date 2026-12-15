"""Verify lossless offline native rebuild and measure periodic flush.

Trusted closed replicas only. Never replace source or authoritative head.
Ordinary revision arms use identical native transactions and UUIDs.
"""
import argparse
import gc
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import UUID,uuid5,NAMESPACE_URL

from pyoxigraph import Store as RDFStore
from simple_substrate import Store,NS
from luria_sdk.runtime import PREFIX,uid,BODY
from footprint import disk,check

def descriptor(raw):
    rows=list(raw.query(PREFIX+"SELECT ?n ?id WHERE { <"+NS+"store> ss:generation ?n . GRAPH <"+NS+"history> { ?c ss:generation ?n ; ss:id ?id } }"))
    if len(rows)!=1:raise ValueError("expected one nonempty native head")
    return {"generation":int(rows[0]["n"].value),"head":str(UUID(rows[0]["id"].value))}

def verify_native(path,expected):
    with Store(path) as db,db.read() as r:
        if r.generation!=expected["generation"] or str(r.commit(r.generation).id)!=expected["head"]:
            raise ValueError("rebuilt native head differs")
        additions=removals=0
        for n in range(1,r.generation+1):
            c=r.commit(n);d=r.changes(n)
            assert r.find_commit(c.id)==c
            additions+=len(d.added);removals+=len(d.removed)
        refs=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference } ORDER BY ?ref LIMIT 20")
        material=[{"id":str(uid(x["ref"])),"length":len(r.material(uid(x["ref"])).text)} for x in refs]
        return {"generation":r.generation,"head":expected["head"],"additions":additions,"removals":removals,"sample_material":material}

def rebuild(source,target,expected):
    if source.resolve()==target.resolve() or target.exists():raise ValueError("new output path required")
    raw=RDFStore.read_only(str(source))
    if descriptor(raw)!=expected:raise ValueError("source head differs")
    # Own a newly created directory. No rename or replacement of existing data.
    target.mkdir()
    try:
        tick=perf_counter()
        db=RDFStore(str(target));db.bulk_extend(iter(raw));db.flush();db.optimize();db.flush()
        del db;gc.collect()
        load_s=perf_counter()-tick
        tick=perf_counter()
        dst=RDFStore.read_only(str(target))
        n=check(raw,dst,lambda q:True)
        if descriptor(dst)!=expected:raise ValueError("rebuilt raw head differs")
        del dst;gc.collect()
        native=verify_native(target,expected)
        dst=RDFStore.read_only(str(target));check(raw,dst,lambda q:True);del dst;gc.collect()
        return {"head":expected,"quads":n,"disk":disk(target),"native_readback":native,
                "seconds":{"bulk_and_optimize":load_s,"verify":perf_counter()-tick}}
    except BaseException:
        shutil.rmtree(target)
        raise

def revision_plan(db,count):
    with db.read() as r:
        rows=r.query(PREFIX+"SELECT ?ref ?owner WHERE { ?ref a ss:MaterialReference ; ss:owner ?owner ; ss:role sf:body } ORDER BY ?ref LIMIT "+str(count))
        return [(uid(x["owner"]),uid(x["ref"]),r.material(uid(x["ref"])).text) for x in rows]

def revision_arm(path,plan,every,base):
    # Every arm starts from the same exact bulk-rebuilt native snapshot.
    tick=perf_counter();peak=disk(path)["apparent_bytes"];flush_s=0;flushes=0
    with Store(path) as db:
        for i,(owner,ref,text) in enumerate(plan,1):
            u=lambda label:uuid5(NAMESPACE_URL,"nucleation-storage-revision/"+str(ref)+"/"+label)
            with db.transaction(actor="Diagnostic only",message="Material revision fixture",id=u("commit"),expected_generation=base["generation"]+i-1) as tx:
                tx.retire(ref)
                frag=tx.introduce(text+"\n\nStorage diagnostic revision.\n","Diagnostic only",id=u("fragment"))
                tx.attach(owner,BODY,frag,id=u("reference"))
            peak=max(peak,disk(path)["apparent_bytes"])
            if every and i%every==0:
                t=perf_counter();db.flush();flush_s+=perf_counter()-t;flushes+=1
                peak=max(peak,disk(path)["apparent_bytes"])
        with db.read() as r:
            head={"generation":r.generation,"head":str(r.commit(r.generation).id)}
            for owner,ref,text in plan:
                assert r.entity(ref).retired
                assert r.material(ref).text==text
        elapsed=perf_counter()-tick
    before=disk(path)
    tick=perf_counter();native=verify_native(path,head);reopen_s=perf_counter()-tick
    return {"flush_every":every,"revisions":len(plan),"sampled_peak_apparent_bytes":peak,
            "after_close":before,"seconds":{"write_and_measure":elapsed,"flush":flush_s,"native_reopen":reopen_s},
            "flushes":flushes,"native_readback":native}

def experiment(source,out,count=200):
    if out.exists():raise ValueError("new report path required")
    raw=RDFStore.read_only(str(source));base=descriptor(raw);del raw;gc.collect()
    before=disk(source)
    with TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp);rebuilt=root/"rebuilt";r=rebuild(source,rebuilt,base)
        with Store(rebuilt) as db:plan=revision_plan(db,count)
        if len(plan)!=count:raise ValueError("insufficient material references")
        baseline=root/"no-flush";shutil.copytree(rebuilt,baseline)
        arms={"none":revision_arm(baseline,plan,0,base)}
        ref=RDFStore.read_only(str(baseline))
        for every in (10,50):
            path=root/("flush-"+str(every));shutil.copytree(rebuilt,path)
            result=revision_arm(path,plan,every,base)
            actual=RDFStore.read_only(str(path));result["exact_quads"]=check(ref,actual,lambda q:True)
            del actual;gc.collect();arms[str(every)]=result;shutil.rmtree(path)
        arms["none"]["exact_quads"]=len(ref);del ref;gc.collect()
    report={"format":1,"source":base,"scope":"trusted closed replica; diagnostic revisions never authoritative",
            "original":before,"full_rebuild":r,"revision_arms":arms,"source_after":disk(source)}
    assert report["original"]==report["source_after"]
    out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("STORAGE_MAINTENANCE_OK",json.dumps(report,sort_keys=True),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--replica",type=Path,required=True)
    sub=p.add_subparsers(dest="mode",required=True)
    q=sub.add_parser("experiment");q.add_argument("--output",type=Path,required=True);q.add_argument("--revisions",type=int,default=200)
    q=sub.add_parser("rebuild");q.add_argument("--output",type=Path,required=True);q.add_argument("--expected-generation",type=int,required=True);q.add_argument("--expected-head",type=UUID,required=True)
    a=p.parse_args()
    if a.mode=="experiment":
        if a.revisions<1:raise ValueError("positive revision count required")
        experiment(a.replica.resolve(),a.output.resolve(),a.revisions)
    else:print(json.dumps(rebuild(a.replica.resolve(),a.output.resolve(),{"generation":a.expected_generation,"head":str(a.expected_head)}),sort_keys=True))
