"""Embedded RDF comparison. No production transaction or incremental API.

Single writer, known existential shape, explicit mutation dependency contract.
Full SPARQL is checked after every change; full SHACL at checkpoints.
"""
import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from pyoxigraph import Store, NamedNode, Literal, Quad, DefaultGraph
from pyshacl import validate
from rdflib import Graph, RDF, URIRef
from rdflib.namespace import SH

EX = "https://example.invalid/substrate/"
TYPE = NamedNode(str(RDF.type))
ACTIVE = NamedNode(EX+"active")
SUPPORTS = NamedNode(EX+"supports")
CLAIM = NamedNode(EX+"Claim")
ACTIVE_CLAIM = NamedNode(EX+"ActiveClaim")
EVIDENCE = NamedNode(EX+"Evidence")
TRUE, FALSE = Literal(True), Literal(False)
SHAPE = Path(__file__).with_name("claim-shape.ttl")
PREFIX = f"PREFIX ex: <{EX}> PREFIX rdf: <{RDF}>\n"
RULE = """
    ?c rdf:type ex:ActiveClaim .
    FILTER NOT EXISTS {
        ?c ex:supports ?e .
        ?e rdf:type ex:Evidence ; ex:active true .
    }
"""
FULL = PREFIX + "SELECT DISTINCT ?c WHERE {" + RULE + "}"


def iri(id):
    return NamedNode(EX+"object/"+id)


def quad(s,p,o):
    return Quad(s,p,o,DefaultGraph())


def workload(claims,evidence):
    if claims < evidence or evidence < 2:
        raise ValueError("require claims >= evidence >= 2")
    for i in range(claims):
        c=iri(f"c{i}")
        yield quad(c,TYPE,CLAIM)
        yield quad(c,TYPE,ACTIVE_CLAIM)
        yield quad(c,ACTIVE,TRUE)
        yield quad(c,SUPPORTS,iri(f"e{i%evidence}"))
    for i in range(evidence):
        e=iri(f"e{i}")
        yield quad(e,TYPE,EVIDENCE)
        yield quad(e,ACTIVE,TRUE)
        yield quad(iri(f"c{i}"),SUPPORTS,iri(f"e{(i+1)%evidence}"))


def results(store,query):
    return frozenset(row["c"].value for row in store.query(query))


def full(store):
    return results(store,FULL)


def local(store,subjects):
    if not subjects:
        return frozenset()
    values=" ".join(str(NamedNode(s)) for s in sorted(subjects))
    return results(store,PREFIX+"SELECT DISTINCT ?c WHERE { VALUES ?c { "+values+" } "+RULE+" }")


def shacl(store,subjects=None):
    if subjects is not None and not subjects:
        return frozenset()
    shapes=Graph().parse(SHAPE,format="turtle")
    # Use direct Oxigraph backing; no whole graph RDFLib conversion.
    if subjects is not None:
        # Restrict ONLY top-level targets, not nested evidence evaluation.
        # Both focus-only and explicit shape + focus failed the counterexample.
        # The fixture has exactly one target class and no entailment.
        root=URIRef(EX+"ActiveClaimShape")
        targets=sorted(s for s in subjects
                       if quad(NamedNode(s),TYPE,ACTIVE_CLAIM) in store)
        if not targets:
            return frozenset()
        shapes.remove((root,SH.targetClass,None))
        for target in targets:
            shapes.add((root,SH.targetNode,URIRef(target)))
    conforms,report,_=validate(store,shacl_graph=shapes,inference="none")
    if not isinstance(report,Graph):
        raise AssertionError(str(report))
    findings=set()
    for row in report.subjects(RDF.type,SH.ValidationResult):
        assert report.value(row,SH.sourceConstraintComponent)==SH.QualifiedMinCountConstraintComponent
        assert str(report.value(row,SH.sourceShape))==EX+"SupportShape"
        findings.add(str(report.value(row,SH.focusNode)))
    assert conforms == (not findings)
    return frozenset(findings)


def affected(store,e):
    return frozenset(q.subject.value for q in store.quads_for_pattern(None,SUPPORTS,e,DefaultGraph()))


def toggle(store,e,active):
    # One atomic SPARQL Update; pre/post checks are single-writer only.
    store.update(f"DELETE {{ {e} {ACTIVE} ?old }} INSERT {{ {e} {ACTIVE} {Literal(active)} }} WHERE {{ {e} {ACTIVE} ?old }}")
    assert set(q.object for q in store.quads_for_pattern(e,ACTIVE,None,DefaultGraph()))=={Literal(active)}


