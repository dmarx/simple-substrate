"""Construct or verify the first proposed advancement of the published record.

The actual PR base is checked out separately by read-only CI. Never
regenerate identities from bootstrap inputs or silently rebase a proposal.
This is a project-specific integration exercise, not a generic Git bot.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_publication import cli,write,PREFIX,EX

def read(path):return json.loads(path.read_text(encoding="utf-8"))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--contribution",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--verify",type=Path)
    a=p.parse_args()
    base=a.base.resolve();pending=a.contribution.resolve();out=a.output.resolve()
    desc=read(base/"base.json");index=read(base/"index.json")
    c=read(pending/"contribution.json");review=read(pending/"review.json")
    assert c["base"]==desc and index["base"]==desc and review["base"]==desc
    assert c["action"]["name"]=="propose" and c["action"]["inputs"]["code"]=="PROP-003"
    assert review["eligible"]
    out.mkdir(parents=True,exist_ok=False)
    dest=out/"baseline";dest.mkdir()
    archive=out/"contributions"/"PROP-003";archive.mkdir(parents=True)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);db=root/"record"
        assert cli(root,"capabilities")["checked_update"]
        cli(root,"restore","--db",db,"--snapshot",base/"base.nq","--descriptor",base/"base.json","--trusted-sha256",desc["sha256"])
        assert cli(root,"check","--db",db)["eligible"]
        params=write(root/"params.json",{"role":"contributor"})
        old={name:cli(root,"preview","--db",db,name,"--inputs",params) for name in ("governing","observations","proposals")}
        assert [len(old[n]["entries"]) for n in old]==[3,4,2]
        assert cli(root,"review","--db",db,"--contribution",pending/"contribution.json")==review
        # Explicit apply in an isolated candidate; the authoritative Git
        # tree advances only if the owner accepts this PR.
        receipt=cli(root,"apply","--db",db,"--contribution",pending/"contribution.json","--review",pending/"review.json")
        assert receipt["generation"]==desc["generation"]+1
        assert receipt["identity"]==review["identity"]
        assert cli(root,"check","--db",db)["eligible"]
        sections={name:cli(root,"preview","--db",db,name,"--inputs",params) for name in old}
        for name in ("governing","observations"):
            assert sections[name]["text"]==old[name]["text"]
            assert sections[name]["entries"]==old[name]["entries"]
        assert len(sections["proposals"]["entries"])==3
        assert c["action"]["inputs"]["body"] in [e["text"] for e in sections["proposals"]["entries"]]
        capture=index["governing_capture"]
        assert cli(root,"inspect","--db",db,capture["rendered"])["text"]==old["governing"]["text"]
        assert cli(root,"inspect","--db",db,capture["rendered"],"--at",desc["generation"])["text"]==old["governing"]["text"]
        new=cli(root,"export","--db",db,"--snapshot",dest/"base.nq")
        assert new["generation"]==receipt["generation"] and new["head"]==receipt["commit"]
        assert new["profile"]==desc["profile"]
        write(dest/"base.json",new)
        q=root/"index.rq"
        q.write_text(PREFIX+"SELECT ?id ?code ?scheme ?status ?title WHERE { ?id sf:scheme ?scheme ; <"+EX+"field/code> ?code ; <"+EX+"field/status> ?status ; sf:title ?title } ORDER BY ?code")
        rows=cli(root,"query","--db",db,"--sparql",q)
        assert len(rows)==10
        # Preserve every prior index row, and verify new standing.
        assert all(row in rows for row in index["entries"])
        row=[r for r in rows if r not in index["entries"]]
        assert len(row)==1 and row[0]["code"]=='"PROP-003"' and row[0]["status"]=='"Proposed"'
        write(dest/"index.json",{"base":new,"entries":rows,"identities":{**index["identities"],"PROP-003":receipt["identity"]},"governing_capture":capture})
        (dest/"CONTEXT.md").write_text("# Project context\n\nGeneration "+str(new["generation"])+". Proposed entries are not governing instructions. This publication becomes authoritative only upon reviewed integration.\n\n"+"\n".join(sections[n]["text"] for n in sections),encoding="utf-8")
        for name in ("contribution.json","review.json"):
            (archive/name).write_bytes((pending/name).read_bytes())
        write(archive/"receipt.json",{"base":desc,"result":new,"native_receipt":receipt})
        # Independent restoration of the candidate verifies roundtrip and
        # historical source capture before the generated tree is offered.
        replica=root/"replica"
        cli(root,"restore","--db",replica,"--snapshot",dest/"base.nq","--descriptor",dest/"base.json","--trusted-sha256",new["sha256"])
        assert cli(root,"export","--db",replica,"--snapshot",root/"roundtrip.nq")==new
        assert (root/"roundtrip.nq").read_bytes()==(dest/"base.nq").read_bytes()
        assert cli(root,"inspect","--db",replica,capture["rendered"],"--at",desc["generation"])["text"]==old["governing"]["text"]
    if a.verify:
        for path in sorted(out.rglob("*")):
            if path.is_file():
                rel=path.relative_to(out)
                assert (a.verify.resolve()/rel).read_bytes()==path.read_bytes(),str(rel)
        assert not (a.verify/"pending").exists()
        print("INTEGRATED_PUBLICATION_VERIFIED "+json.dumps(new,sort_keys=True),flush=True)
    else:
        print("INTEGRATION_CANDIDATE_OK "+json.dumps(new,sort_keys=True),flush=True)
        for path in sorted(out.rglob("*")):
            if path.is_file():
                data=path.read_text(encoding="utf-8")
                for i in range(0,len(data),2400):
                    print("INTEGRATION_CHUNK "+json.dumps({"path":path.relative_to(out).as_posix(),"offset":i,"text":data[i:i+2400]},ensure_ascii=True),flush=True)

if __name__=="__main__":main()
