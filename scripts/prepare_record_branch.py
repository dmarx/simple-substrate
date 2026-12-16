"""Read-only, explicitly ordered branch preparation; no PR or inbox sweep."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from direct_publication import canonical, prepare
from publish_record import files, print_chunks, read, require, write

def prepare_branch(record,drafts,out,*,base_sha,author_sha):
    for sha in (base_sha,author_sha):
        require(re.fullmatch(r"[0-9a-f]{40}",sha) is not None,"exact Git SHA required")
    require(not out.exists(),"output already exists")
    require(drafts.is_dir() and not drafts.is_symlink(),"draft directory required")
    order_path=drafts/"order.json"
    require(order_path.is_file() and not order_path.is_symlink(),"draft order required")
    order=read(order_path)
    require(isinstance(order,list) and bool(order) and all(isinstance(id,str) for id in order),
            "order must be a nonempty UUID list")
    order=[canonical(id) for id in order]
    require(len(order)==len(set(order)),"duplicate member in order")
    require(all(p.is_file() and not p.is_symlink() and
                (p.name=="order.json" or p.name in {id+".json" for id in order})
                for p in drafts.iterdir()),"unexpected draft path")
    sources=[]
    for id in order:
        source=drafts/(id+".json")
        if not source.exists():source=record/"submitted"/(id+".json")
        require(source.is_file() and not source.is_symlink(),"missing selected intent: "+id)
        require(read(source)["id"]==id,"draft id differs from order")
        sources.append(source)
    before=files(record)
    with TemporaryDirectory() as tmp:
        candidate=Path(tmp)/"record"
        result=prepare(record,sources,candidate)
        after=files(candidate)
        require(files(record)==before,"preparation changed source record")
        changed={path:data for path,data in after.items() if before.get(path)!=data}
        removed=sorted(set(before)-set(after))
        # Emit only the exact changed paths, not a copy of the legacy inbox.
        require(all(p.startswith(("baseline/","contributions/")) for p in changed),
                "unexpected changed record path")
        require(all(p in {"submitted/"+id+".json" for id in order} for p in removed),
                "unexpected removed record path")
        manifest={"format":1,"git_base":base_sha,"git_author":author_sha,
                  "native_base":read(record/"baseline/base.json"),"result":result,
                  "order":order,"files":{p:sha256(data).hexdigest() for p,data in sorted(changed.items())},
                  "removed":removed}
        out.mkdir(parents=True)
        for path,data in changed.items():
            dest=out/"project-record"/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        write(out/"manifest.json",manifest)
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record",type=Path,required=True)
    p.add_argument("--drafts",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--base-sha",required=True)
    p.add_argument("--author-sha",required=True)
    a=p.parse_args()
    manifest=prepare_branch(a.record,a.drafts,a.output,base_sha=a.base_sha,author_sha=a.author_sha)
    print("DIRECT_BRANCH_PREPARED "+json.dumps(manifest,sort_keys=True),flush=True)
    print_chunks(a.output)

if __name__=="__main__":main()
