"""Offline storage accounting on a closed disposable migration replica.

No substrate writes or storage-format changes. Reduced datasets are
diagnostic controls, NOT usable records. Rebuilds use native bulk_extend
and verify exact quad membership; no canonical history is discarded.
"""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import gc
import json
from pathlib import Path
import shutil
import tempfile
from time import perf_counter

from pyoxigraph import Store, DefaultGraph, Literal
from simple_substrate import NS
from luria_sdk.runtime import EX

RAW=EX+"migration/rawFrontmatter"
TEXT=NS+"text"

def file_class(p):
    n=p.name
    if p.suffix==".sst":return "sst"
    if p.suffix==".blob":return "blob"
    if p.suffix==".log" and p.stem.isdigit():return "wal"
    if n=="LOG" or n.startswith("LOG.old"):return "diagnostic_log"
    if n.startswith(("MANIFEST-","OPTIONS-")) or n in ("CURRENT","LOCK","IDENTITY"):return "metadata"
    return "other"

def disk(path):
    classes=defaultdict(lambda:{"files":0,"apparent_bytes":0,"allocated_bytes":0})
    for p in path.rglob("*"):
        if not p.is_file():continue
        st=p.stat();d=classes[file_class(p)]
        d["files"]+=1;d["apparent_bytes"]+=st.st_size
        d["allocated_bytes"]+=st.st_blocks*512
    return {"apparent_bytes":sum(x["apparent_bytes"] for x in classes.values()),
            "allocated_bytes":sum(x["allocated_bytes"] for x in classes.values()),
            "classes":dict(classes)}

def close(store):
    # PyOxigraph owns the native handle; callers drop their final reference.
    store.flush()

def graph_kind(q):
    if isinstance(q.graph_name,DefaultGraph):return "current"
    g=q.graph_name.value
    if g==NS+"history":return "commit_metadata"
    if g.startswith(NS+"delta/"):return "delta_"+g.rsplit("/",1)[-1]
    return "other_named"

def logical(source):
    graphs=Counter();predicates=defaultdict(Counter);unique=defaultdict(set)
    for q in source:
        kind=graph_kind(q);graphs[kind]+=1
        p=q.predicate.value
        # Separate the large payloads from small repeated graph metadata.
        group="material_text" if p==TEXT else "raw_frontmatter_json" if p==RAW else "other"
        d=predicates[(kind,group)]
        d["quads"]+=1
        if isinstance(q.object,Literal):
            raw=q.object.value.encode("utf-8");d["literal_utf8_occurrence_bytes"]+=len(raw)
            key=sha256(raw).digest()
            if key not in unique[group]:
                unique[group].add(key)
                predicates[("all",group)]["distinct_literal_utf8_bytes"]+=len(raw)
                predicates[("all",group)]["distinct_literals"]+=1
    return {"graph_quads":dict(graphs),
            "index_key_estimate":3*graphs["current"]+6*(sum(graphs.values())-graphs["current"]),
            "payloads":{k:{g:dict(v) for (kind,g),v in predicates.items() if kind==k}
                        for k in sorted({k for k,_ in predicates})}}

def check(source,target,keep):
    n=0
    for q in source:
        if keep(q):
            if q not in target:raise AssertionError("missing quad in diagnostic rebuild")
            n+=1
    if len(target)!=n:raise AssertionError("extra quads in diagnostic rebuild")
    return n

def rebuild(source,path,keep):
    tick=perf_counter()
    db=Store(path);db.bulk_extend(q for q in source if keep(q));close(db)
    del db;gc.collect()
    loaded=disk(path);load_s=perf_counter()-tick
    tick=perf_counter();db=Store(path);db.optimize();close(db);del db;gc.collect()
    optimized=disk(path);opt_s=perf_counter()-tick
    tick=perf_counter();db=Store.read_only(str(path));n=check(source,db,keep);del db;gc.collect()
    return {"quads":n,"after_bulk_load":loaded,"after_optimize":optimized,
            "seconds":{"bulk_load":load_s,"optimize":opt_s,"verify":perf_counter()-tick}}

def run(replica,output):
    if not replica.is_dir() or output.exists():raise ValueError("expected closed replica and new report path")
    original=disk(replica)
    report={"format":1,"scope":"offline diagnostic controls, not usable native records",
            "original":original}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root=Path(tmp)
        # Copy, not a hardlink backup, so compaction and disk accounting are independent.
        target=root/"compacted";shutil.copytree(replica,target)
        tick=perf_counter();db=Store(target);db.optimize();close(db);del db;gc.collect()
        report["compacted_original"]={"disk":disk(target),"seconds":perf_counter()-tick}
        source=Store.read_only(str(replica));copy=Store.read_only(str(target))
        report["compacted_original"]["quads"]=check(source,copy,lambda q:True)
        del copy;gc.collect();shutil.rmtree(target)
        report["logical"]=logical(source)
        target=root/"flushed";shutil.copytree(replica,target)
        tick=perf_counter();db=Store(target);close(db);del db;gc.collect()
        report["flushed_original"]={"disk":disk(target),"seconds":perf_counter()-tick}
        copy=Store.read_only(str(target));report["flushed_original"]["quads"]=check(source,copy,lambda q:True)
        del copy;gc.collect();shutil.rmtree(target)
        arms={
            "full":lambda q:True,
            "current_only":lambda q:isinstance(q.graph_name,DefaultGraph),
            "current_without_raw_frontmatter":lambda q:isinstance(q.graph_name,DefaultGraph) and q.predicate.value!=RAW,
            "current_without_raw_frontmatter_or_text":lambda q:isinstance(q.graph_name,DefaultGraph) and q.predicate.value not in (RAW,TEXT),
        }
        for name,keep in arms.items():
            target=root/name
            report[name]=rebuild(source,target,keep)
            print("STORAGE_ARM",name,json.dumps({"quads":report[name]["quads"],"bytes":report[name]["after_optimize"]["apparent_bytes"],"seconds":report[name]["seconds"]}),flush=True)
            shutil.rmtree(target)
        del source;gc.collect()
    # The original was only opened read-only; no native mutation or optimization.
    report["source_after"]=disk(replica)
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("STORAGE_FOOTPRINT_OK",json.dumps(report,sort_keys=True),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replica",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();run(a.replica.resolve(),a.output.resolve())
