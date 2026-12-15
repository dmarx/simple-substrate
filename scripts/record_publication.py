# scripts/record_publication.py
"""Verify a published project record and prepare its next publication.

Run with the installed SDK and a binding that has checked_update:

    python -I scripts/record_publication.py --record project-record \
        [--target review-base/project-record] [--output candidate/]

1. Replays every archived contribution in chain order from the genesis
   snapshot: fresh review must equal the archived review, apply must give
   the archived receipt, export must give the next chain state.
2. The final state must reproduce the committed baseline byte-for-byte,
   and its derived files (base.json, index.json, CONTEXT.md) must equal
   what the record regenerates.
3. With --target (the record on the branch a PR targets), that target's
   baseline must be a state of this chain.
4. A pending contribution is reviewed against the head; with --output the
   candidate next publication is written there for an owner to commit.

The record files alone decide the result; branch layout and merge order
do not. Trust is the reviewed tree, not a signature.
"""
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# -I does not add this script directory to sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_publication import cli
from record_chain import (ChainError, INDEX_QUERY, CONTEXT_VIEWS, ARCHIVE_FILES, read, dumps,
                          order_chain, check_archive, target_on_chain, index_document,
                          context_document, archive_name)


def describe(nq:Path)->dict:
    """Descriptor of a snapshot file, computed from its bytes alone."""
    from pyoxigraph import Store as Native, RdfFormat
    from simple_substrate import Store
    from luria_sdk.transport import snapshot
    data=nq.read_bytes()
    with TemporaryDirectory() as tmp:
        native=Native(tmp+"/db");native.load(input=data,format=RdfFormat.N_QUADS);native.flush();del native
        with Store(Path(tmp)/"db") as db,db.read() as r:descriptor,roundtrip=snapshot(r)
    if roundtrip!=data:raise ChainError(f"{nq}: not a canonical snapshot")
    return descriptor


def load_archives(record:Path)->dict[str,dict[str,dict]]:
    archives={}
    root=record/"contributions"
    for d in sorted(root.iterdir()) if root.exists() else []:
        if not d.is_dir():continue
        missing=[f for f in ARCHIVE_FILES if not (d/f).exists()]
        if missing:raise ChainError(f"{d.name}: missing {', '.join(missing)}")
        files={f.removesuffix(".json"):read(d/f) for f in ARCHIVE_FILES}
        check_archive(d.name,files["contribution"],files["review"],files["receipt"])
        archives[d.name]=files
    return archives


def restore(root:Path,db:Path,nq:Path,descriptor:dict)->None:
    desc=root/(db.name+".json");desc.write_text(dumps(descriptor),encoding="utf-8")
    cli(root,"restore","--db",db,"--snapshot",nq,"--descriptor",desc,"--trusted-sha256",descriptor["sha256"])


def integrate(root:Path,db:Path,name:str,contribution:Path,review:dict)->dict:
    """Fresh review must equal the given review; then apply it."""
    fresh=cli(root,"review","--db",db,"--contribution",contribution)
    if fresh!=review:raise ChainError(f"{name}: fresh review differs from the archived review")
    if not fresh["eligible"]:raise ChainError(f"{name}: review is not eligible")
    reviewed=root/"review.json";reviewed.write_text(dumps(review),encoding="utf-8")
    return cli(root,"apply","--db",db,"--contribution",contribution,"--review",reviewed)


def derived(root:Path,db:Path,descriptor:dict,capture:dict)->dict[str,str]:
    """The files a publication derives from its record."""
    if cli(root,"inspect","--db",db,capture["rendered"]).get("text") is None:
        raise ChainError("governing capture does not resolve in the record")
    query=root/"index.rq";query.write_text(INDEX_QUERY,encoding="utf-8")
    rows=cli(root,"query","--db",db,"--sparql",query)
    params=root/"params.json";params.write_text(json.dumps({"role":"contributor"}),encoding="utf-8")
    sections=[cli(root,"preview","--db",db,v,"--inputs",params)["text"] for v in CONTEXT_VIEWS]
    return {"base.json":dumps(descriptor),
            "index.json":dumps(index_document(descriptor,rows,capture)),
            "CONTEXT.md":context_document(descriptor["generation"],sections)}


def export(root:Path,db:Path,out:Path)->dict:
    return cli(root,"export","--db",db,"--snapshot",out)


