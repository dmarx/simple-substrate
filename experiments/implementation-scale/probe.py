"""Measure the actual native substrate, including its history and material."""
import argparse
import json
import resource
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import UUID

from pyoxigraph import Literal
from simple_substrate import Store, Selection, Interval, NS, entity_iri

EX="urn:implementation-probe:"
STATUS=EX+"status"
SCHEME=EX+"scheme"
SUPPORT=EX+"supports"
ROLE=EX+"material"
PREFIX=f"PREFIX ss: <{NS}> PREFIX ex: <{EX}> "
DOMAIN='?c ex:scheme "claim" ; ex:status "active" . '
QUALIFY='?a a ss:Assertion ; ss:source ?c ; ss:predicate ex:supports ; ss:target ?e . ?e ex:status "active" . '


def stable(i):
    return UUID(int=i)


def claim(i):return stable(1+i)
def evidence(i):return stable(1_000_000_000+i)
def link(i):return stable(2_000_000_000+i)


def emit(tag,value):
    print(tag+" "+json.dumps(value,sort_keys=True),flush=True)


def timed(fn,*args):
    tick=perf_counter()
    result=fn(*args)
    return result,perf_counter()-tick


def blocks(n,batch):
    for i in range(0,n,batch):yield range(i,min(i+batch,n))


def load_graph(db,c,e,batch):
    phases={}
    for label,count,fn in (("claim",c,claim),("evidence",e,evidence)):
        start=perf_counter()
        times=[]
        for group in blocks(count,batch):
            tick=perf_counter()
            with db.transaction(message=f"load {label}") as t:
                for i in group:
                    id=t.create(id=fn(i))
                    t.set_values(id,SCHEME,[label])
                    t.set_values(id,STATUS,["active"])
            times.append(perf_counter()-tick)
        phases[label]={"seconds":perf_counter()-start,"transactions":len(times),
                       "median_batch_s":median(times),"max_batch_s":max(times)}
        emit("IMPLEMENTATION_LOAD",{label:phases[label]})
    start=perf_counter()
    times=[]
    for group in blocks(c+e,batch):
        tick=perf_counter()
        with db.transaction(message="load support assertions") as t:
            for i in group:
                if i<c:ci,ei=i,i%e
                else:ci,ei=i-c,(i-c+1)%e
                t.connect(claim(ci),SUPPORT,evidence(ei),id=link(i))
        times.append(perf_counter()-tick)
    phases["assertions"]={"seconds":perf_counter()-start,"transactions":len(times),
                          "median_batch_s":median(times),"max_batch_s":max(times)}
    emit("IMPLEMENTATION_LOAD",{"assertions":phases["assertions"]})
    return phases


def load_material(db):
    start=perf_counter()
    docs=[]
    texts=[]
    for group in blocks(100,10):
        with db.transaction(message="introduce attributed material") as t:
            for i in group:
                text=[f"Passage {i}:{j} — evidence 😀. " for j in range(10)]
                fragments=[t.introduce(s,"Synthetic author",source=f"urn:source:{i}:{j}") for j,s in enumerate(text)]
                address=t.compose(fragments)
                ref=t.attach(link(i),ROLE,Selection(address,(Interval(1,9),Interval(12,19))))
                docs.append((address,ref))
                texts.append("".join(text))
    load_s=perf_counter()-start
    with db.read() as r:
        baseline=r.generation
    start=perf_counter()
    revised=[]
    for group in blocks(len(docs),10):
        with db.transaction(message="revise attributed material") as t:
            for i in group:
                address,_=docs[i]
                fragment=t.introduce("New passage. ","Second author")
                new=t.replace(address,0,0,[fragment])
                ref=t.attach(link(i),ROLE,new)
                revised.append((new,ref))
    edit_s=perf_counter()-start
    start=perf_counter()
    with db.read() as r:
        for i,((address,pin),(new,ref)) in enumerate(zip(docs,revised)):
            assert r.resolve(address).text==texts[i]
            result=r.material(pin)
            assert result.text==texts[i][1:9]+texts[i][12:19]
            assert sum(len(s.output) for s in result.spans)==15
            assert r.material(ref).text=="New passage. "+texts[i]
            assert r.composition(new).placements[1:]==r.composition(address).placements
    render_s=perf_counter()-start
    start=perf_counter()
    with db.read(at=baseline) as r:
        for i,(address,pin) in enumerate(docs):
            assert r.current(address.composition).address==address
            assert r.material(pin).text==texts[i][1:9]+texts[i][12:19]
    historical_s=perf_counter()-start
    stats={"initial_fragments":1000,"documents":100,"new_fragments":100,
           "load_s":load_s,"edit_s":edit_s,"current_verify_s":render_s,"historical_verify_s":historical_s}
    emit("IMPLEMENTATION_MATERIAL",stats)
    return stats,docs[-1],revised[-1],texts[-1]


