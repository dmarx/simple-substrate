"""Checkout-local discovery and invocation over project-authored profiles."""
import argparse
import json
from pathlib import Path
from simple_substrate import Store
from catalog import normalize
from runtime import install, discover, invoke, preview, capture, review_amendment, amend

def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))
def write(value):print(json.dumps(value,indent=2,ensure_ascii=False,default=str))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("assemble");q.add_argument("--root",type=Path,required=True);q.add_argument("--definitions",type=Path,required=True);q.add_argument("--project",required=True)
    for name in ("init","discover","invoke","preview","capture","review-amendment","amend"):
        q=sub.add_parser(name);q.add_argument("--db",type=Path,required=True)
        if name in ("init","review-amendment","amend"):q.add_argument("--profile",type=Path,required=True)
        if name in ("init","invoke","capture","amend"):q.add_argument("--actor",required=True)
        if name in ("invoke","amend"):q.add_argument("--reason",required=True)
        if name in ("invoke","preview","capture"):q.add_argument("name");q.add_argument("--inputs",type=Path,required=True)
        if name=="amend":q.add_argument("--review",type=Path,required=True)
    a=p.parse_args()
    if a.command=="assemble":
        c=read(a.definitions)[a.project]
        write({"format":1,"catalog":normalize(a.root),"actions":c["actions"],"views":c["views"],"templates":c["templates"],"checks":c.get("checks",[])})
        return
    if a.command=="init":
        if a.db.exists():p.error("init requires a nonexistent database path")
    elif not a.db.is_dir():p.error("database not initialized")
    with Store(a.db) as db:
        if a.command=="init":
            install(db,read(a.profile),actor=a.actor);write({"installed":True})
        elif a.command=="invoke":
            write({"identity":str(invoke(db,a.name,read(a.inputs),actor=a.actor,reason=a.reason))})
        elif a.command=="capture":
            id,source,rendered=capture(db,a.name,read(a.inputs),actor=a.actor)
            write({"identity":str(id),"sources":str(source),"rendered":str(rendered)})
        elif a.command=="amend":
            amend(db,read(a.profile),read(a.review),actor=a.actor,reason=a.reason);write({"amended":True})
        else:
            with db.read() as r:
                if a.command=="discover":write(discover(r))
                elif a.command=="preview":write(preview(r,a.name,read(a.inputs)))
                else:write(review_amendment(r,read(a.profile)))

if __name__=="__main__":main()
