"""Replay exact native import commits, varying only explicit flush cadence.

Diagnostic on trusted, closed replicas. Same graph, commit UUIDs, batches
and native atomic SPARQL updates in every arm; no source writes. This
isolates storage writes from Python staging/extraction, not a complete
import throughput benchmark. Never publish these diagnostic copies.
"""
import argparse
import gc
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import shutil

from pyoxigraph import Store, NamedNode, Literal, DefaultGraph
from simple_substrate import NS
from footprint import disk, check
from maintenance import descriptor

META=NamedNode(NS+"store")
GEN=NamedNode(NS+"generation")
DEFAULT=DefaultGraph()
HISTORY=NamedNode(NS+"history")

def lines(quads):
    return sorted(f"{q.subject} {q.predicate} {q.object} ." for q in quads)

def graph(name,triples):
    return f"GRAPH {name} {{\n"+"\n".join(triples)+"\n}"

def generation(n):
    return f"{META} {GEN} {Literal(n)} ."

def prepare(source,root,head):
    # The substrate's reserved store metadata is not in domain deltas.
    initial=lines(q for q in source.quads_for_pattern(META,None,None,DEFAULT) if q.predicate!=GEN)
    (root/"0.rq").write_text("INSERT DATA {\n"+"\n".join(initial+[generation(0)])+"\n}",encoding="utf-8")
    for n in range(1,head["generation"]+1):
        add=NamedNode(NS+f"delta/{n}/add")
        remove=NamedNode(NS+f"delta/{n}/remove")
        commit=NamedNode(NS+f"commit/{n}")
        plus=lines(source.quads_for_pattern(None,None,None,add))
        minus=lines(source.quads_for_pattern(None,None,None,remove))
        meta=lines(source.quads_for_pattern(commit,None,None,HISTORY))
        if not meta:raise ValueError("missing commit metadata")
        inserts=plus+[generation(n),graph(HISTORY,meta)]
        if plus:inserts.append(graph(add,plus))
        if minus:inserts.append(graph(remove,minus))
        update="DELETE DATA {\n"+"\n".join(minus+[generation(n-1)])+"\n};\nINSERT DATA {\n"+"\n".join(inserts)+"\n}"
        (root/f"{n}.rq").write_text(update,encoding="utf-8")

def arm(source,path,updates,head,every):
    t=perf_counter();db=Store(str(path))
    write_s=flush_s=read_s=0.0;flushes=0;peak=0;samples=[]
    for n in range(head["generation"]+1):
        tick=perf_counter();update=(updates/f"{n}.rq").read_text(encoding="utf-8");read_s+=perf_counter()-tick
        tick=perf_counter();db.update(update);write_s+=perf_counter()-tick
        before=disk(path)
        peak=max(peak,before["apparent_bytes"])
        after=None
        if every and n and n%every==0:
            tick=perf_counter();db.flush();flush_s+=perf_counter()-tick;flushes+=1
            after=disk(path);peak=max(peak,after["apparent_bytes"])
        samples.append({"generation":n,"before_flush":before["apparent_bytes"],
                        "after_flush":None if after is None else after["apparent_bytes"],
                        "wal_before":before["classes"].get("wal",{}).get("apparent_bytes",0)})
    # Report before terminal maintenance, then measure that same flush in all arms.
    unflushed=disk(path);tick=perf_counter();db.flush();terminal_s=perf_counter()-tick
    del db;gc.collect();closed=disk(path)
    elapsed=perf_counter()-t
    tick=perf_counter();db=Store.read_only(str(path))
    if descriptor(db)!=head:raise ValueError("head differs")
    n=check(source,db,lambda q:True);del db;gc.collect()
    return {"flush_every_commits":every,"periodic_flushes":flushes,"exact_quads":n,
            "sampled_peak_apparent_bytes":peak,"before_terminal_flush":unflushed,"after_terminal_flush_and_close":closed,
            "seconds":{"native_updates":write_s,"periodic_flush":flush_s,"read_update_files":read_s,
                       "terminal_flush":terminal_s,"arm_elapsed":elapsed,"verify":perf_counter()-tick},
            "samples":samples}

def run(replica,out,cadences=(0,1,5,10)):
    if out.exists():raise ValueError("new report path required")
    if not cadences or len(set(cadences))!=len(cadences) or any(n<0 for n in cadences):raise ValueError("invalid flush cadences")
    before=disk(replica);source=Store.read_only(str(replica));head=descriptor(source)
    arms={}
    with TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp);updates=root/"updates";updates.mkdir()
        t=perf_counter();prepare(source,updates,head);prep_s=perf_counter()-t
        for every in cadences:
            path=root/f"arm-{every}";result=arm(source,path,updates,head,every)
            arms[str(every)]=result
            print("IMPORT_FLUSH_ARM",every,json.dumps({k:v for k,v in result.items() if k!="samples"},sort_keys=True),flush=True)
            shutil.rmtree(path)
    del source;gc.collect()
    report={"format":1,"head":head,"scope":"exact native atomic commit replay; no source writes; sampled disk peak, not continuous monitoring",
            "prepare_seconds":prep_s,"original":before,"source_after":disk(replica),"arms":arms}
    assert before==report["source_after"]
    out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("IMPORT_FLUSH_CADENCE_OK",json.dumps({"generation":head["generation"],"arms":{k:{"peak":v["sampled_peak_apparent_bytes"],"quads":v["exact_quads"],"seconds":v["seconds"]} for k,v in arms.items()}},sort_keys=True),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--replica",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();run(a.replica.resolve(),a.output.resolve())