def verify(record:Path,target:Path|None,output:Path|None)->dict:
    baseline=record/"baseline"
    genesis=describe(record/"genesis"/"base.nq")
    archives=load_archives(record)
    names,states=order_chain(genesis,{n:a["receipt"] for n,a in archives.items()})
    head=states[-1]
    if describe(baseline/"base.nq")!=head:
        raise ChainError(f"committed baseline is not the chain head (generation {head['generation']})")
    target_head=None
    if target is not None and (target/"baseline"/"base.nq").exists():
        target_head=describe(target/"baseline"/"base.nq")
    target_on_chain(states,target_head)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);db=root/"replica"
        if not cli(root,"capabilities")["checked_update"]:
            raise ChainError("installed binding lacks checked_update; replay cannot run")
        restore(root,db,record/"genesis"/"base.nq",genesis)
        for step,(name,state) in enumerate(zip(names,states[1:]),1):
            a=archives[name]
            native=integrate(root,db,name,record/"contributions"/name/"contribution.json",a["review"])
            if native!=a["receipt"]["native_receipt"]:raise ChainError(f"{name}: apply gives a different receipt")
            if export(root,db,root/f"step-{step}.nq")!=state:raise ChainError(f"{name}: replay gives a different result")
        export(root,db,root/"head.nq")
        if (root/"head.nq").read_bytes()!=(baseline/"base.nq").read_bytes():
            raise ChainError("replayed head differs from committed base.nq")
        capture=read(baseline/"index.json")["governing_capture"]
        for file,text in derived(root,db,head,capture).items():
            if (baseline/file).read_text(encoding="utf-8")!=text:
                raise ChainError(f"baseline/{file} differs from what the record derives")
        report={"generation":head["generation"],"replayed":names,"sha256":head["sha256"]}
        pending=record/"pending"
        if pending.exists():
            report["pending"]=prepare_next(root,db,pending,head,target_head,capture,output)
    return report


def prepare_next(root:Path,db:Path,pending:Path,head:dict,target_head:dict|None,
                 capture:dict,output:Path|None)->dict:
    c=read(pending/"contribution.json");review=read(pending/"review.json")
    if c["base"]!=head:raise ChainError("pending contribution is not based on the committed baseline")
    if target_head is not None and target_head!=head:
        raise ChainError("a PR with a pending contribution must not change the baseline")
    name=archive_name(c)
    native=integrate(root,db,"pending",pending/"contribution.json",review)
    new=export(root,db,root/"next.nq")
    if output is not None:
        out_base=output/"baseline";archive=output/"contributions"/name
        out_base.mkdir(parents=True);archive.mkdir(parents=True)
        (out_base/"base.nq").write_bytes((root/"next.nq").read_bytes())
        for file,text in derived(root,db,new,capture).items():(out_base/file).write_text(text,encoding="utf-8")
        for f in ("contribution.json","review.json"):(archive/f).write_bytes((pending/f).read_bytes())
        (archive/"receipt.json").write_text(dumps({"base":head,"result":new,"native_receipt":native}),encoding="utf-8")
    return {"archive":name,"generation":new["generation"],"sha256":new["sha256"]}


def print_chunks(output:Path)->None:
    """Bounded log transport for collaborators who can read CI logs only."""
    for path in sorted(output.rglob("*")):
        if path.is_file():
            data=path.read_text(encoding="utf-8")
            for i in range(0,len(data),2400):
                print("INTEGRATION_CHUNK "+json.dumps({"path":path.relative_to(output).as_posix(),"offset":i,
                                                       "text":data[i:i+2400]},ensure_ascii=True),flush=True)


def main()->None:
    p=argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--record",type=Path,required=True)
    p.add_argument("--target",type=Path,help="record on the branch a PR targets")
    p.add_argument("--output",type=Path,help="write the candidate next publication here")
    a=p.parse_args()
    output=a.output.resolve() if a.output else None
    if output is not None:output.mkdir(parents=True,exist_ok=False)
    try:
        report=verify(a.record.resolve(),a.target.resolve() if a.target else None,output)
    except ChainError as e:
        print("RECORD_INVALID "+str(e),file=sys.stderr);sys.exit(1)
    print("RECORD_VERIFIED "+json.dumps(report,sort_keys=True),flush=True)
    if output is not None and "pending" in report:print_chunks(output)


if __name__=="__main__":main()
