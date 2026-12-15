"""Generate an actual substrate fixture and independent committed query oracles."""
import json
import sys
from pathlib import Path
from uuid import UUID
from pyoxigraph import QueryBoolean, QuerySolutions, QueryTriples
from simple_substrate import Store, Selection, Interval, NS, entity_iri

EX="urn:probe:"
STATUS=EX+"status"
SUPPORT=EX+"supports"
TITLE=EX+"title"
ROLE=EX+"quotation"


def stable(id):
    return UUID(int=id)


def snapshot(db,path):
    path.write_text(str(db._db),encoding="utf-8")


def result(db,q):
    value=db._db.query(q)
    if isinstance(value,QueryBoolean):return {"kind":"ask","value":bool(value)}
    if isinstance(value,QuerySolutions):
        variables=[v.value for v in value.variables]
        rows=[[None if row[v] is None else str(row[v]) for v in variables] for row in value]
        rows.sort(key=lambda row:tuple("" if v is None else v for v in row))
        return {"kind":"select","variables":variables,"rows":rows}
    if isinstance(value,QueryTriples):
        rows=sorted([str(t.subject),str(t.predicate),str(t.object)] for t in value)
        return {"kind":"graph","rows":rows}
    raise AssertionError(type(value))


class Capture:
    def __init__(self,db):self.db=db;self.updates=[]
    def __getattr__(self,k):return getattr(self.db,k)
    def __str__(self):return str(self.db)
    def update(self,query):
        self.updates.append(query)
        self.db.update(query)


def main(out):
    out.mkdir(parents=True,exist_ok=True)
    path=out/"database"
    # Prepare the exact native disk format with the released Python binding.
    with Store(path) as db:
        with db.transaction(actor="Alice",id=stable(100)) as t:
            a=t.create(id=stable(1));b=t.create(id=stable(2))
            t.set_values(a,STATUS,["active"]);t.set_values(b,STATUS,["active"])
            t.set_values(a,TITLE,["claim"])
            x=t.connect(a,SUPPORT,b,id=stable(3))
            y=t.connect(a,SUPPORT,b,id=stable(4))
            f=t.introduce("abcd😀","Alice",id=stable(5))
            comp=t.compose([f],id=stable(6))
            ref=t.attach(x,ROLE,Selection(comp,(Interval(1,3),)),id=stable(7))
            t.connect(y,EX+"reviews",x,id=stable(8))
        db.flush()
        snapshot(db,out/"baseline.nq")
    # A separate disposable reference store generates actual host updates and
    # committed-state expected results. It is never part of native execution.
    with Store() as db:
        db._db.clear()
        db._db.load(path=out/"baseline.nq",format=__import__("pyoxigraph").RdfFormat.N_QUADS)
        queries=[
            f"""PREFIX ss: <{NS}> PREFIX ex: <{EX}>
            SELECT ?c WHERE {{
              ?c ex:status "active" .
              ?a a ss:Assertion ; ss:source ?c ; ss:predicate ex:supports .
              FILTER NOT EXISTS {{
                ?s a ss:Assertion ; ss:source ?c ; ss:predicate ex:supports ; ss:target ?e .
                ?e ex:status "active" .
              }}
            }}""",
            f"""PREFIX ss: <{NS}> PREFIX ex: <{EX}>
            SELECT ?c ?title WHERE {{
              ?a a ss:Assertion ; ss:source ?c ; ss:predicate ex:supports .
              OPTIONAL {{ ?c ex:title ?title }}
            }}""",
            f"""PREFIX ss: <{NS}>
            SELECT (COUNT(?a) AS ?count) WHERE {{ ?a a ss:Assertion }}""",
            f"""PREFIX ss: <{NS}>
            ASK {{ {entity_iri(x)} ( ^ss:target / ss:source ) {entity_iri(y)} }}""",
            f"""PREFIX ss: <{NS}>
            CONSTRUCT {{ ?p ss:fragment ?f }} WHERE {{ ?p a ss:Placement ; ss:fragment ?f }}""",
            f"""PREFIX ss: <{NS}>
            SELECT ?generation ?actor WHERE {{
              GRAPH ss:history {{ ?commit a ss:Commit ; ss:generation ?generation .
                OPTIONAL {{ ?commit ss:actor ?actor }} }}
            }}""",
            f"""PREFIX ss: <{NS}>
            SELECT ?generation WHERE {{ ss:store ss:generation ?generation }}""",
            f"""PREFIX ss: <{NS}>
            SELECT ?graph ?v WHERE {{ GRAPH ?graph {{ {entity_iri(b)} <{STATUS}> ?v }} }}""",
            f"""PREFIX ss: <{NS}>
            SELECT ?ref ?material WHERE {{ ?ref a ss:MaterialReference ; ss:material ?material }}""",
        ]
        before=[result(db,q) for q in queries]
        assert not before[0]["rows"]
        capture=Capture(db._db);db._db=capture
        with db.transaction(actor="Bob",message="counterexample",id=stable(101)) as t:
            t.set_values(b,STATUS,["inactive"])
            t.set_values(a,TITLE,[])
            g=t.introduce("!","Bob",id=stable(9))
            updated=t.replace(comp,2,2,[g])
            new_ref=t.attach(y,ROLE,updated,id=stable(10))
        assert len(capture.updates)==1
        (out/"invalid.ru").write_text(capture.updates.pop(),encoding="utf-8")
        invalid=[result(db,q) for q in queries]
        assert len(invalid[0]["rows"])==2 # parallel support assertions: bag semantics
        assert all(row[1] is None for row in invalid[1]["rows"])
        with db.read() as r:
            assert r.material(ref).text=="bc" and r.material(new_ref).text=="ab!cd😀"
        snapshot(db,out/"invalid.nq")
        with db.transaction(message="repair",id=stable(102)) as t:
            t.set_values(b,STATUS,["active"])
        (out/"repair.ru").write_text(capture.updates.pop(),encoding="utf-8")
        repaired=[result(db,q) for q in queries]
        assert not repaired[0]["rows"]
        snapshot(db,out/"repaired.nq")
        (out/"queries.json").write_text(json.dumps({"queries":queries,"baseline":before,
             "invalid":invalid,"repaired":repaired},indent=2)+"\n",encoding="utf-8")
    print("Generated actual substrate updates and expected native query results")


if __name__=="__main__":main(Path(sys.argv[1]))
