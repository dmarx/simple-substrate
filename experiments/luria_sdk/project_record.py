"""Checkout-local dogfood record, no legacy Luria dependency.

Git tracks a one-time seed, not a second live record or command journal.
After initialization, the local database owns its edits. There is no
automatic Git publication, sync or cross-replica merge.
"""
import argparse
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from pyoxigraph import Literal, Store as NativeStore
from simple_substrate import Store, Rejected, Conflict, entity_iri
from sdk import (EX, PREFIX, CODE, SCHEME, STATUS, TITLE, KIND, BODY, SOURCE,
                 MEMBERS, GENERATION, GOVERNING, relation, uid, lookup,
                 governing, capture)

BASIS=EX+"decisionBasis"
CONDITION=EX+"promotionCondition"
SEED=Path(__file__).with_name("project_seed.json")
ACTOR="Project record bootstrap (assistant transcription)"
NATIVE=callable(getattr(NativeStore,"checked_update",None))
GOV="VALUES ?scheme { "+" ".join(str(Literal(x)) for x in GOVERNING)+" } ?id a ss:Object ; l:recordKind 'native' ; l:scheme ?scheme . "
ACTIVE=GOV+"?id l:status 'Active' . "
def assertion(s,field,t,var="a"):
    return f"?{var} a ss:Assertion ; ss:source ?{s} ; ss:predicate <{relation(field)}> ; ss:target ?{t} . "

# Ordinary native SPARQL; full checks, no maintained derived state.
RULES={
    "duplicate_code":PREFIX+"SELECT ?code WHERE { ?a a ss:Object ; l:code ?code . ?b a ss:Object ; l:code ?code . FILTER(?a != ?b) }",
    "missing_body":PREFIX+"SELECT ?id WHERE { "+GOV+" FILTER NOT EXISTS { ?r a ss:MaterialReference ; ss:owner ?id ; ss:role l:body } }",
    "ambiguous_body":PREFIX+"SELECT ?id WHERE { "+GOV+" ?r a ss:MaterialReference ; ss:owner ?id ; ss:role l:body . ?s a ss:MaterialReference ; ss:owner ?id ; ss:role l:body . FILTER(?r != ?s) }",
    "missing_proposal_condition":PREFIX+"SELECT ?id WHERE { "+GOV+" ?id l:status 'Proposed' . FILTER NOT EXISTS { ?id l:promotionCondition ?c . FILTER(STRLEN(STR(?c))>0) } }",
    "active_without_basis":PREFIX+"SELECT ?id WHERE { "+ACTIVE+" FILTER NOT EXISTS { ?id l:decisionBasis ?b . FILTER(STRLEN(STR(?b))>0) } }",
    "active_without_evidence":PREFIX+"SELECT ?id WHERE { "+ACTIVE+" FILTER NOT EXISTS { "+assertion("id","evidence","e")+" ?e l:recordKind 'observation' . } }",
    "active_on_nonactive_premise":PREFIX+"SELECT ?id ?p WHERE { "+ACTIVE+assertion("id","depends_on","p")+" FILTER NOT EXISTS { ?p l:recordKind 'native' ; l:status 'Active' } }",
}


def findings(view):
    return {name:list(view.query(q)) for name,q in RULES.items()}


def register(tx):
    for q in RULES.values():tx.check(q,expect="empty")


def check(db):
    with db.read() as r:
        bad={name:rows for name,rows in findings(r).items() if rows}
        if bad:raise Conflict("project policy findings: "+str(bad))
        return r.generation


def initialize(db,*,strict=True):
    seed=json.loads(SEED.read_text(encoding="utf-8"))
    if seed["format"]!=1:raise ValueError("unknown seed format")
    entries=seed["entries"]
    ids={e["code"]:uuid5(NAMESPACE_URL,"https://github.com/dmarx/simple-substrate/project/"+e["code"]) for e in entries}
    if len(ids)!=len(entries):raise ValueError("duplicate seed code")
    with db.transaction(actor=ACTOR,message="Initialize reviewed seed",expected_generation=0) as tx:
        for e in entries:
            id=tx.create(id=ids[e["code"]])
            kind="observation" if e["scheme"]=="OBSERVATION" else "native"
            for p,v in ((CODE,e["code"]),(SCHEME,e["scheme"]),(STATUS,e["status"]),(TITLE,e["title"]),(KIND,kind)):
                tx.set_values(id,p,[v])
            for key,p in (("source",SOURCE),("basis",BASIS),("condition",CONDITION)):
                if key in e:tx.set_values(id,p,[e[key]])
            # These are transcribed summaries, not verbatim owner-authored text.
            fragment=tx.introduce(e["body"],ACTOR,source=e.get("source"))
            tx.attach(id,BODY,fragment)
        for e in entries:
            for field in ("evidence","depends_on"):
                for code in e.get(field,[]):
                    tx.connect(ids[e["code"]],relation(field),ids[code])
        if strict:register(tx)
    check(db)
    return ids


def read_rows(view):
    return view.query(PREFIX+"SELECT ?id ?code ?title ?scheme ?status WHERE { ?id a ss:Object ; l:code ?code ; l:title ?title ; l:scheme ?scheme ; l:status ?status } ORDER BY ?code")


