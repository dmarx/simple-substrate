"""Read-only migration rehearsal into the maintained configurable SDK.

Preserve raw source and explicit occurrences; never mint held/derived
relations as authored assertions. Outputs are disposable, not authority.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from time import perf_counter
from uuid import NAMESPACE_URL, uuid5
from html import escape

from luria.config import rooted
from luria.adr_index import load_scheme, parse_frontmatter
from luria.contract import for_scheme, codes_of, values_of
from luria.aliases import alias_map
from luria import logic
from luria.facts import facts
from luria_sdk.catalog import normalize
from luria_sdk.runtime import (EX, PREFIX, SCHEME, TITLE, BODY, DIGEST, INDEX,
                               field, predicate, canonical, digest, install, load, uid)
from simple_substrate import Store, entity_iri
from pyoxigraph import Literal
import yaml
from parity import queries, oracle, evaluate, compare, support_set, expected_supports

SOURCE="https://github.com/dmarx/nucleation"
PIN="f6ce59917dfcd4b1c651207af65d335c2ca7c0ca"
LEGACY="a17bb9f9a5326259af617ea097cd259a18680b48"
NS=uuid5(NAMESPACE_URL,SOURCE)
MIG=EX+"migration/"
def ident(*parts):return uuid5(NS,canonical(list(parts)))
def hash_bytes(b):return sha256(b).hexdigest()
def jsonable(x):return json.loads(json.dumps(x,default=str,ensure_ascii=False))
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
def clean(root,pin):
    assert git(root,"rev-parse","HEAD")==pin,"source pin mismatch"
    assert not git(root,"status","--porcelain","--untracked-files=all"),"dirty source"
def batches(seq,n=250):
    for i in range(0,len(seq),n):yield seq[i:i+n]
def write(path,x):path.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8")

def run(root,legacy,out):
    clean(root,PIN);clean(legacy,LEGACY)
    import luria
    # The workflow installs this checkout; record exact source separately.
    assert not out.exists(),"output must be new"
    out.mkdir(parents=True)
    start=perf_counter();catalog=normalize(root)
    raw_cfg=(root/"luria.yaml").read_bytes()
    raw_sections=yaml.safe_load(raw_cfg)
    # Config is retained, not claimed executable. Read-only views are a
    # generic directory slice; native authoring intentionally disabled.
    for s in catalog["schemes"].values():
        s["fields"]["code"]={"kind":"text","many":False,"label":"Legacy code"}
    p={"format":1,"catalog":catalog,"actions":{},"views":{},"templates":{},"checks":[]}
    p["views"]["scheme-directory"]={"parameters":{"scheme":sorted(catalog["schemes"])},
        "query":PREFIX+"SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme ?scheme ; <"+field("code")+"> ?code . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?code ?ref",
        "template":"directory"}
    p["templates"]["directory"]="{% for e in entries %}{{ e.reference }}\n{% endfor %}"
    profile_digest=digest(p)
    docs={};edges=[];unprojected=[];counts=Counter();coverage=Counter()
    def gap(code,name,value,reason):
        unprojected.append({"code":code,"field":name,"value":jsonable(value),"reason":reason})
        counts[reason]+=1
    with rooted(root) as cfg:
        for scheme in cfg.schemes.values():
            for adr in load_scheme(scheme):
                code=adr.code;assert code not in docs
                path=adr.path.resolve().relative_to(root.resolve()).as_posix()
                raw=adr.path.read_bytes();text=raw.decode("utf-8")
                meta,body=parse_frontmatter(text)
                docs[code]={"id":str(ident("entry",code)),"ref":str(ident("body",code,hash_bytes(raw))),
                    "path":path,"sha256":hash_bytes(raw),"bytes":len(raw),"scheme":adr.prefix,
                    "title":adr.title,"status":adr.status_value,"raw":jsonable(meta),"text":text,"fields":{}}
        aliases={k:{"code":v.code,"kind":v.kind,"id":docs[v.code]["id"] if v.code in docs else None} for k,v in alias_map(cfg).items()}
        for code,d in sorted(docs.items()):
            spec=catalog["schemes"][d["scheme"]]["fields"]
            contract={f.name:f for f in for_scheme(cfg.schemes[d["scheme"]]).fields}
            for name,raw in d["raw"].items():
                f=spec.get(name)
                if f is None:
                    gap(code,name,raw,"undeclared-or-structural");continue
                if f.get("derived") or f.get("source"):
                    gap(code,name,raw,"derived-or-sourced-declaration");continue
                if f["kind"]=="reference":
                    c=contract.get(name)
                    if c is None:
                        gap(code,name,raw,"reference-contract-unavailable");continue
                    vs=values_of(c,raw)
                    if vs is None:
                        gap(code,name,raw,"reference-shape");continue
                    targets=codes_of(c,raw)
                    assert len(targets)==len(vs)
                    for i,(spelling,target) in enumerate(zip(vs,targets)):
                        if target not in docs:
                            gap(code,name,spelling,"nonlocal-or-unresolved-reference");continue
                        if docs[target]["scheme"] not in f["targets"] and "*" not in f["targets"]:
                            gap(code,name,spelling,"reference-target-scheme");continue
                        edges.append({"id":str(ident("assertion",code,name,i,target)),"source":code,"field":name,"target":target,"index":i,"written":jsonable(spelling)})
                        coverage["explicit-local-reference"]+=1
                    continue
                # Status may carry a legacy note. Its effective word is
                # stored separately; raw spelling is always retained.
                if name=="status":
                    d["fields"][name]=d["status"];coverage["effective-status"]+=1;continue
                v=raw
                if f["many"] and not isinstance(v,list):v=[v] if v not in (None,"") else []
                if not f["many"] and isinstance(v,list):
                    gap(code,name,raw,"scalar-shape");continue
                vv=v if f["many"] else [v]
                if not vv or any(x is None or isinstance(x,(dict,list,bool)) for x in vv):
                    gap(code,name,raw,"unsupported-value-shape");continue
                if f["kind"]=="integer":
                    if any(type(x) is not int for x in vv):
                        gap(code,name,raw,"integer-shape");continue
                elif any(not isinstance(x,str) for x in vv):
                    gap(code,name,raw,"nontext-value");continue
                d["fields"][name]=v;coverage["authored-field"]+=1
            d["fields"]["code"]=code
            if "status" not in d["fields"]:d["fields"]["status"]=d["status"]
        found=facts(cfg,families={"schema","documents","values","graph"})
        compiled=queries(cfg,catalog)
        held,expected_patterns=oracle(cfg,found,compiled)
    extract_s=perf_counter()-start
    start=perf_counter()
    with Store(out/"replica") as db:
        install(db,p,actor="Read-only migration rehearsal")
        for batch in batches(sorted(docs)):
            with db.transaction(message="Import pinned authored documents") as tx:
                for code in batch:
                    d=docs[code];id=tx.create(id=ident("entry",code))
                    for k,v in ((SCHEME,d["scheme"]),(TITLE,d["title"]),(DIGEST,profile_digest),
                                (MIG+"source",SOURCE+"/blob/"+PIN+"/"+d["path"]),(MIG+"sha256",d["sha256"]),
                                (MIG+"rawFrontmatter",canonical(d["raw"]))):
                        tx.set_values(id,k,[v])
                    for k,v in d["fields"].items():
                        tx.set_values(id,field(k),[canonical(v) if isinstance(v,list) else v])
                    frag=tx.introduce(d["text"],"Legacy source attribution preserved in document; native authorship not asserted",
                                      source=SOURCE+"/blob/"+PIN+"/"+d["path"],id=ident("fragment",code,d["sha256"]))
                    tx.attach(id,BODY,frag,id=ident("body",code,d["sha256"]))
        for batch in batches(edges,500):
            with db.transaction(message="Import explicitly authored local reference occurrences") as tx:
                for a in batch:
                    id=tx.connect(ident("entry",a["source"]),predicate(a["field"]),ident("entry",a["target"]),
                                  id=ident("assertion",a["source"],a["field"],a["index"],a["target"]))
                    tx.set_values(id,INDEX,[a["index"]]);tx.set_values(id,DIGEST,[profile_digest])
                    tx.set_values(id,MIG+"written", [canonical(a["written"])])
        load_s=perf_counter()-start;start=perf_counter()
        with db.read() as r:
            assert load(r)==p
            rows=r.query(PREFIX+"SELECT ?id ?code WHERE { ?id sf:scheme ?s ; <"+field("code")+"> ?code }")
            assert {(str(uid(row["id"])),row["code"].value) for row in rows}=={(d["id"],c) for c,d in docs.items()}
            actual=r.query(PREFIX+"SELECT ?a ?s ?p ?t ?i ?w WHERE { ?a a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t ; sf:index ?i ; <"+MIG+"written> ?w }")
            expected={(a["id"],docs[a["source"]]["id"],predicate(a["field"]),docs[a["target"]]["id"],a["index"],canonical(a["written"])) for a in edges}
            assert {(str(uid(x["a"])),str(uid(x["s"])),x["p"].value,str(uid(x["t"])),int(x["i"].value),x["w"].value) for x in actual}==expected
            assert int(r.query(PREFIX+"SELECT (COUNT(*) AS ?n) WHERE { ?a a ss:Assertion }")[0]["n"].value)==len(edges)
            for code,d in docs.items():
                from uuid import UUID
                id=UUID(d["id"])
                assert hash_bytes(r.material(UUID(d["ref"])).text.encode("utf-8"))==d["sha256"]
                assert r.values(id,SCHEME)==frozenset([Literal(d["scheme"])])
                assert r.values(id,TITLE)==frozenset([Literal(d["title"])])
                assert r.values(id,MIG+"source")==frozenset([Literal(SOURCE+"/blob/"+PIN+"/"+d["path"])])
                assert r.values(id,MIG+"sha256")==frozenset([Literal(d["sha256"])])
                assert r.values(id,MIG+"rawFrontmatter")==frozenset([Literal(canonical(d["raw"]))])
                for k,v in d["fields"].items():
                    assert r.values(id,field(k))==frozenset([Literal(canonical(v) if isinstance(v,list) else v)])
            code_by_id={d["id"]:c for c,d in docs.items()}
            supports,actual_patterns,timings=evaluate(r,catalog,code_by_id,compiled)
            semantic=compare(supports,actual_patterns,held,expected_patterns,timings)
            native_supports=support_set(supports);expected=expected_supports(catalog,docs,edges)
            semantic['supports']={'native':len(native_supports),'expected':len(expected),'missing':sorted(expected-native_supports),'extra':sorted(native_supports-expected)}
            generation=r.generation
            triple_count=int(r.query("SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }")[0]["n"].value)
        verify_s=perf_counter()-start
    authored={(a["source"],a["field"],a["target"]) for a in edges}
    report={"format":1,"scope":"read-only authored projection; NOT semantic parity or cutover","source":PIN,"legacy_reader":LEGACY,
        "source_config_sha256":hash_bytes(raw_cfg),"profile_sha256":profile_digest,"documents":len(docs),"source_bytes":sum(d["bytes"] for d in docs.values()),
        "schemes":dict(Counter(d["scheme"] for d in docs.values())),"aliases":len(aliases),"explicit_occurrences":len(edges),
        "authored_edge_set":len(authored),"legacy_held_edge_set":len(held),"held_only":len(held-authored),"authored_only":len(authored-held),
        "projected_values":dict(coverage),"unprojected":dict(counts),"generation":generation,"current_triples":triple_count,
        "replica_disk_bytes":sum(f.stat().st_size for f in (out/"replica").rglob("*") if f.is_file()),
        "seconds":{"extract_and_oracle":extract_s,"load":load_s,"verify":verify_s},
        "verification":{"source_digests":"all matched","native_entry_ids":"all matched","projected_fields":"all matched","explicit_occurrences":"all matched"},
        "gaps":["effective/derived fields and converse/inference realization","full pattern/chain/lint parity","remote resolution and alias reconciliation","historic source migration","legacy views, briefs, workflows and policy","incremental evaluation"]}
    # Every top-level declaration gets an explicit status; preserve exact config.
    inventory={}
    for key,value in raw_sections.items():
        items=value.keys() if isinstance(value,dict) else ["$"]
        inventory[key]={str(k):("partial-normalized-metadata" if key=="schemes" else "preserved-not-executable") for k in items}
    write(out/"semantic-parity.json",semantic)
    write(out/"held-supports.json",[{"relation":k,"supports":sorted(v,key=lambda x:(x["assertion"],x["orientation"]))} for k,v in sorted(supports.items())])
    report["semantic_parity"]={"held_native":semantic["held"]["native"],"held_missing":len(semantic["held"]["missing"]),"held_extra":len(semantic["held"]["extra"]),
        "supports_native":semantic["supports"]["native"],"supports_missing":len(semantic["supports"]["missing"]),"supports_extra":len(semantic["supports"]["extra"]),
        "patterns_matched":sum(not v["missing"] and not v["extra"] for v in semantic["patterns"].values()),"patterns_total":len(compiled),"seconds":timings}
    write(out/"coverage.json",inventory);write(out/"report.json",report);write(out/"profile.json",p)
    write(out/"aliases.json",aliases);write(out/"unprojected.json",unprojected)
    write(out/"relation-differences.json",{"held_only":sorted(held-authored),"authored_only":sorted(authored-held)})
    write(out/"identities.json",{c:{k:v for k,v in d.items() if k not in ("text","raw","fields")} for c,d in sorted(docs.items())})
    (out/"luria.yaml").write_bytes(raw_cfg)
    # Small static index; source links remain pinned. No candidate/authority claim.
    esc=lambda v:escape(str(v),quote=True)
    html=['<!doctype html><meta charset="utf-8"><title>Nucleation migration rehearsal</title><h1>Nucleation — read-only migration rehearsal</h1>',
          '<p>Not authoritative. Source '+PIN+'; projected authored entries, not complete legacy semantics.</p>',
          '<p><a href="report.json">Fidelity report</a> · <a href="coverage.json">Configuration coverage</a></p>']
    for code,d in sorted(docs.items()):
        html.append('<p id="'+esc(d["id"])+'"><a href="'+esc(SOURCE+"/blob/"+PIN+"/"+d["path"])+'">'+esc(code+" · "+d["title"])+'</a> · '+esc(d["scheme"]+" / "+d["status"])+'</p>')
    (out/"index.html").write_text("\n".join(html),encoding="utf-8")
    clean(root,PIN);clean(legacy,LEGACY)
    print("MIGRATION_REHEARSAL_OK",json.dumps(report,sort_keys=True),flush=True)
    assert not semantic["supports"]["missing"] and not semantic["supports"]["extra"],"authored support parity gap; inspect semantic-parity.json"
    assert not semantic["held"]["missing"] and not semantic["held"]["extra"],"held relation parity gap; inspect semantic-parity.json"
    assert all(not v["missing"] and not v["extra"] for v in semantic["patterns"].values()),"pattern parity gap; inspect semantic-parity.json"

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ap.add_argument("--legacy",type=Path,required=True);ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args();run(a.root.resolve(),a.legacy.resolve(),a.output.resolve())
