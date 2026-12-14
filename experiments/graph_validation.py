"""Bounded native Cypher vs local validation experiment.

Trusted single-writer harness over a disposable DB. The cache is derived
and in-process. No external mutation, concurrent enforcement, or general
query dependency claims. All writes use explicit transactions. A candidate
cache is published only after commit; uncertain commit invalidates it.
"""
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from neo4j import GraphDatabase

from experiments.queries import FULL, LOCAL, SHARED_EVIDENCE


@dataclass(frozen=True)
class Change:
    op: str
    id: str
    active: bool | None = None
    claim: str | None = None
    evidence: str | None = None


class Veto(RuntimeError):
    pass


class Pilot:
    def __init__(self, uri):
        if not uri:
            raise ValueError("set SUBSTRATE_EXPERIMENT_URI to a disposable database")
        self.driver = GraphDatabase.driver(uri, auth=None)
        self.driver.verify_connectivity()
        self.findings = None

    def close(self):
        self.driver.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @staticmethod
    def rows(tx, query, **params):
        return tx.run(query, **params).data()

    def query(self, query, **params):
        with self.driver.session(database="neo4j") as session:
            return session.execute_read(lambda tx: self.rows(tx, query, **params))

    def write(self, query, **params):
        # Raw mutation is only for experiment setup. It invalidates the cache.
        self.findings = None
        with self.driver.session(database="neo4j") as session:
            return session.execute_write(lambda tx: self.rows(tx, query, **params))

    def reset(self):
        self.write("MATCH (n:SSPilot) DETACH DELETE n")
        self.write("CREATE CONSTRAINT ss_pilot_id IF NOT EXISTS FOR (n:SSPilot) REQUIRE n.id IS UNIQUE")
        self.write("CREATE INDEX ss_claim_id IF NOT EXISTS FOR (n:Claim) ON (n.id)")
        self.write("CREATE INDEX ss_evidence_id IF NOT EXISTS FOR (n:Evidence) ON (n.id)")
        self.query("CALL db.awaitIndexes(120)")

    def load(self, claims, evidence, links, *, batch=2000):
        self.reset()
        for label, values in (("Claim",claims),("Evidence",evidence)):
            for i in range(0,len(values),batch):
                self.write(f"UNWIND $rows AS row CREATE (:SSPilot:{label} {{id:row.id, active:row.active}})",
                           rows=[{"id":id,"active":active} for id,active in values[i:i+batch]])
        for i in range(0,len(links),batch):
            rows=self.write("""
                UNWIND $rows AS row
                MATCH (c:SSPilot:Claim {id:row.claim}), (e:SSPilot:Evidence {id:row.evidence})
                CREATE (c)-[:SUPPORTS {id:row.id}]->(e)
                RETURN count(*) AS n
            """,rows=[{"id":id,"claim":c,"evidence":e} for id,c,e in links[i:i+batch]])
            if rows[0]["n"] != len(links[i:i+batch]):
                raise ValueError("missing link endpoint")
        self.findings = self.full()

    def full(self):
        return frozenset(row["id"] for row in self.query(FULL))

    def _incoming(self, tx, evidence):
        return {row["id"] for row in self.rows(tx,"""
            MATCH (c:SSPilot:Claim)-[:SUPPORTS]->(e:SSPilot:Evidence {id:$id})
            RETURN DISTINCT c.id AS id
        """,id=evidence)}

    def _change(self, tx, change):
        op,id=change.op,change.id
        if op in ("claim_active","evidence_active","add_claim","add_evidence") and type(change.active) is not bool:
            raise ValueError("active must be boolean")
        # Bound affected roots by the complete old and new logical adjacency.
        # Inactive or missing evidence still matters: empty reads aren't ignored.
        affected=set()
        if op in ("evidence_active","delete_evidence","add_evidence"):
            affected.update(self._incoming(tx,id))
        elif op in ("claim_active","delete_claim","add_claim"):
            affected.add(id)
        elif op=="add_link":
            affected.add(change.claim)
        elif op=="delete_link":
            if not change.claim or not change.evidence:
                raise ValueError("delete requires exact endpoints")
            affected.add(change.claim)
        else:
            raise ValueError("unknown mutation")

        if op in ("claim_active","evidence_active"):
            label="Claim" if op=="claim_active" else "Evidence"
            q=f"MATCH (n:SSPilot:{label} {{id:$id}}) SET n.active=$active RETURN count(*) AS n"
        elif op in ("add_claim","add_evidence"):
            label="Claim" if op=="add_claim" else "Evidence"
            q=f"CREATE (n:SSPilot:{label} {{id:$id, active:$active}}) RETURN count(*) AS n"
        elif op in ("delete_claim","delete_evidence"):
            label="Claim" if op=="delete_claim" else "Evidence"
            q=f"MATCH (n:SSPilot:{label} {{id:$id}}) DETACH DELETE n RETURN count(*) AS n"
        elif op=="add_link":
            q="""MATCH (c:SSPilot:Claim {id:$claim}), (e:SSPilot:Evidence {id:$evidence})
                 CREATE (c)-[r:SUPPORTS {id:$id}]->(e) RETURN count(*) AS n"""
        else:
            q="""MATCH (c:SSPilot:Claim {id:$claim})-[r:SUPPORTS {id:$id}]->(e:SSPilot:Evidence {id:$evidence})
                 DELETE r RETURN count(*) AS n"""
        rows=self.rows(tx,q,id=id,active=change.active,claim=change.claim,evidence=change.evidence)
        if rows[0]["n"]!=1:
            raise ValueError("expected exactly one mutation")
        if op in ("evidence_active","delete_evidence","add_evidence"):
            affected.update(self._incoming(tx,id))
        return affected

    def apply(self, changes, *, reject_findings=False):
        """Compare one local rule against full candidate evaluation before commit.

        The full candidate read here is the experimental oracle, not part of
        the proposed fast path. Timings exclude it from localized work.
        """
        if self.findings is None:
            raise RuntimeError("no current baseline; reload or explicitly rebuild")
        baseline=self.findings
        with self.driver.session(database="neo4j") as session:
            tx=session.begin_transaction()
            try:
                start=perf_counter()
                affected=set()
                for change in changes:
                    affected.update(self._change(tx,change))
                mutation_s=perf_counter()-start
                start=perf_counter()
                found={row["id"] for row in self.rows(tx,LOCAL,subjects=sorted(affected))}
                candidate=(baseline-affected)|found
                local_s=perf_counter()-start
                start=perf_counter()
                fresh={row["id"] for row in self.rows(tx,FULL)}
                full_s=perf_counter()-start
                if candidate!=fresh:
                    raise AssertionError(f"local vs full mismatch: {candidate^fresh}")
                if reject_findings and candidate:
                    raise Veto("candidate has findings")
            except BaseException:
                try:
                    tx.rollback()
                except BaseException:
                    self.findings=None
                    raise
                raise
            try:
                tx.commit()
            except BaseException:
                # A lost commit acknowledgement leaves its outcome uncertain.
                self.findings=None
                raise
            self.findings=frozenset(candidate)
        return {"affected":len(affected),"findings":len(candidate),
                "mutation_s":mutation_s,"local_s":local_s,"full_s":full_s}

    def rdf_findings(self):
        """Independent SHACL oracle over a small frozen graph projection.

        Parallel supports collapse to the same triple, deliberately only for
        this existential rule. This is NOT a lossless graph interchange.
        """
        from rdflib import Graph, Namespace, RDF, Literal, URIRef
        from pyshacl import validate
        from rdflib.namespace import SH
        from urllib.parse import quote
        ex=Namespace("https://example.invalid/substrate/")
        data=Graph()
        reverse={}
        with self.driver.session(database="neo4j") as session:
            def snapshot(tx):
                return (self.rows(tx,"MATCH (n:SSPilot) RETURN n.id AS id,n.active AS active,labels(n) AS labels"),
                        self.rows(tx,"MATCH (c:SSPilot:Claim)-[:SUPPORTS]->(e:SSPilot:Evidence) RETURN c.id AS c,e.id AS e"))
            nodes,edges=session.execute_read(snapshot)
        def iri(id):
            return URIRef(str(ex)+"object/"+quote(id,safe=""))
        for row in nodes:
            n=iri(row["id"])
            reverse[n]=row["id"]
            kind=ex.Claim if "Claim" in row["labels"] else ex.Evidence
            data.add((n,RDF.type,kind))
            data.add((n,ex.active,Literal(row["active"])))
            if kind==ex.Claim and row["active"]:
                data.add((n,RDF.type,ex.ActiveClaim))
        for row in edges:
            data.add((iri(row["c"]),ex.supports,iri(row["e"])))
        shapes=Graph().parse(Path(__file__).with_name("claim-shape.ttl"),format="turtle")
        conforms,report,_=validate(data,shacl_graph=shapes,inference="none")
        if not isinstance(report,Graph):
            raise RuntimeError(str(report))
        findings=set()
        for result in report.subjects(RDF.type,SH.ValidationResult):
            if report.value(result,SH.sourceConstraintComponent)!=SH.QualifiedMinCountConstraintComponent:
                raise AssertionError("unexpected SHACL result")
            if report.value(result,SH.sourceShape)!=ex.SupportShape:
                raise AssertionError("unexpected SHACL shape")
            findings.add(reverse[report.value(result,SH.focusNode)])
        if bool(findings)==conforms:
            raise AssertionError("inconsistent validation report")
        return frozenset(findings)


