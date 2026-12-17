"""Bootstrap and independently verify the SDK journal; never modify the primary record."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5
import json
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_substrate import Store
from luria_sdk import snapshot, contribution
from luria_sdk.runtime import PROFILE, DEFINITION, DIGEST, canonical, digest, validate_profile, checks
from luria_sdk.concurrent import first_identity
from publish_record import (read, write, require, files, projections, generate,
                            verify_baseline, validate_pr, print_chunks, committed_checks)

RECORD = "urn:luria:sdk-record:v1:identity"
BOOTSTRAP = ("record.json", "genesis-profile.json", "seed.json")

def bootstrap(record, out):
    manifest = read(record/"record.json")
    seed = read(record/"seed.json")
    p = read(record/"genesis-profile.json")
    config = read(record/"publication.json")
    identity = UUID(manifest["id"])
    require(seed["record_id"] == str(identity), "seed record identity differs")
    validate_profile(p)
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        db = root/"db"
        baseline = root/"genesis"
        baseline.mkdir()
        with Store(db) as store:
            with store.transaction(id=uuid5(identity,"genesis"),actor="ChatGPT",
                    message="Install independently scoped SDK record",expected_generation=0) as tx:
                tx.create(id=PROFILE)
                tx.set_values(PROFILE,DEFINITION,[canonical(p)])
                tx.set_values(PROFILE,DIGEST,[digest(p)])
                tx.create(id=identity)
                tx.set_values(identity,RECORD,[str(identity)])
                checks(tx,p)
            with store.read() as r:
                committed_checks(r)
                desc,data=snapshot(r)
                idx,context,docs=projections(r,desc,config,{})
        (baseline/"base.nq").write_bytes(data)
        write(baseline/"base.json",desc);write(baseline/"index.json",idx)
        (baseline/"CONTEXT.md").write_text(context,encoding="utf-8")
        for name,text in docs.items():(baseline/name).write_text(text,encoding="utf-8")
        known={}
        for entry in seed["entries"]:
            key=entry["key"]
            require(key not in known,"duplicate seed key")
            cid=uuid5(identity,"seed/"+key)
            inputs=dict(entry["inputs"])
            for field, refs in entry.get("refs",{}).items():
                require(field not in inputs,"ambiguous seed reference")
                inputs[field]=[known[k] for k in refs]
            c=contribution(read(baseline/"base.json"),actor="ChatGPT",
                reason="Reviewed SDK journal bootstrap: "+key,action=entry["action"],
                inputs=inputs,id=cid)
            draft=root/(str(cid)+".json")
            write(draft,c)
            dest=root/str(cid)
            generate(baseline,config,draft,dest)
            shutil.copytree(dest/"contributions",out/"contributions",dirs_exist_ok=True)
            known[key]=str(first_identity(cid))
            baseline=dest/"baseline"
        shutil.copytree(baseline,out/"baseline")
        desc=verify_baseline(out/"baseline",config)
    print("SDK_RECORD_BOOTSTRAP_OK "+json.dumps({"record":str(identity),"result":desc,"entries":len(known)},sort_keys=True),flush=True)

def verify(base, head, out, base_sha):
    if not base.exists() and not head.exists():
        return
    require(head.exists(),"SDK record cannot disappear")
    if not (base/"baseline").exists():
        require(not base.exists(),"unpublished SDK bootstrap on target; recover explicitly")
        require(not files(head/"submitted"),"bootstrap must not contain submissions")
        bootstrap(head,out)
        if (head/"baseline").exists():
            require(files(head/"baseline")==files(out/"baseline"),"SDK genesis snapshot differs")
            require(files(head/"contributions")==files(out/"contributions"),"SDK genesis archive differs")
            print("SDK_RECORD_GENESIS_REPLAY_VERIFIED",flush=True)
        else:
            require(not files(head/"contributions"),"archive without baseline")
            print("SDK_RECORD_BOOTSTRAP_CANDIDATE_ONLY",flush=True)
            print_chunks(out)
        return
    for name in BOOTSTRAP:
        require((base/name).read_bytes()==(head/name).read_bytes(),"SDK genesis input changed: "+name)
    validate_pr(base,head,out,base_sha=base_sha)
    print("SDK_RECORD_PUBLICATION_VERIFIED",flush=True)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--base",type=Path,required=True)
    a.add_argument("--record",type=Path,required=True)
    a.add_argument("--output",type=Path,required=True)
    a.add_argument("--base-sha",required=True)
    args=a.parse_args()
    verify(args.base,args.record,args.output,args.base_sha)
