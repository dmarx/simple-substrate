"""Generate a real candidate project publication and an unaccepted contribution.

Run with the installed SDK and exact checked-update wheel. No repository
writes except explicitly requested output artifacts; no authorization claims.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PREFIX="PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "
EX="urn:luria:surface:v1:"
ROOT=Path(__file__).resolve().parents[1]
ACTOR="Assistant (project-record transcription)"

def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    return path

def cli(root,*args,ok=True):
    exe=Path(sys.executable).parent/"luria-record"
    result=subprocess.run([str(exe),*map(str,args)],cwd=root,text=True,capture_output=True)
    if ok:
        if result.returncode:raise RuntimeError((args,result.stderr,result.stdout))
        return json.loads(result.stdout)
    if not result.returncode:raise AssertionError(("expected rejection",args))
    return result.stderr

def main():
    a=argparse.ArgumentParser()
    a.add_argument("--output",type=Path,required=True)
    args=a.parse_args();out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    published=out/"baseline";published.mkdir()
    pending=out/"pending";pending.mkdir()
    profile=ROOT/"project-record/profile.json"
    seed=json.loads((ROOT/"experiments/luria_sdk/project_seed.json").read_text())["entries"]
    req=json.loads((ROOT/"experiments/luria_sdk/surface/mvp_requirements.json").read_text())["proposal"]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);db=root/"record"
        assert cli(root,"capabilities")["checked_update"]
        cli(root,"init","--db",db,"--profile",profile,"--actor",ACTOR)
        ids={}
        for e in seed:
            body={"title":e["title"],"body":e["body"],"code":e["code"]}
            if e["scheme"]=="OBSERVATION":
                action="observe";body["source"]=e["source"]
            else:
                action="propose"
                body["condition"]=e.get("condition","Explicit owner direction recorded in the seed; transcription for review.")
                if "basis" in e:body["basis"]=e["basis"]
                for k in ("evidence","depends_on"):
                    if e.get(k):body[k]=[ids[c] for c in e[k]]
            id=cli(root,"invoke","--db",db,action,"--inputs",write(root/"input.json",body),
                   "--actor",ACTOR,"--reason","Bootstrap "+e["code"])["identity"]
            ids[e["code"]]=id
            if e["status"]=="Active":
                cli(root,"invoke","--db",db,"approve","--inputs",write(root/"input.json",{"entry":id}),
                    "--actor",ACTOR,"--reason","Transcribe previously given owner direction; not new approval")
        assert cli(root,"check","--db",db)["eligible"]
        params=write(root/"params.json",{"role":"contributor"})
        sections=[]
        for name,count in (("governing",3),("observations",4),("proposals",2)):
            result=cli(root,"preview","--db",db,name,"--inputs",params)
            assert len(result["entries"])==count
            sections.append(result["text"])
        pinned=cli(root,"capture","--db",db,"governing","--inputs",params,"--actor",ACTOR)
        baseline=cli(root,"export","--db",db,"--snapshot",published/"base.nq")
        write(published/"base.json",baseline)
        query=root/"index.rq"
        query.write_text(PREFIX+"SELECT ?id ?code ?scheme ?status ?title WHERE { ?id sf:scheme ?scheme ; <"+EX+"field/code> ?code ; <"+EX+"field/status> ?status ; sf:title ?title } ORDER BY ?code")
        rows=cli(root,"query","--db",db,"--sparql",query)
        assert len(rows)==9
        write(published/"index.json",{"base":baseline,"entries":rows,"identities":ids,"governing_capture":pinned})
        (published/"CONTEXT.md").write_text("# Candidate project context\n\nBootstrap for owner review; the published baseline is not accepted until the review PR is merged.\n\n"+"\n".join(sections),encoding="utf-8")
        # File an actual requirements proposal. The candidate stays outside
        # the baseline, even when native review says eligible.
        body={"code":"PROP-003","title":req["title"],"body":req["body"],"condition":"Owner reviews MVP scope and retained technical requirements.",
              "evidence":[ids["OBS-002"],ids["OBS-003"]],"depends_on":[ids["ADR-003"]]}
        c=cli(root,"draft","--base",published/"base.json","--actor",ACTOR,"--reason",req["reason"],"--action","propose","--inputs",write(root/"requirements.json",body))
        write(pending/"contribution.json",c)
        inspected=cli(root,"review","--db",db,"--contribution",pending/"contribution.json")
        assert inspected["eligible"];write(pending/"review.json",inspected)
        assert cli(root,"export","--db",db,"--snapshot",root/"unchanged.nq")==baseline
        assert (root/"unchanged.nq").read_bytes()==(published/"base.nq").read_bytes()
        # Reviewer fixture, isolated from publishable baseline.
        clone=root/"clone"
        cli(root,"restore","--db",clone,"--snapshot",published/"base.nq","--descriptor",published/"base.json","--trusted-sha256",baseline["sha256"])
        assert cli(root,"review","--db",clone,"--contribution",pending/"contribution.json")==inspected
        receipt=cli(root,"apply","--db",clone,"--contribution",pending/"contribution.json","--review",pending/"review.json")
        assert cli(root,"inspect","--db",clone,pinned["rendered"])["text"]==sections[0]
        updated=cli(root,"preview","--db",clone,"proposals","--inputs",params)
        assert len(updated["entries"])==3
        assert req["body"] in [e["text"] for e in updated["entries"]]
        assert cli(root,"preview","--db",clone,"governing","--inputs",params)["text"]==sections[0]
        assert cli(root,"check","--db",clone)["eligible"]
        print("PROJECT_PUBLICATION_OK "+json.dumps({"baseline":baseline,"entries":len(rows),"pending_id":c["id"],"fixture_receipt":receipt},sort_keys=True),flush=True)
    # Public, bounded log transport for GitHub-only collaborator. No secrets
    # or private text: source inputs are already in the reviewed repository.
    # JSON chunks preserve UTF-8 and newlines; publication is a separate PR.
    for path in sorted(out.rglob("*")):
        if path.is_file():
            data=path.read_text(encoding="utf-8")
            for i in range(0,len(data),2400):
                print("PUBLICATION_CHUNK "+json.dumps({"path":path.relative_to(out).as_posix(),"offset":i,"text":data[i:i+2400]},ensure_ascii=True),flush=True)

if __name__=="__main__":main()
