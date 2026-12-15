"""Verify the initial committed publication, never regenerate its identities.

The Git tree under review is the candidate trust boundary, not a signature.
The checks below establish the bootstrap's exact content and consistency.
Only a disposable clone is used for pending contribution acceptance tests.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from uuid import UUID

# -I does not add this script directory to sys.path.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_publication import cli,write,PREFIX,EX,ROOT


def read(path):return json.loads(path.read_text(encoding="utf-8"))


def main():
    p=argparse.ArgumentParser();p.add_argument("--record",type=Path,required=True)
    args=p.parse_args();record=args.record.resolve()
    base=record/"baseline";pending=record/"pending"
    descriptor=read(base/"base.json");index=read(base/"index.json")
    seed=read(ROOT/"experiments/luria_sdk/project_seed.json")["entries"]
    expected_profile=read(record/"profile.json")
    assert index["base"]==descriptor
    with TemporaryDirectory() as tmp:
        root=Path(tmp);db=root/"replica"
        assert cli(root,"capabilities")["checked_update"]
        cli(root,"restore","--db",db,"--snapshot",base/"base.nq","--descriptor",base/"base.json","--trusted-sha256",descriptor["sha256"])
        assert cli(root,"profile","--db",db)==expected_profile
        assert cli(root,"check","--db",db)["eligible"]
        query=root/"index.rq"
        query.write_text(PREFIX+"SELECT ?id ?code ?scheme ?status ?title WHERE { ?id sf:scheme ?scheme ; <"+EX+"field/code> ?code ; <"+EX+"field/status> ?status ; sf:title ?title } ORDER BY ?code")
        assert cli(root,"query","--db",db,"--sparql",query)==index["entries"]
        ids=index["identities"]
        assert set(ids)=={e["code"] for e in seed}
        assert len(set(ids.values()))==len(seed)
        assert len(index["entries"])==len(seed)
        from simple_substrate import Store,entity_iri
        from luria_sdk.runtime import field,predicate,uid,SCHEME,TITLE,BODY
        from pyoxigraph import Literal
        with Store(db) as store,store.read() as r:
            for e in seed:
                id=UUID(ids[e["code"]])
                for k,v in ((SCHEME,e["scheme"]),(TITLE,e["title"]),(field("status"),e["status"]),(field("code"),e["code"])):
                    assert r.values(id,k)==frozenset([Literal(v)]),(e["code"],k)
                refs=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
                assert len(refs)==1 and r.material(uid(refs[0]["ref"])).text==e["body"]
                for key in ("source","basis","condition"):
                    if key in e:assert r.values(id,field(key))==frozenset([Literal(e[key])])
                for key in ("evidence","depends_on"):
                    rows=r.query(PREFIX+"SELECT ?target WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(id))+" ; ss:predicate <"+predicate(key)+"> ; ss:target ?target ; sf:index ?n } ORDER BY ?n")
                    assert [str(uid(x["target"])) for x in rows]==[ids[c] for c in e.get(key,[])]
        params=write(root,"params.json",{"role":"contributor"})
        sections=[]
        for name,count in (("governing",3),("observations",4),("proposals",2)):
            rendered=cli(root,"preview","--db",db,name,"--inputs",params)
            assert len(rendered["entries"])==count
            sections.append(rendered["text"])
        expected="# Candidate project context\n\nBootstrap for owner review; the published baseline is not accepted until the review PR is merged.\n\n"+"\n".join(sections)
        assert (base/"CONTEXT.md").read_text(encoding="utf-8")==expected
        capture=index["governing_capture"]
        assert cli(root,"inspect","--db",db,capture["rendered"])["text"]==sections[0]
        assert cli(root,"export","--db",db,"--snapshot",root/"roundtrip.nq")==descriptor
        assert (root/"roundtrip.nq").read_bytes()==(base/"base.nq").read_bytes()
        if pending.exists():
            c=read(pending/"contribution.json");reviewed=read(pending/"review.json")
            assert c["base"]==descriptor
            assert cli(root,"review","--db",db,"--contribution",pending/"contribution.json")==reviewed
            assert reviewed["eligible"]
            receipt=cli(root,"apply","--db",db,"--contribution",pending/"contribution.json","--review",pending/"review.json")
            req=read(ROOT/"experiments/luria_sdk/surface/mvp_requirements.json")["proposal"]
            result=cli(root,"preview","--db",db,"proposals","--inputs",params)
            assert len(result["entries"])==3 and req["body"] in [e["text"] for e in result["entries"]]
            assert cli(root,"preview","--db",db,"governing","--inputs",params)["text"]==sections[0]
            assert cli(root,"inspect","--db",db,capture["rendered"])["text"]==sections[0]
            assert cli(root,"check","--db",db)["eligible"]
            print("PENDING_CONTRIBUTION_VERIFIED "+json.dumps(receipt,sort_keys=True))
        print("COMMITTED_BASELINE_VERIFIED "+json.dumps(descriptor,sort_keys=True))

if __name__=="__main__":main()
