"""Status-only counterfactuals over a frozen actual inquiry corpus.

All nine source constraint patterns; no authored source files are changed.
Native Cypher candidate transaction enforcement, committed SPARQL advisory
comparison, and original clingo pattern evaluation over modified facts.
"""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
from time import perf_counter
from urllib.parse import quote, unquote

from pyoxigraph import NamedNode, Literal, Quad, DefaultGraph
from probe import CASES, EX, DOC, REL, source, cypher, rdf, digest


@dataclass(frozen=True)
class Spec:
    name:str
    source_scheme:str
    source_status:str
    field:str
    target_scheme:str
    target_status:str
    reverse:bool=False


SPECS=(
    Spec("current_account_on_superseded_claim","SYNTHESIS","Current","integrates","CLAIM","Superseded"),
    Spec("current_account_on_superseded_account","SYNTHESIS","Current","integrates","SYNTHESIS","Superseded"),
    Spec("inverted_premise","CLAIM","Active","rests_on","CLAIM","Proposed"),
    Spec("inverted_ground","CLAIM","Active","grounds","THEORY","Proposed"),
    Spec("answered_but_open","CLAIM","Active","answers","QUESTION","Open",True),
    Spec("answered_but_open_reading","THEORY","Active","answers","QUESTION","Open",True),
    Spec("read_but_unreached","NOTE","Read","paper","LIT","Unavailable"),
    Spec("read_but_unfetched","NOTE","Read","paper","LIT","Unfetched"),
    Spec("read_but_unreviewed","NOTE","Read","paper","LIT","Deferred"),
)
NAMES=tuple(s.name for s in SPECS)


def python_oracle(docs,statuses,edges):
    """Independent direct fixed-pattern match, not an invalidation oracle."""
    found={name:set() for name in NAMES}
    by_field=defaultdict(list)
    for a,f,b in edges:
        by_field[f].append((a,b))
    for rule in SPECS:
        for a,b in by_field[rule.field]:
            if ((docs[a],statuses[a])==(rule.source_scheme,rule.source_status)
                and (docs[b],statuses[b])==(rule.target_scheme,rule.target_status)):
                found[rule.name].add((b,a) if rule.reverse else (a,b))
    return found


def cases(docs,statuses,edges):
    """Deterministically select existing edges: fewest status edits, then
    highest combined degree of the changed subjects, then lexical order.
    Do not claim these hypothetical transitions are authorized Luria edits.
    """
    degree=Counter()
    for a,_,b in edges:
        degree.update((a,b))
    result=[]
    for rule in SPECS:
        choices=[]
        for a,f,b in edges:
            if f!=rule.field or docs[a]!=rule.source_scheme or docs[b]!=rule.target_scheme:
                continue
            if a==b and rule.source_status!=rule.target_status:
                continue
            delta={x:y for x,y in ((a,rule.source_status),(b,rule.target_status)) if statuses[x]!=y}
            if not delta:
                raise AssertionError("baseline should conform")
            choices.append((len(delta),-sum(degree[x] for x in delta),a,b,delta))
        assert choices,("no actual matching topology",rule.name)
        _,_,a,b,delta=min(choices,key=lambda x:x[:4])
        result.append((rule.name,delta,(b,a) if rule.reverse else (a,b)))
    return result


def clingo_oracle(docs,relations):
    from luria.config import current
    from luria.facts import Fact,facts
    from luria import logic,pattern_rules
    cfg=current()
    original=facts(cfg,families={"schema","documents","values","graph"})
    extra=pattern_rules.program({name:cfg.patterns[name].parsed for name in NAMES},nodes=True)
    def evaluate(delta):
        # This is an explicit hypothetical status-fact substitution. Other
        # families and all semantic relationship witnesses must stay fixed.
        changed=[Fact("status",(f.args[0],delta[f.args[0]]))
                 if f.predicate=="status" and f.args[0] in delta else f for f in original]
        start=perf_counter()
        derived=logic.derive("relations",found=changed,extra=extra)
        elapsed=perf_counter()-start
        held={(s,f,t) for scheme,f,s,t in derived["held"] if docs[s]==scheme and t in docs}
        assert held==relations,"status change unexpectedly changes held topology"
        grouped=defaultdict(dict)
        for name,key,i,code in derived.get("pattern_node",()):
            grouped[name,key][i]=code
        out={name:set() for name in NAMES}
        for (name,_),nodes in grouped.items():
            assert set(nodes)=={0,1}
            out[name].add((nodes[0],nodes[1]))
        return out,elapsed
    return evaluate