def show(view,code):
    id=lookup(view,code)
    if id is None:raise ValueError("unknown code")
    rows=view.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role l:body }")
    if len(rows)!=1:raise Conflict("expected exactly one body")
    ref=uid(rows[0]["ref"])
    fields={}
    for name,p in (("title",TITLE),("status",STATUS),("scheme",SCHEME),("source",SOURCE),("decision_basis",BASIS),("promotion_condition",CONDITION)):
        fields[name]=sorted(v.value for v in view.values(id,p))
    edges=view.query(PREFIX+"SELECT ?assertion ?predicate ?target ?code WHERE { ?assertion a ss:Assertion ; ss:source "+str(entity_iri(id))+" ; ss:predicate ?predicate ; ss:target ?target . OPTIONAL { ?target l:code ?code } } ORDER BY ?predicate ?target ?assertion")
    return {"id":str(id),"code":code,**fields,"text":view.material(ref).text,
            "reference":str(ref),"relations":[{k:(v.value if v is not None else None) for k,v in row.items()} for row in edges]}


def context(view):
    members=governing(view)
    return {"generation":view.generation,
            "governing":[{"id":str(id),"code":code,"reference":str(ref),"text":view.material(ref).text} for id,code,ref in members],
            "open_proposals":[{"code":row["code"].value,"title":row["title"].value} for row in read_rows(view) if row["status"].value=="Proposed"]}


def file_proposal(db,code,title,body,*,actor,condition,evidence,depends_on=()):
    if not all(isinstance(v,str) and v.strip() for v in (code,title,body,actor,condition)):
        raise ValueError("code, title, text, actor and promotion condition required")
    with db.read() as r:
        generation=r.generation
        if lookup(r,code) is not None:raise Conflict("code already exists")
        def resolve(codes):
            out=[]
            for c in codes:
                id=lookup(r,c)
                if id is None:raise ValueError("unknown reference: "+c)
                out.append(id)
            return out
        eids=resolve(evidence);pids=resolve(depends_on)
    with db.transaction(actor=actor,message="File proposal",expected_generation=generation) as tx:
        id=tx.create()
        for p,v in ((CODE,code),(TITLE,title),(STATUS,"Proposed"),(SCHEME,"DECISION"),(KIND,"native"),(CONDITION,condition)):
            tx.set_values(id,p,[v])
        tx.attach(id,BODY,tx.introduce(body,actor))
        for field,targets in (("evidence",eids),("depends_on",pids)):
            for target in targets:tx.connect(id,relation(field),target)
        register(tx)
    return id


def approve(db,code,*,actor,basis):
    """Explicit caller-attested approval, not authenticated owner identity."""
    if not actor.strip() or not basis.strip():raise ValueError("actor and explicit approval basis required")
    with db.read() as r:
        generation=r.generation
        id=lookup(r,code)
        if id is None:raise ValueError("unknown proposal")
    with db.transaction(actor=actor,message="Explicit approval",expected_generation=generation) as tx:
        if tx.values(id,KIND)!=frozenset([Literal("native")]) or tx.values(id,STATUS)!=frozenset([Literal("Proposed")]):
            raise Conflict("not a native proposal")
        tx.set_values(id,BASIS,[basis])
        tx.set_values(id,STATUS,["Active"])
        register(tx)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    subs=p.add_subparsers(dest="action",required=True)
    for name in ("init","list","context","check"):subs.add_parser(name)
    q=subs.add_parser("show");q.add_argument("code")
    q=subs.add_parser("capture");q.add_argument("--actor",required=True)
    q=subs.add_parser("propose");q.add_argument("code");q.add_argument("--title",required=True);q.add_argument("--body",type=Path,required=True);q.add_argument("--actor",required=True);q.add_argument("--condition",required=True);q.add_argument("--evidence",action="append",default=[]);q.add_argument("--depends-on",action="append",default=[])
    q=subs.add_parser("approve");q.add_argument("code");q.add_argument("--actor",required=True);q.add_argument("--basis",required=True)
    a=p.parse_args()
    if a.action=="init":
        if a.db.exists():p.error("init requires a nonexistent database path")
        if not NATIVE:p.error("init requires the patched checked_update binding")
    elif not a.db.is_dir():p.error("database does not exist; run init first")
    if a.action in ("propose","approve","capture") and not NATIVE:p.error("writes require patched binding")
    with Store(a.db) as db:
        if a.action=="init":
            initialize(db);out={"generation":check(db)}
        elif a.action=="check":out={"generation":check(db),"findings":0}
        elif a.action=="propose":out={"id":str(file_proposal(db,a.code,a.title,a.body.read_text(encoding="utf-8"),actor=a.actor,condition=a.condition,evidence=a.evidence,depends_on=a.depends_on))}
        elif a.action=="approve":
            approve(db,a.code,actor=a.actor,basis=a.basis);out={"generation":check(db)}
        elif a.action=="capture":
            check(db)
            id,ref=capture(db,actor=a.actor);out={"id":str(id),"reference":str(ref)}
        else:
            with db.read() as r:
                if a.action=="context":out=context(r)
                elif a.action=="show":out=show(r,a.code)
                else:out=[{k:v.value for k,v in row.items()} for row in read_rows(r)]
        print(json.dumps(out,indent=2,ensure_ascii=False))


if __name__=="__main__":main()
