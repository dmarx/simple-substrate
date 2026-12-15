"""Test the installed wheel/console command outside the checkout, without Luria."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

NS="urn:simple-substrate:v3:"
EX="urn:luria:surface:v1:"
PREFIX=f"PREFIX ss: <{NS}> PREFIX sf: <{EX}> "
NATIVE=os.environ["BINDING"]=="patched"

def run(root,*args,ok=True):
    env={k:v for k,v in os.environ.items() if k!="PYTHONPATH"}
    exe=Path(sys.executable).parent/"luria-record"
    result=subprocess.run([str(exe),*map(str,args)],cwd=root,env=env,text=True,capture_output=True)
    if ok:
        assert result.returncode==0,(args,result.stderr,result.stdout)
        return json.loads(result.stdout)
    assert result.returncode!=0,(args,result.stdout)
    return result.stderr

def write(root,name,value):
    path=root/name;path.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8");return path

def main():
    # A third-party profile does not need a legacy parser or repository.
    from importlib.util import find_spec
    assert find_spec("luria") is None
    from luria_sdk import __file__ as location
    assert "site-packages" in location,location
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        cap=run(root,"capabilities")
        assert cap["checked_update"]==NATIVE
        profile={"format":1,"catalog":{"schemes":{"NOTE":{"title":"Notes","fields":{
            "status":{"kind":"vocabulary","many":False,"closed":True,"terms":{"Draft":{},"Reviewed":{}}}
        }}},"views":{}},"actions":{
            "file":{"operation":"create","scheme":"NOTE","inputs":[],"fixed":{"status":"Draft"}},
            "revise":{"operation":"revise-body","scheme":"NOTE"},
            "promote":{"operation":"set-field","scheme":"NOTE","field":"status","from":["Draft"],"to":"Reviewed"}
        },"views":{"brief":{"parameters":{"role":["reader","writer"]},
            "query":PREFIX+"SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme 'NOTE' . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } ORDER BY ?ref",
            "template":"brief"}},"templates":{"brief":"{{ parameters.role }}\n{% for e in entries %}{{ e.text }}\n{% endfor %}"},
            "checks":[{"query":PREFIX+"SELECT ?title WHERE { ?a sf:scheme ?s ; sf:title ?title . ?b sf:scheme ?s ; sf:title ?title . FILTER(?a != ?b) }","expect":"empty"}] if NATIVE else []}
        profile_path=write(root,"profile.json",profile)
        db=root/"record"
        run(root,"init","--db",db,"--profile",profile_path,"--actor","Fixture")
        found=run(root,"discover","--db",db)
        assert set(found["actions"])=={"file","revise","promote"}
        inputs=write(root,"entry.json",{"title":"A note","body":"Original 😀"})
        entry=run(root,"invoke","--db",db,"file","--inputs",inputs,"--actor","Fixture","--reason","File note")["identity"]
        params=write(root,"params.json",{"role":"reader"})
        before=run(root,"preview","--db",db,"brief","--inputs",params)
        old=before["entries"][0]["reference"]
        pinned=run(root,"capture","--db",db,"brief","--inputs",params,"--actor","Fixture")
        baseline=run(root,"export","--db",db,"--snapshot",root/"base.nq")
        base=write(root,"base.json",baseline)
        new_inputs=write(root,"revise.json",{"entry":entry,"reference":old,"body":"Revised 😀"})
        draft=run(root,"draft","--base",base,"--actor","Fixture","--reason","Correct note","--action","revise","--inputs",new_inputs)
        change=write(root,"contribution.json",draft)
        if NATIVE:
            checked=run(root,"review","--db",db,"--contribution",change)
            assert checked["eligible"]
            approved=write(root,"review.json",checked)
            receipt=run(root,"apply","--db",db,"--contribution",change,"--review",approved)
            clone=root/"clone"
            run(root,"restore","--db",clone,"--snapshot",root/"base.nq","--descriptor",base,"--trusted-sha256",baseline["sha256"])
            assert run(root,"review","--db",clone,"--contribution",change)==checked
            assert run(root,"apply","--db",clone,"--contribution",change,"--review",approved)==receipt
            assert run(root,"export","--db",db,"--snapshot",root/"a.nq")==run(root,"export","--db",clone,"--snapshot",root/"b.nq")
            assert (root/"a.nq").read_bytes()==(root/"b.nq").read_bytes()
        else:
            assert "CapabilityUnavailable" in run(root,"review","--db",db,"--contribution",change,ok=False)
            run(root,"invoke","--db",db,"revise","--inputs",new_inputs,"--actor","Fixture","--reason","Correct note")
        assert run(root,"inspect","--db",db,old)["retired"]
        assert not run(root,"inspect","--db",db,old,"--at",before["generation"])["retired"]
        assert run(root,"inspect","--db",db,pinned["rendered"])["text"]==before["text"]
        assert "Revised 😀" in run(root,"preview","--db",db,"brief","--inputs",params)["text"]
        run(root,"invoke","--db",db,"promote","--inputs",write(root,"promote.json",{"entry":entry}),"--actor","Fixture","--reason","Review")
        assert "Reviewed" in run(root,"inspect","--db",db,entry)["fields"]["status"][0]
        assert run(root,"check","--db",db)["eligible"]
        query=root/"query.rq";query.write_text(PREFIX+"ASK { ?s sf:scheme 'NOTE' }")
        assert run(root,"query","--db",db,"--sparql",query)
        assert run(root,"commit","--db",db,1)["generation"]==1
    print("INSTALLED_SDK_OK",NATIVE)

if __name__=="__main__":main()