def replace_findings(baseline,changed,local):
    # Keep unaffected witnesses; never infer affected roots from output alone.
    return {name:{row for row in baseline[name] if changed.isdisjoint(row)}|local[name]
            for name in NAMES}


def cy_find(tx,changed=None):
    found={}
    for name in NAMES:
        _,body,_,variables=CASES[name]
        suffix=" RETURN DISTINCT "+", ".join(f"{v}.code AS {v}" for v in variables)
        if changed is None:
            rows=tx.run(body+suffix).data()
        else:
            rows=[]
            # Both endpoint positions are covered independently, including
            # formerly empty results. The code constraint is indexed.
            for v in variables:
                pattern=f"({v}:CorpusDoc {{"
                assert body.count(pattern)==1
                anchored=body.replace(pattern,pattern+"code: root,")
                rows.extend(tx.run("UNWIND $codes AS root "+anchored+suffix,codes=sorted(changed)).data())
        found[name]={tuple(row[v] for v in variables) for row in rows}
    return found


def rdf_find(store,changed=None):
    found={}
    for name in NAMES:
        _,_,body,variables=CASES[name]
        prefix=f"PREFIX ex: <{EX}> PREFIX rel: <{REL}> SELECT DISTINCT "+" ".join("?"+v for v in variables)+" WHERE { "
        if changed is None:
            queries=[prefix+body+" }"]
        else:
            values=" ".join(str(NamedNode(DOC+quote(c,safe=""))) for c in sorted(changed))
            queries=[prefix+f"VALUES ?{v} {{ {values} }} "+body+" }" for v in variables]
        found[name]={tuple(unquote(row[v].value.removeprefix(DOC)) for v in variables)
                     for q in queries for row in store.query(q)}
    return found


def snapshot(session):
    with session.begin_transaction() as tx:
        result=cy_find(tx)
        tx.commit()
    return result


def cy_status(session,codes):
    return {r["code"]:r["status"] for r in session.run(
        "MATCH (n:CorpusDoc) WHERE n.code IN $codes RETURN n.code AS code,n.status AS status",
        codes=sorted(codes)).data()}


def cy_transition(session,baseline,delta,expected,*,strict):
    with session.begin_transaction() as tx:
        start=perf_counter()
        records=tx.run("UNWIND $rows AS row MATCH (n:CorpusDoc {code:row.code}) "
                       "SET n.status=row.status RETURN count(n) AS n",
                       rows=[{"code":c,"status":s} for c,s in sorted(delta.items())]).data()
        assert records==[{"n":len(delta)}]
        stage_s=perf_counter()-start
        start=perf_counter()
        local=cy_find(tx,set(delta))
        candidate=replace_findings(baseline,set(delta),local)
        local_s=perf_counter()-start
        start=perf_counter()
        full=cy_find(tx)
        full_s=perf_counter()-start
        assert candidate==full==expected
        accept=not strict or not any(candidate.values())
        start=perf_counter()
        if accept:
            tx.commit()
        else:
            tx.rollback()
        finish_s=perf_counter()-start
    return {"accepted":accept,"stage_s":stage_s,"local_s":local_s,
            "full_s":full_s,"commit_or_rollback_s":finish_s,
            "witnesses":sum(map(len,candidate.values()))}


def rdf_transition(store,baseline,delta,expected):
    # Single atomic SPARQL Update, committed state only. Not a candidate veto.
    rows=" ".join(f"({NamedNode(DOC+quote(c,safe=''))} {Literal(s)})" for c,s in sorted(delta.items()))
    status=NamedNode(EX+"status")
    start=perf_counter()
    store.update(f"DELETE {{ ?n {status} ?old }} INSERT {{ ?n {status} ?new }} "
                 f"WHERE {{ VALUES (?n ?new) {{ {rows} }} ?n {status} ?old }}")
    mutation_s=perf_counter()-start
    start=perf_counter()
    local=rdf_find(store,set(delta))
    candidate=replace_findings(baseline,set(delta),local)
    local_s=perf_counter()-start
    start=perf_counter()
    full=rdf_find(store)
    full_s=perf_counter()-start
    assert candidate==full==expected
    for c,s in delta.items():
        values={q.object for q in store.quads_for_pattern(NamedNode(DOC+quote(c,safe="")),status,None,DefaultGraph())}
        assert values=={Literal(s)}
    return {"mutation_s":mutation_s,"local_s":local_s,"full_s":full_s,
            "witnesses":sum(map(len,candidate.values()))}


