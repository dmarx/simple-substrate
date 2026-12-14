"""Pinned corpus inventory and explicit native query comparison."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import quote,unquote

from neo4j import GraphDatabase
from pyoxigraph import Store,NamedNode,Literal,Quad,DefaultGraph

# (source text, Cypher match/where, SPARQL body, position variables)
# The explicit native query strings intentionally remain reviewable.
CASES={
"current_account_on_superseded_claim":(
 "(s:SYNTHESIS {status: 'Current'})-[:integrates]->(c:CLAIM {status: 'Superseded'})",
 "MATCH (s:CorpusDoc {scheme:'SYNTHESIS',status:'Current'})-[:HELD {field:'integrates'}]->(c:CorpusDoc {scheme:'CLAIM',status:'Superseded'})",
 '?s ex:scheme "SYNTHESIS"; ex:status "Current"; rel:integrates ?c . ?c ex:scheme "CLAIM"; ex:status "Superseded" .',
 ("s","c")),
"current_account_on_superseded_account":(
 "(s:SYNTHESIS {status: 'Current'})-[:integrates]->(p:SYNTHESIS {status: 'Superseded'})",
 "MATCH (s:CorpusDoc {scheme:'SYNTHESIS',status:'Current'})-[:HELD {field:'integrates'}]->(p:CorpusDoc {scheme:'SYNTHESIS',status:'Superseded'})",
 '?s ex:scheme "SYNTHESIS"; ex:status "Current"; rel:integrates ?p . ?p ex:scheme "SYNTHESIS"; ex:status "Superseded" .',
 ("s","p")),
"inverted_premise":(
 "(c:CLAIM {status: 'Active'})-[:rests_on]->(p:CLAIM {status: 'Proposed'})",
 "MATCH (c:CorpusDoc {scheme:'CLAIM',status:'Active'})-[:HELD {field:'rests_on'}]->(p:CorpusDoc {scheme:'CLAIM',status:'Proposed'})",
 '?c ex:scheme "CLAIM"; ex:status "Active"; rel:rests_on ?p . ?p ex:scheme "CLAIM"; ex:status "Proposed" .',
 ("c","p")),
"inverted_ground":(
 "(c:CLAIM {status: 'Active'})-[:grounds]->(t:THEORY {status: 'Proposed'})",
 "MATCH (c:CorpusDoc {scheme:'CLAIM',status:'Active'})-[:HELD {field:'grounds'}]->(t:CorpusDoc {scheme:'THEORY',status:'Proposed'})",
 '?c ex:scheme "CLAIM"; ex:status "Active"; rel:grounds ?t . ?t ex:scheme "THEORY"; ex:status "Proposed" .',
 ("c","t")),
"answered_but_open":(
 "(q:QUESTION {status: 'Open'})<-[:answers]-(c:CLAIM {status: 'Active'})",
 "MATCH (q:CorpusDoc {scheme:'QUESTION',status:'Open'})<-[:HELD {field:'answers'}]-(c:CorpusDoc {scheme:'CLAIM',status:'Active'})",
 '?q ex:scheme "QUESTION"; ex:status "Open" . ?c ex:scheme "CLAIM"; ex:status "Active"; rel:answers ?q .',
 ("q","c")),
"answered_but_open_reading":(
 "(q:QUESTION {status: 'Open'})<-[:answers]-(t:THEORY {status: 'Active'})",
 "MATCH (q:CorpusDoc {scheme:'QUESTION',status:'Open'})<-[:HELD {field:'answers'}]-(t:CorpusDoc {scheme:'THEORY',status:'Active'})",
 '?q ex:scheme "QUESTION"; ex:status "Open" . ?t ex:scheme "THEORY"; ex:status "Active"; rel:answers ?q .',
 ("q","t")),
"read_but_unreached":(
 "(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unavailable'})",
 "MATCH (n:CorpusDoc {scheme:'NOTE',status:'Read'})-[:HELD {field:'paper'}]->(l:CorpusDoc {scheme:'LIT',status:'Unavailable'})",
 '?n ex:scheme "NOTE"; ex:status "Read"; rel:paper ?l . ?l ex:scheme "LIT"; ex:status "Unavailable" .',
 ("n","l")),
"read_but_unfetched":(
 "(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unfetched'})",
 "MATCH (n:CorpusDoc {scheme:'NOTE',status:'Read'})-[:HELD {field:'paper'}]->(l:CorpusDoc {scheme:'LIT',status:'Unfetched'})",
 '?n ex:scheme "NOTE"; ex:status "Read"; rel:paper ?l . ?l ex:scheme "LIT"; ex:status "Unfetched" .',
 ("n","l")),
"read_but_unreviewed":(
 "(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Deferred'})",
 "MATCH (n:CorpusDoc {scheme:'NOTE',status:'Read'})-[:HELD {field:'paper'}]->(l:CorpusDoc {scheme:'LIT',status:'Deferred'})",
 '?n ex:scheme "NOTE"; ex:status "Read"; rel:paper ?l . ?l ex:scheme "LIT"; ex:status "Deferred" .',
 ("n","l")),
"supersedes_claim":(
 "(c:CLAIM)-[:supersedes]->(p:CLAIM)",
 "MATCH (c:CorpusDoc {scheme:'CLAIM'})-[:HELD {field:'supersedes'}]->(p:CorpusDoc {scheme:'CLAIM'})",
 '?c ex:scheme "CLAIM"; rel:supersedes ?p . ?p ex:scheme "CLAIM" .',
 ("c","p")),
"argued_from":(
 "(c:CLAIM)<-[:concludes]-(g:ARG)-[:rests_on]->(p:CLAIM) WHERE NOT (g {status: 'Rejected'})",
 "MATCH (c:CorpusDoc {scheme:'CLAIM'})<-[:HELD {field:'concludes'}]-(g:CorpusDoc {scheme:'ARG'})-[:HELD {field:'rests_on'}]->(p:CorpusDoc {scheme:'CLAIM'}) WHERE g.status <> 'Rejected'",
 '?c ex:scheme "CLAIM" . ?g ex:scheme "ARG"; rel:concludes ?c; rel:rests_on ?p . ?p ex:scheme "CLAIM" . FILTER NOT EXISTS { ?g ex:status "Rejected" }',
 ("c","g","p")),
"argued_for":(
 "(c:CLAIM)<-[:concludes]-(g:ARG)",
 "MATCH (c:CorpusDoc {scheme:'CLAIM'})<-[:HELD {field:'concludes'}]-(g:CorpusDoc {scheme:'ARG'})",
 '?c ex:scheme "CLAIM" . ?g ex:scheme "ARG"; rel:concludes ?c .',
 ("c","g")),
"argued_for_undercut":(
 "(c:CLAIM)<-[:concludes]-(g:ARG)<-[:undercuts]-(u:CLAIM)",
 "MATCH (c:CorpusDoc {scheme:'CLAIM'})<-[:HELD {field:'concludes'}]-(g:CorpusDoc {scheme:'ARG'})<-[:HELD {field:'undercuts'}]-(u:CorpusDoc {scheme:'CLAIM'})",
 '?c ex:scheme "CLAIM" . ?g ex:scheme "ARG"; rel:concludes ?c . ?u ex:scheme "CLAIM"; rel:undercuts ?g .',
 ("c","g","u")),
}

EX="https://example.invalid/corpus/"
DOC=EX+"document/"
REL=EX+"relation/"


def digest(rows):
    return hashlib.sha256(json.dumps(sorted(rows),ensure_ascii=True,separators=(",",":")).encode()).hexdigest()


def source():
    from luria.config import current
    from luria import logic,pattern_rules
    from luria.facts import facts
    cfg=current()
    parsed={name:cfg.patterns[name].parsed for name in CASES}
    for name,(text,*_) in CASES.items():
        assert " ".join(cfg.patterns[name].match.split())==" ".join(text.split()),name
    start=perf_counter()
    found=facts(cfg,families={"schema","documents","values","graph"})
    fact_s=perf_counter()-start
    sets=defaultdict(set)
    for f in found:
        sets[f.predicate].add(f.args)
    start=perf_counter()
    derived=logic.derive("relations",found=found,extra=pattern_rules.program(parsed,nodes=True))
    logic_s=perf_counter()-start
    docs=dict(sets["doc"])
    statuses=dict(sets["status"])
    assert len(docs)==len(sets["doc"])==len(statuses)==len(sets["status"])
    held=derived["held"]
    relations={(s,f,t) for scheme,f,s,t in held if docs[s]==scheme and t in docs}
    assert len(relations)==len(held)
    grouped=defaultdict(dict)
    for name,key,i,code in derived.get("pattern_node",()):
        grouped[name,key][i]=code
    expected={name:set() for name in CASES}
    for (name,_),nodes in grouped.items():
        assert sorted(nodes)==list(range(len(CASES[name][3])))
        expected[name].add(tuple(nodes[i] for i in range(len(nodes))))
    # Measure degree in semantic projection, including isolated nodes.
    degree=Counter({code:0 for code in docs})
    for s,_,t in relations:
        degree[s]+=1
        degree[t]+=1
    ds=sorted(degree.values())
    inventory={"documents":len(docs),"semantic_held_edges":len(relations),
               "logical_elements":len(docs)+len(relations),
               "distinct_raw_edge_facts":len(sets["edge"]),
               "reference_value_facts":len(sets["ref_value"]),
               "field_value_facts":len(sets["value"]),
               "all_selected_source_facts":len(found),
               "schemes":dict(Counter(docs.values())),
               "relations":dict(Counter(f for _,f,_ in relations)),
               "degree":{"median":ds[len(ds)//2],"p95":ds[int((len(ds)-1)*.95)],
                         "max":ds[-1],"isolated":ds.count(0)},
               "projection_sha256":digest([(c,docs[c],statuses[c]) for c in docs])+":"+digest(relations)}
    return docs,statuses,relations,expected,inventory,{"source_facts_s":fact_s,"source_logic_s":logic_s}


def batches(rows,n=2000):
    for i in range(0,len(rows),n):
        yield rows[i:i+n]


def cypher(uri,docs,statuses,relations,*,after_load=None):
    with GraphDatabase.driver(uri,auth=None) as driver, driver.session(database="neo4j") as session:
        def run(q,**params):
            return session.run(q,**params).data()
        start=perf_counter()
        # Disposable dedicated service, delete only experiment-labeled nodes.
        run("MATCH (n:CorpusDoc) DETACH DELETE n")
        run("CREATE CONSTRAINT corpus_code IF NOT EXISTS FOR (n:CorpusDoc) REQUIRE n.code IS UNIQUE")
        run("CREATE INDEX corpus_scheme_status IF NOT EXISTS FOR (n:CorpusDoc) ON (n.scheme,n.status)")
        run("CALL db.awaitIndexes(120)")
        for batch in batches([{"code":c,"scheme":s,"status":statuses[c]} for c,s in sorted(docs.items())]):
            run("UNWIND $rows AS row CREATE (:CorpusDoc {code:row.code,scheme:row.scheme,status:row.status})",rows=batch)
        for batch in batches([{"s":s,"f":f,"t":t} for s,f,t in sorted(relations)]):
            result=run("UNWIND $rows AS row MATCH (s:CorpusDoc {code:row.s}),(t:CorpusDoc {code:row.t}) CREATE (s)-[:HELD {field:row.f}]->(t) RETURN count(*) AS n",rows=batch)
            assert result[0]["n"]==len(batch)
        load_s=perf_counter()-start
        assert run("MATCH (n:CorpusDoc) RETURN count(n) AS n")[0]["n"]==len(docs)
        assert run("MATCH (:CorpusDoc)-[r:HELD]->(:CorpusDoc) RETURN count(r) AS n")[0]["n"]==len(relations)
        if after_load is not None:
            return after_load(session)
        result,timings={},{}
        for name,(_,body,_,variables) in CASES.items():
            start=perf_counter()
            rows=run(body+" RETURN DISTINCT "+", ".join(f"{v}.code AS {v}" for v in variables))
            result[name]={tuple(r[v] for v in variables) for r in rows}
            timings[name]=perf_counter()-start
        return result,{"load_s":load_s,"query_s":timings}


def rdf(docs,statuses,relations,*,after_load=None):
    def node(c):return NamedNode(DOC+quote(c,safe=""))
    def quad(s,p,o):return Quad(s,p,o,DefaultGraph())
    store=Store()
    start=perf_counter()
    def quads():
        for c,s in sorted(docs.items()):
            yield quad(node(c),NamedNode(EX+"scheme"),Literal(s))
            yield quad(node(c),NamedNode(EX+"status"),Literal(statuses[c]))
        for s,f,t in sorted(relations):
            yield quad(node(s),NamedNode(REL+quote(f,safe="")),node(t))
    store.bulk_extend(quads())
    load_s=perf_counter()-start
    assert len(store)==2*len(docs)+len(relations)
    if after_load is not None:
        return after_load(store)
    result,timings={},{}
    for name,(_,_,body,variables) in CASES.items():
        q=f"PREFIX ex: <{EX}> PREFIX rel: <{REL}> SELECT DISTINCT "+" ".join("?"+v for v in variables)+" WHERE { "+body+" }"
        start=perf_counter()
        result[name]={tuple(unquote(row[v].value.removeprefix(DOC)) for v in variables) for row in store.query(q)}
        timings[name]=perf_counter()-start
    return result,{"load_s":load_s,"quads":len(store),"query_s":timings}


def main(uri):
    docs,statuses,relations,expected,inventory,timing=source()
    neo,neo_t=cypher(uri,docs,statuses,relations)
    ox,ox_t=rdf(docs,statuses,relations)
    cases={}
    for name in CASES:
        want=expected[name]
        assert neo[name]==want,(name,"cypher",list(neo[name]-want)[:10],list(want-neo[name])[:10])
        assert ox[name]==want,(name,"sparql",list(ox[name]-want)[:10],list(want-ox[name])[:10])
        cases[name]={"matches":len(want),"witness_arity":len(CASES[name][3]),"sha256":digest(want)}
    return {"inventory":inventory,"cases":cases,"mismatches":0,"source":timing,"cypher":neo_t,"sparql":ox_t,
            "scope":"pinned semantic held projection; source clingo oracle; thirteen set-valued fixed path patterns; not lossless import or closure parity"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uri",required=True)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    result=main(a.uri)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("NUCLEATION_RESULT "+json.dumps(result,sort_keys=True),flush=True)