def verify(store,baseline,subjects):
    # Separate timings; order is fixed, not a paired randomized benchmark.
    start=perf_counter()
    found=local(store,subjects)
    local_s=perf_counter()-start
    candidate=(baseline-subjects)|found
    start=perf_counter()
    fresh=full(store)
    full_s=perf_counter()-start
    assert candidate==fresh
    start=perf_counter()
    focused=shacl(store,subjects)
    focused_s=perf_counter()-start
    assert focused==found,(focused,found,subjects)
    return candidate,{"affected":len(subjects),"findings":len(fresh),"local_s":local_s,
                      "full_s":full_s,"focused_shacl_s":focused_s}


def run(claims,evidence,edits,*,disk=False,full_shacl=True):
    if edits<2 or edits%2:
        raise ValueError("edits must be positive and even")
    with TemporaryDirectory() as tmp:
        store=Store(str(Path(tmp)/"store")) if disk else Store()
        start=perf_counter()
        store.bulk_extend(workload(claims,evidence))
        load_s=perf_counter()-start
        graph_quads=len(store)
        assert graph_quads==4*claims+3*evidence
        baseline=full(store)
        assert not baseline
        checkpoints=[]
        def checkpoint(label,expected):
            if not full_shacl:
                return
            print(f"FULL_SHACL_START {label}",flush=True)
            start=perf_counter()
            actual=shacl(store)
            print(f"FULL_SHACL_END {label} {perf_counter()-start:.6f}",flush=True)
            checkpoints.append({"label":label,"seconds":perf_counter()-start,"findings":len(actual)})
            assert actual==expected
        checkpoint("initial",baseline)
        samples=[]
        for i in range(edits//2):
            e=iri(f"e{i%evidence}")
            for active in (False,True):
                start=perf_counter()
                subjects=affected(store,e)
                toggle(store,e,active)
                subjects |= affected(store,e)
                mutation_s=perf_counter()-start
                baseline,row=verify(store,baseline,subjects)
                samples.append({"mutation_s":mutation_s,**row})
                print("RDF_EDIT "+json.dumps(samples[-1],sort_keys=True),flush=True)
                if i==0 and not active:
                    checkpoint("nonempty",baseline)
        checkpoint("final",baseline)
        assert not baseline
        store.flush()
        raw_quads=len(store)
        del store
        if disk:
            reopened=Store(str(Path(tmp)/"store"))
            assert full(reopened)==baseline
            del reopened
            disk_bytes=sum(p.stat().st_size for p in Path(tmp).rglob("*") if p.is_file())
        else:
            disk_bytes=None
        return {"nodes":claims+evidence,"edges":claims+evidence,"encoded_quads":graph_quads,
                "post_validation_quads":raw_quads,"disk":disk,"disk_bytes":disk_bytes,"load_s":load_s,
                "edits":edits,"samples":samples,"full_shacl_checkpoints":checkpoints,
                "full_shacl_enabled":full_shacl,
                "median":{k:median(s[k] for s in samples) for k in samples[0]},
                "mismatches":0,"scope":"single writer, one existential rule; local/full/focused fixed order; full SHACL checkpoints only if enabled; no transactional enforcement"}


def full_shape_probe(claims,evidence,*,disk):
    """Independent full-shape scale checkpoint, externally time-budgeted.

    The fixture is nonconforming (one evidence toggle). Expected results
    are fresh native SPARQL. The shell records a timeout as such, never
    invents a conformance result. The deadline includes setup.
    """
    with TemporaryDirectory() as tmp:
        store=Store(str(Path(tmp)/"store")) if disk else Store()
        tick=perf_counter()
        store.bulk_extend(workload(claims,evidence))
        toggle(store,iri("e0"),False)
        expected=full(store)
        assert expected
        quads=len(store)
        setup_s=perf_counter()-tick
        print("FULL_SHACL_START "+json.dumps({"quads":quads,"setup_s":setup_s,
                                            "expected_findings":len(expected)}),flush=True)
        tick=perf_counter()
        actual=shacl(store)
        seconds=perf_counter()-tick
        assert actual==expected
        return {"status":"completed","nodes":claims+evidence,"edges":claims+evidence,
                "quads":quads,"setup_s":setup_s,"validation_s":seconds,
                "findings":len(actual),"mismatches":0}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claims",type=int,default=40000)
    p.add_argument("--evidence",type=int,default=10000)
    p.add_argument("--edits",type=int,default=20)
    p.add_argument("--disk",action="store_true")
    p.add_argument("--skip-full-shacl",action="store_true")
    p.add_argument("--full-shacl-only",action="store_true")
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.full_shacl_only and a.skip_full_shacl:
        p.error("incompatible SHACL options")
    result=full_shape_probe(a.claims,a.evidence,disk=a.disk) if a.full_shacl_only else run(
        a.claims,a.evidence,a.edits,disk=a.disk,full_shacl=not a.skip_full_shacl)
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("OXIGRAPH_RESULT "+json.dumps(result,sort_keys=True),flush=True)