def run(uri):
    docs,statuses,relations,baseline,inventory,_=source()
    baseline={name:baseline[name] for name in NAMES}
    assert not any(baseline.values())
    assert baseline==python_oracle(docs,statuses,relations)
    eval_clingo=clingo_oracle(docs,relations)
    plans=[]
    for name,delta,witness in cases(docs,statuses,relations):
        original={c:statuses[c] for c in delta}
        expected,source_s=eval_clingo(delta)
        assert expected==python_oracle(docs,statuses|delta,relations)
        assert witness in expected[name]
        plans.append((name,delta,original,expected,source_s))
    # Also use a genuine multi-rule candidate with disjoint status changes.
    compound={}
    chosen=[]
    for name,delta,_,_,_ in plans:
        if set(compound).isdisjoint(delta):
            compound.update(delta);chosen.append(name)
    assert len(chosen)>1
    expected,source_s=eval_clingo(compound)
    assert expected==python_oracle(docs,statuses|compound,relations)
    assert sum(bool(v) for v in expected.values())>1
    plans.append(("compound",compound,{c:statuses[c] for c in compound},expected,source_s))

    def neo(session):
        assert snapshot(session)==baseline
        results={}
        for name,delta,original,expected,_ in plans:
            rejected=cy_transition(session,baseline,delta,expected,strict=True)
            assert not rejected["accepted"]
            assert cy_status(session,delta)==original and snapshot(session)==baseline
            advisory=cy_transition(session,baseline,delta,expected,strict=False)
            assert advisory["accepted"]
            assert cy_status(session,delta)==delta and snapshot(session)==expected
            repaired=cy_transition(session,expected,original,baseline,strict=True)
            assert repaired["accepted"]
            assert cy_status(session,delta)==original and snapshot(session)==baseline
            results[name]={"rejected":rejected,"advisory":advisory,"repaired":repaired}
            print("CORPUS_CYPHER "+json.dumps({"case":name,**results[name]},sort_keys=True),flush=True)
        return results

    def ox(store):
        assert rdf_find(store)==baseline
        results={}
        for name,delta,original,expected,_ in plans:
            advisory=rdf_transition(store,baseline,delta,expected)
            repaired=rdf_transition(store,expected,original,baseline)
            results[name]={"advisory":advisory,"repaired":repaired}
            print("CORPUS_SPARQL "+json.dumps({"case":name,**results[name]},sort_keys=True),flush=True)
        return results

    neo_results=cypher(uri,docs,statuses,relations,after_load=neo)
    ox_results=rdf(docs,statuses,relations,after_load=ox)
    samples=[]
    for name,delta,original,expected,source_s in plans:
        samples.append({"case":name,"changed_subjects":len(delta),
                        "affected_rules":sum(bool(v) for v in expected.values()),
                        "findings":{n:len(v) for n,v in expected.items()},
                        "witness_digests":{n:digest(v) for n,v in expected.items()},
                        "status_delta_digest":digest([(c,original[c],delta[c]) for c in delta]),
                        "source_clingo_s":source_s,"cypher":neo_results[name],"sparql":ox_results[name]})
    return {"inventory":inventory,"samples":samples,"strict_rejections":len(samples),
            "strict_repairs":len(samples),"advisory_commits_per_engine":len(samples),
            "mismatches":0,
            "scope":"status-only counterfactuals on actual semantic held projection; single-writer; local endpoint anchors for nine fixed two-node patterns; no generalized invalidator, native SHACL or concurrency claim"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--uri",required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=run(args.uri)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("CORPUS_MUTATION_RESULT "+json.dumps(result,sort_keys=True),flush=True)