def full(view):
    return {row["c"] for row in view.query(PREFIX+"SELECT DISTINCT ?c WHERE { "+DOMAIN+"MINUS { "+QUALIFY+" } }")}


def local(view,roots):
    if not roots:return set()
    values="VALUES ?c { "+" ".join(sorted(map(str,roots)))+" } "
    return {row["c"] for row in view.query(PREFIX+"SELECT DISTINCT ?c WHERE { "+values+DOMAIN+
                                            "MINUS { "+values+QUALIFY+" } }")}


def affected(view,id):
    return {row["c"] for row in view.query(PREFIX+
        "SELECT DISTINCT ?c WHERE { ?a a ss:Assertion ; ss:source ?c ; ss:predicate ex:supports ; ss:target "+
        str(entity_iri(id))+" . }")}


def count(view,body):
    rows=view.query(PREFIX+"SELECT (COUNT(*) AS ?n) WHERE { "+body+" }")
    return int(rows[0]["n"].value)


def run(path,c,e,batch,edits):
    assert c>e>=100 and c>=100 and edits>0 and edits%2==0
    with Store(path) as db:
        phases=load_graph(db,c,e,batch)
        material,last,revised,text=load_material(db)
        with db.read() as r:
            start_gen=r.generation
            assert count(r,"?s a ss:Object .")==c+e
            assert count(r,"?s a ss:Assertion .")==c+e
            assert not full(r)
        samples=[]
        for i in range(edits):
            j=(i//2)%e
            active=bool(i%2)
            id=evidence(j)
            # Main incoming links plus the single redundant support from
            # the previous evidence bucket (wrap-around).
            roots={entity_iri(claim(k)) for k in range(j,c,e)}|{entity_iri(claim((j-1)%e))}
            expected=set() if active else {entity_iri(claim(k)) for k in range(j+e,c,e)}
            with db.read() as r:
                before=r.generation
                discovered,discovery_s=timed(affected,r,id)
                assert discovered==roots
            tick=perf_counter()
            with db.transaction(actor="Benchmark",expected_generation=before) as t:
                t.set_values(id,STATUS,["active" if active else "inactive"])
            mutation_s=perf_counter()-tick
            with db.read() as r:
                if i%2:
                    fresh,full_s=timed(full,r)
                    limited,local_s=timed(local,r,roots)
                else:
                    limited,local_s=timed(local,r,roots)
                    fresh,full_s=timed(full,r)
                assert fresh==expected and limited==expected&roots
                assert r.generation==before+1
                delta=r.changes(r.generation)
                assert len(delta.added)==len(delta.removed)==1
            tick=perf_counter()
            with db.read(at=before) as r:
                assert r.values(id,STATUS)==frozenset([Literal("inactive" if active else "active")])
            history_s=perf_counter()-tick
            sample={"edit":i,"affected":len(roots),"findings":len(expected),
                    "discovery_s":discovery_s,"mutation_s":mutation_s,"full_s":full_s,
                    "local_s":local_s,"historical_read_s":history_s}
            samples.append(sample)
            emit("IMPLEMENTATION_EDIT",sample)
        with db.read() as r:
            generation=r.generation
            current=count(r,"?s ?p ?o .")
            named=count(r,"GRAPH ?g { ?s ?p ?o . }")
            graphs=count(r,"{ SELECT DISTINCT ?g WHERE { GRAPH ?g { ?s ?p ?o } } }")
        _,flush_s=timed(db.flush)
    tick=perf_counter()
    with Store(path) as db:
        with db.read() as r:
            assert r.generation==generation and not full(r)
            assert r.material(last[1]).text==text[1:9]+text[12:19]
            assert r.material(revised[1]).text=="New passage. "+text
    reopen_s=perf_counter()-tick
    physical=sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return {"status":"completed","graph_objects":c+e,"assertions":c+e,
            "logical_graph_elements":2*(c+e),"batch":batch,"load":phases,
            "material":material,"edits":samples,"generation":generation,
            "before_edits_generation":start_gen,"current_triples":current,
            "named_quads":named,"nonempty_named_graphs":graphs,"disk_bytes":physical,
            "flush_s":flush_s,"reopen_and_verify_s":reopen_s,
            "peak_python_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "median":{k:median(s[k] for s in samples) for k in
                      ("discovery_s","mutation_s","full_s","local_s","historical_read_s")},
            "mismatches":0}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claims",type=int,default=40000)
    p.add_argument("--evidence",type=int,default=10000)
    p.add_argument("--batch",type=int,default=1000)
    p.add_argument("--edits",type=int,default=20)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with TemporaryDirectory() as tmp:
        result=run(Path(tmp)/"db",args.claims,args.evidence,args.batch,args.edits)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    emit("IMPLEMENTATION_RESULT",result)
