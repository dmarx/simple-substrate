"""Direct native publication: explicit intent order, no authoritative inbox prerequisite.

The only new archive shape is the three native artifacts already produced by
generate(). No fabricated authorization or new native protocol. The accepted
Git target, not an author's candidate directory, is the replay starting point.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0,str(Path(__file__).resolve().parent))
from publish_record import files, generate, read, require, validate_pr
import submissions

NAMES=("contribution.json","review.json","receipt.json")


def canonical(id):
    require(id==str(UUID(id)),"noncanonical direct contribution id")
    return id


def replay_direct(base,head,out,*,config,extra,changes,base_subs,new_archive):
    ids={canonical(p.split("/")[0]) for p in extra}
    require(bool(ids) and extra=={id+"/"+name for id in ids for name in NAMES},
            "incomplete or extra direct archive files")
    require(not changes.touched,"direct integration cannot also add or change submissions")
    require(set(changes.withdrawn)==ids.intersection(base_subs),
            "direct integration must remove exactly its integrated submissions")
    require(all(base_subs[id]==new_archive[id+"/contribution.json"]
                for id in ids.intersection(base_subs)),
            "direct archive differs from submitted bytes")
    # Derive the chain from exact recorded predecessor descriptors. Reject
    # forks, gaps and surplus members; never choose a speculative ordering.
    def key(desc):
        return json.dumps(desc,sort_keys=True,separators=(",",":"))
    by_base={}
    for id in ids:
        arc=head/"contributions"/id
        require(read(arc/"contribution.json")["id"]==id,"direct archive identity differs")
        receipt=read(arc/"receipt.json")
        k=key(receipt["base"])
        require(k not in by_base,"forked direct receipt chain")
        by_base[k]=id
    out.mkdir(parents=True,exist_ok=False)
    order=[]
    with TemporaryDirectory() as tmp:
        baseline=base/"baseline"
        for n in range(len(ids)):
            id=by_base.pop(key(read(baseline/"base.json")),None)
            require(id is not None,"discontinuous direct receipt chain")
            arc=head/"contributions"/id
            dest=Path(tmp)/str(n)
            result=generate(baseline,config,arc/"contribution.json",dest,
                            review_file=arc/"review.json")
            replayed=dest/"contributions"/id
            require(files(replayed)==files(arc),"direct receipt differs from replay")
            shutil.copytree(replayed,out/"contributions"/id)
            baseline=dest/"baseline"
            order.append(id)
        require(not by_base,"surplus direct receipt members")
        require(files(baseline)==files(head/"baseline"),"direct final snapshot or projections differ")
        shutil.copytree(baseline,out/"baseline")
    print("PUBLICATION_DIRECT_REPLAY_VERIFIED "+json.dumps({"order":order,"result":result},sort_keys=True),flush=True)
    return result


def prepare(record,sources,out,*,replay=False):
    """Generate a checked candidate once; optional diagnostic full replay.

    Each generate() still checks native effects and restores its written
    successor. Final publication verification must replay against actual main.
    """
    require(bool(sources),"at least one contribution required")
    require(not out.exists(),"output already exists")
    config=read(record/"publication.json")
    base_subs=submissions.load(record)
    submissions.validate_dependencies(base_subs)
    seen=set()
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        head=root/"head";shutil.copytree(record,head)
        baseline=record/"baseline"
        for n,source in enumerate(sources):
            id=canonical(read(source)["id"])
            require(id not in seen,"duplicate direct contribution")
            require(not (head/"contributions"/id).exists(),"contribution already archived")
            seen.add(id)
            if id in base_subs:
                require(source.read_bytes()==base_subs[id],"direct archive differs from submitted bytes")
                (head/"submitted"/(id+".json")).unlink()
            dest=root/("step-"+str(n))
            generate(baseline,config,source,dest)
            shutil.copytree(dest/"contributions",head/"contributions",dirs_exist_ok=True)
            baseline=dest/"baseline"
        shutil.copytree(baseline,head/"baseline",dirs_exist_ok=True)
        if replay:
            validate_pr(record,head,root/"replay")
        shutil.copytree(head,out)
    return read(out/"baseline/base.json")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,required=True)
    p.add_argument("--contribution",type=Path,action="append",required=True,
                   help="Explicit ordered intent file; repeat for dependent filings")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--replay",action="store_true",help="Diagnostic: independently replay the prepared chain before returning it")
    a=p.parse_args()
    prepare(a.record.resolve(),[p.resolve() for p in a.contribution],a.output.resolve(),replay=a.replay)


if __name__=="__main__":main()