def workload(claims,evidence):
    if evidence<2 or claims<evidence:
        raise ValueError("require claims >= evidence >= 2")
    cs=[(f"c{i}",True) for i in range(claims)]
    es=[(f"e{i}",True) for i in range(evidence)]
    links=[(f"r{i}",f"c{i}",f"e{i%evidence}") for i in range(claims)]
    # Shared hubs + extra supports. Total graph size: 2*claims + 2*evidence.
    links.extend((f"x{i}",f"c{i}",f"e{(i+1)%evidence}") for i in range(evidence))
    return cs,es,links


def run(uri,claims,evidence,edits):
    if edits<2 or edits%2:
        raise ValueError("edits must be positive and even")
    data=workload(claims,evidence)
    with Pilot(uri) as p:
        start=perf_counter()
        p.load(*data)
        load_s=perf_counter()-start
        samples=[]
        # Matched before/after toggle pairs on different evidence nodes.
        # Same candidate state, local first then full; diagnostic order bias.
        for i in range(edits//2):
            id=f"e{i%evidence}"
            for active in (False,True):
                samples.append(p.apply([Change("evidence_active",id,active)]))
        counts=p.query("""
            MATCH (n:SSPilot) WITH count(n) AS nodes
            OPTIONAL MATCH (:SSPilot)-[r:SUPPORTS]->(:SSPilot)
            RETURN nodes,count(r) AS edges
        """)[0]
        assert not p.findings
        assert counts=={"nodes":claims+evidence,"edges":claims+evidence}
        version=p.query("CALL dbms.components() YIELD name, versions RETURN name,versions")
    result={"scope":"synthetic single-writer, one rule; local/full same candidate, local first; no general incremental or matched end-to-end speedup claim",
            "nodes":counts["nodes"],"edges":counts["edges"],"load_s":load_s,
            "engine":version,"edits":edits,"samples":samples,
            "median":{k:median(s[k] for s in samples) for k in ("affected","mutation_s","local_s","full_s")},
            "mismatches":0}
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claims",type=int,default=40000)
    parser.add_argument("--evidence",type=int,default=10000)
    parser.add_argument("--edits",type=int,default=20)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    result=run(os.environ.get("SUBSTRATE_EXPERIMENT_URI"),args.claims,args.evidence,args.edits)
    raw=json.dumps(result,indent=2,sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(raw+"\n")
    print("GRAPH_VALIDATION_RESULT "+json.dumps(result,sort_keys=True),flush=True)
