"""Small Git-friendly reviewed contribution CLI (trusted artifacts only)."""
import argparse
import json
from pathlib import Path
from simple_substrate import Store
from transport import snapshot, restore, contribution, review, apply

def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))
def write(v):print(json.dumps(v,indent=2,ensure_ascii=False,sort_keys=True))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("draft");q.add_argument("--base",required=True);q.add_argument("--actor",required=True);q.add_argument("--reason",required=True);q.add_argument("--action");q.add_argument("--inputs");q.add_argument("--profile")
    for name in ("export","restore","review","apply"):
        q=s.add_parser(name);q.add_argument("--db",type=Path,required=True)
        if name in ("export","restore"):q.add_argument("--snapshot",type=Path,required=True)
        if name=="restore":q.add_argument("--descriptor",required=True);q.add_argument("--trusted-sha256",required=True)
        if name in ("review","apply"):q.add_argument("--contribution",required=True)
        if name=="apply":q.add_argument("--review",required=True)
    a=p.parse_args()
    if a.command=="draft":
        write(contribution(read(a.base),actor=a.actor,reason=a.reason,action=a.action,
              inputs=read(a.inputs) if a.inputs else None,profile=read(a.profile) if a.profile else None));return
    if a.command=="restore":
        restore(a.db,read(a.descriptor),a.snapshot.read_bytes(),trusted_sha256=a.trusted_sha256);return
    if not a.db.is_dir():p.error("database does not exist")
    with Store(a.db) as db:
        if a.command=="export":
            with db.read() as r:d,data=snapshot(r)
            with a.snapshot.open("xb") as f:f.write(data)
            write(d)
        elif a.command=="review":write(review(db,read(a.contribution)))
        else:write(apply(db,read(a.contribution),read(a.review)))
if __name__=="__main__":main()
