"""Actual Luria source projection and native inquiry/authoring pilot."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import NAMESPACE_URL, uuid5

from pyoxigraph import Store as NativeStore, Literal
from simple_substrate import Store, Rejected, Missing, entity_iri
from sdk import *

# Source text guards: do not claim parity if the source rule changes.
# Each spec lists source scheme/status, field, target scheme/status, reverse witness.
SPECS={
"current_account_on_superseded_claim":("SYNTHESIS","Current","integrates","CLAIM","Superseded",False),
"current_account_on_superseded_account":("SYNTHESIS","Current","integrates","SYNTHESIS","Superseded",False),
"inverted_premise":("CLAIM","Active","rests_on","CLAIM","Proposed",False),
"inverted_ground":("CLAIM","Active","grounds","THEORY","Proposed",False),
"answered_but_open":("CLAIM","Active","answers","QUESTION","Open",True),
"answered_but_open_reading":("THEORY","Active","answers","QUESTION","Open",True),
"read_but_unreached":("NOTE","Read","paper","LIT","Unavailable",False),
"read_but_unfetched":("NOTE","Read","paper","LIT","Unfetched",False),
"read_but_unreviewed":("NOTE","Read","paper","LIT","Deferred",False),
}
DERIVED={
"supersedes_claim":("(c:CLAIM)-[:supersedes]->(p:CLAIM)",("c","p"),(("c","CLAIM"),("p","CLAIM")),(("c","supersedes","p"),),""),
"argued_from":("(c:CLAIM)<-[:concludes]-(g:ARG)-[:rests_on]->(p:CLAIM) WHERE NOT (g {status: 'Rejected'})",("c","g","p"),(("c","CLAIM"),("g","ARG"),("p","CLAIM")),(("g","concludes","c"),("g","rests_on","p")),'FILTER NOT EXISTS { ?g l:status "Rejected" }'),
"argued_for":("(c:CLAIM)<-[:concludes]-(g:ARG)",("c","g"),(("c","CLAIM"),("g","ARG")),(("g","concludes","c"),),""),
"argued_for_undercut":("(c:CLAIM)<-[:concludes]-(g:ARG)<-[:undercuts]-(u:CLAIM)",("c","g","u"),(("c","CLAIM"),("g","ARG"),("u","CLAIM")),(("g","concludes","c"),("u","undercuts","g")),""),
}


def edge(i,s,f,t):
    return f"?a{i} a ss:Assertion ; ss:source ?{s} ; ss:predicate <{relation(f)}> ; ss:target ?{t} . "


def queries(cfg):
    result={}
    def query(variables,body):
        return PREFIX+"SELECT DISTINCT "+" ".join("?"+v for v in variables)+" WHERE { "+body+" }"
    for name,(a,sa,f,b,sb,rev) in SPECS.items():
        # The exact original variable names are immaterial to witness order;
        # assert parsed source text against known literal rule below.
        variables=("t","s") if rev else ("s","t")
        result[name]=(variables,query(variables,f'?s l:scheme "{a}" ; l:status "{sa}" . ?t l:scheme "{b}" ; l:status "{sb}" . '+edge(0,"s",f,"t")))
    guards={
        "current_account_on_superseded_claim":"(s:SYNTHESIS {status: 'Current'})-[:integrates]->(c:CLAIM {status: 'Superseded'})",
        "current_account_on_superseded_account":"(s:SYNTHESIS {status: 'Current'})-[:integrates]->(p:SYNTHESIS {status: 'Superseded'})",
        "inverted_premise":"(c:CLAIM {status: 'Active'})-[:rests_on]->(p:CLAIM {status: 'Proposed'})",
        "inverted_ground":"(c:CLAIM {status: 'Active'})-[:grounds]->(t:THEORY {status: 'Proposed'})",
        "answered_but_open":"(q:QUESTION {status: 'Open'})<-[:answers]-(c:CLAIM {status: 'Active'})",
        "answered_but_open_reading":"(q:QUESTION {status: 'Open'})<-[:answers]-(t:THEORY {status: 'Active'})",
        "read_but_unreached":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unavailable'})",
        "read_but_unfetched":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unfetched'})",
        "read_but_unreviewed":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Deferred'})",
    }
    for name,(source,variables,types,edges,extra) in DERIVED.items():
        guards[name]=source
        body=" ".join(f'?{v} l:scheme "{s}" .' for v,s in types)+" "+" ".join(edge(i,*e) for i,e in enumerate(edges))+extra
        result[name]=(variables,query(variables,body))
    for name,source in guards.items():
        assert " ".join(cfg.patterns[name].match.split())==" ".join(source.split()),name
    return result


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()


def clean(root):
    if git(root,"status","--porcelain"):raise ValueError("source worktree is dirty")
    return git(root,"rev-parse","HEAD")


def oracle(cfg,found,rules):
    from luria import logic,pattern_rules
    derived=logic.derive("relations",found=found,extra=pattern_rules.program({n:cfg.patterns[n].parsed for n in rules},nodes=True))
    grouped=defaultdict(dict)
    for name,key,i,code in derived.get("pattern_node",()):
        grouped[name,key][i]=code
    expected={name:set() for name in rules}
    for (name,_),nodes in grouped.items():
        assert set(nodes)==set(range(len(rules[name][0])))
        expected[name].add(tuple(nodes[i] for i in range(len(nodes))))
    held={(s,f,t) for _,f,s,t in derived.get("held",())}
    return held,expected


def batches(seq,n=500):
    for i in range(0,len(seq),n):yield seq[i:i+n]


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def run(db,root,require_native):
    from luria.config import rooted
    from luria.adr_index import load_scheme
    from luria.facts import facts,Fact
    head=clean(root)
    if head!="09e09f9ec8296e8e714388e2cd042505d6a5990a":raise ValueError("unexpected source pin")
    with db.read() as r:assert r.generation==0
    with rooted(root) as cfg:
        rules=queries(cfg)
        tick=perf_counter()
        found=facts(cfg,families={"schema","documents","values","graph"})
        held,expected=oracle(cfg,found,rules)
        docs={}
        for scheme in cfg.schemes.values():
            for adr in load_scheme(scheme):
                assert adr.code not in docs
                docs[adr.code]=adr
        statuses={f.args[0]:f.args[1] for f in found if f.predicate=="status"}
        assert set(statuses)==set(docs)
        assert all(s in docs and t in docs for s,_,t in held)
        source_s=perf_counter()-tick
        namespace=uuid5(NAMESPACE_URL,"https://github.com/dmarx/nucleation@"+head)
        ids={c:uuid5(namespace,"document:"+c) for c in docs}
        codes={entity_iri(i):c for c,i in ids.items()}
        tick=perf_counter()
        refs={};hashes={};total_bytes=0
        for batch in batches(sorted(docs)):
            with db.transaction(message="Import pinned source documents") as tx:
                for code in batch:
                    adr=docs[code]
                    path=adr.path.resolve().relative_to(root.resolve()).as_posix()
                    raw=adr.path.read_bytes()
                    text=raw.decode("utf-8")
                    checksum=digest(text);hashes[code]=checksum;total_bytes+=len(raw)
                    source="https://github.com/dmarx/nucleation/blob/"+head+"/"+path
                    id=tx.create(id=ids[code])
                    for p,v in ((CODE,code),(SCHEME,adr.prefix),(STATUS,statuses[code]),(TITLE,adr.title),
                                (VERSION,str(adr.version)),(KIND,"imported"),(SOURCE,source),(DIGEST,checksum)):
                        tx.set_values(id,p,[v])
                    f=tx.introduce(text,"Source authorship not asserted",source=source,id=uuid5(namespace,"fragment:"+code))
                    refs[code]=tx.attach(id,BODY,f,id=uuid5(namespace,"reference:"+code))
        for batch in batches(sorted(held)):
            with db.transaction(message="Import semantic held relations") as tx:
                for s,f,t in batch:
                    tx.connect(ids[s],relation(f),ids[t],id=uuid5(namespace,json.dumps([s,f,t],separators=(",",":"))))
        load_s=perf_counter()-tick
        def findings(view,names=rules):
            return {n:{tuple(codes[row[v]] for v in rules[n][0]) for row in view.query(rules[n][1])} for n in names}
        tick=perf_counter()
        with db.read() as r:
            actual=findings(r)
            assert actual==expected,{n:(len(actual[n]),len(expected[n])) for n in rules if actual[n]!=expected[n]}
            edge_rows=r.query(PREFIX+"SELECT ?s ?p ?t WHERE { ?a a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t }")
            from urllib.parse import unquote
            assert {(codes[row["s"]],unquote(row["p"].value.removeprefix(EX+"relation/")),codes[row["t"]]) for row in edge_rows}==held
            for c,ref in refs.items():
                assert digest(r.material(ref).text)==hashes[c]
            generation=r.generation
        verify_s=perf_counter()-tick
        native=None
        if require_native:
            assert hasattr(NativeStore,"checked_update"),"patched binding missing"
            assert not any(expected[n] for n in SPECS)
            # Select an actual inverted-premise topology, not a fabricated edge.
            candidates=[]
            for s,f,t in held:
                if f=="rests_on" and s!=t and docs[s].prefix==docs[t].prefix=="CLAIM":
                    delta={c:v for c,v in ((s,"Active"),(t,"Proposed")) if statuses[c]!=v}
                    if delta:candidates.append((len(delta),s,t,delta))
            _,s,t,delta=min(candidates,key=lambda x:x[:3])
            changed=[Fact("status",(f.args[0],delta[f.args[0]])) if f.predicate=="status" and f.args[0] in delta else f for f in found]
            other_held,want=oracle(cfg,changed,rules)
            assert other_held==held and want["inverted_premise"]
            def stage(tx,strict,material=False):
                for c,v in delta.items():tx.set_values(ids[c],STATUS,[v])
                if material:
                    f=tx.introduce("Rejected counterfactual note.","Pilot")
                    ref=tx.attach(ids[s],EX+"counterfactual",f)
                for n in SPECS:tx.check(rules[n][1],expect="empty" if strict else None)
                return (f,ref) if material else None
            def decode(results):
                return {n:{tuple(codes[x] for x in row) for row in rows} for n,(_,rows) in zip(SPECS,results)}
            tick=perf_counter()
            try:
                with db.transaction(actor="Pilot",message="Hypothetical veto") as tx:
                    f,ref=stage(tx,True,True)
                raise AssertionError("expected veto")
            except Rejected as err:
                assert decode(err.results)=={n:want[n] for n in SPECS}
            veto_s=perf_counter()-tick
            with db.read() as r:
                assert r.generation==generation and findings(r)==expected
                try:r.entity(ref)
                except Missing:pass
                else:raise AssertionError("veto material reference persisted")
                try:r.fragment(f.fragment)
                except Missing:pass
                else:raise AssertionError("veto fragment persisted")
            with db.transaction(message="Advisory hypothetical") as tx:stage(tx,False)
            assert decode(tx.results)=={n:want[n] for n in SPECS}
            with db.read() as r:assert findings(r)==want
            with db.transaction(message="Strict repair") as tx:
                for c in delta:tx.set_values(ids[c],STATUS,[statuses[c]])
                for n in SPECS:tx.check(rules[n][1],expect="empty")
            with db.read() as r:assert findings(r)==expected and r.generation==generation+2
            native={"changed":delta,"findings":{n:len(want[n]) for n in SPECS},"veto_s":veto_s,"mismatches":0}
    assert clean(root)==head
    authored=exercise(db)
    return {"source_commit":head,"documents":len(docs),"held":len(held),"source_bytes":total_bytes,
            "source_s":source_s,"load_s":load_s,"verify_s":verify_s,"patterns":{n:len(v) for n,v in expected.items()},
            "mismatches":0,"native_checks":native,"authoring":authored}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--require-native",action="store_true")
    a=p.parse_args()
    with TemporaryDirectory() as tmp:
        with Store(Path(tmp)/"db") as db:result=run(db,a.root.resolve(),a.require_native)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("LURIA_SDK_RESULT "+json.dumps(result,sort_keys=True),flush=True)
