"""Native committed-state graph comparison. No Salsa, SHACL or cached query results."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from neo4j import GraphDatabase
from pyoxigraph import Store, NamedNode, Literal, Quad, DefaultGraph

EX="https://example.invalid/substrate/"
TYPE=NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
ACTIVE=NamedNode(EX+"active")
CLAIM=NamedNode(EX+"Claim")
ACTIVE_CLAIM=NamedNode(EX+"ActiveClaim")
EVIDENCE=NamedNode(EX+"Evidence")
SUPPORTS=NamedNode(EX+"supports")
TRUE=Literal(True)
PREFIX="PREFIX ex: <"+EX+"> PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> "
DOMAIN="?c rdf:type ex:ActiveClaim ."
SUPPORT="?c ex:supports ?e . ?e rdf:type ex:Evidence ; ex:active true ."
NOT_EXISTS=DOMAIN+" FILTER NOT EXISTS { "+SUPPORT+" }"
MINUS=DOMAIN+" MINUS { "+SUPPORT+" }"
CYPHER_BODY="""MATCH (c:NativeProbe:Claim)
WHERE c.active = true AND NOT EXISTS {
    MATCH (c)-[:SUPPORTS]->(e:NativeProbe:Evidence)
    WHERE e.active = true
}
RETURN c.id AS id"""
CYPHER_LOCAL="""UNWIND $subjects AS subject
MATCH (c:NativeProbe:Claim {id:subject})
WHERE c.active = true AND NOT EXISTS {
    MATCH (c)-[:SUPPORTS]->(e:NativeProbe:Evidence)
    WHERE e.active = true
}
RETURN DISTINCT c.id AS id"""


def timed(fn,*args):
    tick=perf_counter()
    result=fn(*args)
    return result,perf_counter()-tick


class Fixture:
    def __init__(self,claims,evidence):
        assert claims>evidence>=2
        self.claims={f"c{i}" for i in range(claims)}
        self.evidence={f"e{i}" for i in range(evidence)}
        self.links={(f"c{i}",f"e{i%evidence}") for i in range(claims)}
        self.links.update((f"c{i}",f"e{(i+1)%evidence}") for i in range(evidence))
        self.support=defaultdict(set)
        self.incoming=defaultdict(set)
        self.active_claims=set(self.claims)
        self.active_evidence=set(self.evidence)
        for c,e in self.links:
            self.support[c].add(e)
            self.incoming[e].add(c)
        assert len(self.links)==claims+evidence

    def toggle(self,e,active):
        if active:self.active_evidence.add(e)
        else:self.active_evidence.remove(e)

    def expected(self):
        return {c for c in self.active_claims if not self.support[c]&self.active_evidence}

    def counts(self):
        return {"nodes":len(self.claims)+len(self.evidence),"edges":len(self.links)}


def node(id):return NamedNode(EX+"object/"+id)
def quad(s,p,o):return Quad(s,p,o,DefaultGraph())


class Ox:
    def __init__(self,path=None):
        self.path=path
        self.store=Store(str(path)) if path else Store()

    def load(self,f):
        def quads():
            for c in sorted(f.claims):
                n=node(c)
                yield quad(n,TYPE,CLAIM)
                yield quad(n,TYPE,ACTIVE_CLAIM)
                yield quad(n,ACTIVE,TRUE)
            for e in sorted(f.evidence):
                n=node(e)
                yield quad(n,TYPE,EVIDENCE)
                yield quad(n,ACTIVE,TRUE)
            for c,e in sorted(f.links):
                yield quad(node(c),SUPPORTS,node(e))
        self.store.bulk_extend(quads())
        assert len(self.store)==3*len(f.claims)+2*len(f.evidence)+len(f.links)

    def select(self,body):
        q=PREFIX+"SELECT DISTINCT ?c WHERE { "+body+" }"
        return {r["c"].value.removeprefix(EX+"object/") for r in self.store.query(q)}

    def full(self,form):
        if form=="minus":return self.select(MINUS)
        if form=="exists":return self.select(NOT_EXISTS)
        if form=="two-query":return self.select(DOMAIN)-self.select(SUPPORT)
        raise ValueError(form)

    def local(self,roots):
        if not roots:return set()
        return self.select("VALUES ?c { "+" ".join(str(node(c)) for c in sorted(roots))+" } "+NOT_EXISTS)

    def local_bounded(self,roots):
        if not roots:return set()
        values="VALUES ?c { "+" ".join(str(node(c)) for c in sorted(roots))+" } "
        return self.select(values+DOMAIN+" MINUS { "+values+SUPPORT+" }")

    def affected(self,e):
        return {q.subject.value.removeprefix(EX+"object/") for q in
                self.store.quads_for_pattern(None,SUPPORTS,node(e),DefaultGraph())}

    def toggle(self,e,active):
        # Atomic SPARQL update. Acknowledgement is not a claim of identical
        # fsync policy to Neo4j.
        n=node(e)
        self.store.update(f"DELETE {{ {n} {ACTIVE} ?old }} INSERT {{ {n} {ACTIVE} {Literal(active)} }} WHERE {{ {n} {ACTIVE} ?old }}")
        assert {q.object for q in self.store.quads_for_pattern(n,ACTIVE,None,DefaultGraph())}=={Literal(active)}

    def reopen(self):
        if self.path is None:return None
        self.store.flush()
        del self.store
        self.store=Store(str(self.path))
        return sum(p.stat().st_size for p in self.path.rglob("*") if p.is_file())

    def close(self):
        del self.store


class Neo:
    def __init__(self,uri):
        self.driver=GraphDatabase.driver(uri,auth=None)
        self.driver.verify_connectivity()
        self.session=self.driver.session(database="neo4j")

    def query(self,q,**params):
        # Consume result fully, including autocommit acknowledgement.
        return self.session.run(q,**params).data()

    def load(self,f):
        self.query("MATCH (n:NativeProbe) DETACH DELETE n")
        self.query("CREATE CONSTRAINT native_probe_id IF NOT EXISTS FOR (n:NativeProbe) REQUIRE n.id IS UNIQUE")
        self.query("CREATE INDEX native_probe_claim IF NOT EXISTS FOR (n:Claim) ON (n.id)")
        self.query("CREATE INDEX native_probe_evidence IF NOT EXISTS FOR (n:Evidence) ON (n.id)")
        self.query("CALL db.awaitIndexes(120)")
        def batches(seq):
            seq=sorted(seq)
            for i in range(0,len(seq),2000):yield seq[i:i+2000]
        for label,ids in (("Claim",f.claims),("Evidence",f.evidence)):
            for rows in batches(ids):
                self.query(f"UNWIND $ids AS id CREATE (:NativeProbe:{label} {{id:id,active:true}})",ids=rows)
        for rows in batches(f.links):
            result=self.query("UNWIND $rows AS row MATCH (c:NativeProbe:Claim {id:row[0]}),(e:NativeProbe:Evidence {id:row[1]}) CREATE (c)-[:SUPPORTS]->(e) RETURN count(*) AS n",rows=[list(r) for r in rows])
            assert result==[{"n":len(rows)}]
        assert self.query("MATCH (n:NativeProbe) RETURN count(n) AS n")==[{"n":f.counts()["nodes"]}]
        assert self.query("MATCH (:NativeProbe)-[r:SUPPORTS]->(:NativeProbe) RETURN count(r) AS n")==[{"n":f.counts()["edges"]}]

    def full(self,form):
        assert form=="cypher"
        return {r["id"] for r in self.query(CYPHER_BODY)}

    def local(self,roots):
        return {r["id"] for r in self.query(CYPHER_LOCAL,subjects=sorted(roots))}

    def affected(self,e):
        return {r["id"] for r in self.query("MATCH (c:NativeProbe:Claim)-[:SUPPORTS]->(e:NativeProbe:Evidence {id:$id}) RETURN DISTINCT c.id AS id",id=e)}

    def toggle(self,e,active):
        assert self.query("MATCH (e:NativeProbe:Evidence {id:$id}) SET e.active=$active RETURN e.active AS active",id=e,active=active)==[{"active":active}]

    def close(self):
        self.session.close()
        self.driver.close()


def emit(tag,data):print(tag+" "+json.dumps(data,sort_keys=True),flush=True)


def run(engine,form,claims,evidence,edits,uri=None,diagnostic=False):
    f=Fixture(claims,evidence)
    with TemporaryDirectory() as tmp:
        db=Neo(uri) if engine=="neo4j" else Ox(Path(tmp)/"store" if engine=="ox-disk" else None)
        try:
            _,load=timed(db.load,f)
            meta={"engine":engine,"form":form,**f.counts(),"encoded_quads":None if engine=="neo4j" else 4*claims+3*evidence,"load_s":load}
            emit("NATIVE_LOAD",meta)
            if diagnostic:
                db.toggle("e0",False);f.toggle("e0",False)
                expected=f.expected()
                assert expected
                result,seconds=timed(db.full,form)
                assert result==expected
                return {**meta,"status":"completed","diagnostic":True,"full_s":seconds,"findings":len(result),"mismatches":0}
            initial,initial_s=timed(db.full,form)
            assert initial==f.expected()==set()
            samples=[]
            assert edits>0 and edits%2==0
            for i in range(edits):
                e=f"e{(i//2)%evidence}"
                active=bool(i%2)
                # Discover affected roots from graph, not from previous results.
                before,discovery_s=timed(db.affected,e)
                _,mutation_s=timed(db.toggle,e,active)
                after,extra=timed(db.affected,e)
                discovery_s+=extra
                affected=before|after
                f.toggle(e,active)
                expected=f.expected()
                assert affected==f.incoming[e]
                if i%2:
                    full,full_s=timed(db.full,form)
                    local,local_s=timed(db.local,affected)
                else:
                    local,local_s=timed(db.local,affected)
                    full,full_s=timed(db.full,form)
                assert full==expected
                assert local==expected&affected
                bounded_s=None
                if engine!="neo4j":
                    bounded,bounded_s=timed(db.local_bounded,affected)
                    assert bounded==local
                row={"edit":i,"active":active,"affected":len(affected),"findings":len(full),
                     "discovery_s":discovery_s,"mutation_s":mutation_s,"full_s":full_s,"local_s":local_s,"bounded_local_s":bounded_s}
                samples.append(row)
                emit("NATIVE_EDIT",{"engine":engine,"form":form,**row})
            assert not f.expected()
            disk_bytes=None
            if engine=="ox-disk":
                disk_bytes=db.reopen()
                assert db.full(form)==f.expected()
            return {**meta,"status":"completed","diagnostic":False,"initial_full_s":initial_s,
                    "edits":edits,"samples":samples,"disk_bytes":disk_bytes,"mismatches":0,
                    "median":{k:median(s[k] for s in samples) for k in ("affected","discovery_s","mutation_s","local_s","full_s","bounded_local_s") if samples[0][k] is not None}}
        finally:db.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",choices=["neo4j","ox-disk","ox-memory"],required=True)
    p.add_argument("--form",choices=["cypher","minus","exists","two-query"],required=True)
    p.add_argument("--claims",type=int,required=True)
    p.add_argument("--evidence",type=int,required=True)
    p.add_argument("--edits",type=int,default=20)
    p.add_argument("--uri",default="bolt://localhost:7687")
    p.add_argument("--diagnostic",action="store_true")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=run(a.engine,a.form,a.claims,a.evidence,a.edits,a.uri,a.diagnostic)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    emit("NATIVE_RESULT",result)
