"""Small application-side record API, no legacy Luria dependency."""
import json
from uuid import uuid4
from pyoxigraph import Literal, NamedNode
from simple_substrate import NS, entity_iri, Conflict

EX="urn:luria:pilot:v1:"
CODE=EX+"code"
SCHEME=EX+"scheme"
STATUS=EX+"status"
TITLE=EX+"title"
VERSION=EX+"version"
BODY=EX+"body"
SOURCE=EX+"source"
DIGEST=EX+"sha256"
KIND=EX+"recordKind"
MEMBERS=EX+"captureMembers"
GENERATION=EX+"captureGeneration"
PREFIX=f"PREFIX l: <{EX}> PREFIX ss: <{NS}> "
GOVERNING=("DECISION","PRINCIPLE","GUIDELINE")


def relation(field):
    from urllib.parse import quote
    return EX+"relation/"+quote(field,safe="")


def uid(node):
    from uuid import UUID
    return UUID(node.value.removeprefix(NS+"entity/"))


def lookup(view,code):
    rows=view.query(PREFIX+"SELECT ?id WHERE { ?id a ss:Object ; l:code "+str(Literal(code))+" . }")
    if len(rows)>1:raise Conflict("ambiguous code")
    return uid(rows[0]["id"]) if rows else None


def propose(db,code,scheme,title,text,*,actor,evidence=(),depends_on=()):
    if scheme not in GOVERNING:raise ValueError("unknown pilot governing scheme")
    with db.read() as r:
        generation=r.generation
        if lookup(r,code) is not None:raise Conflict("code already exists")
    with db.transaction(actor=actor,message="File proposal",expected_generation=generation) as tx:
        id=tx.create()
        for p,v in ((CODE,code),(SCHEME,scheme),(STATUS,"Proposed"),(TITLE,title),(KIND,"native")):
            tx.set_values(id,p,[v])
        fragment=tx.introduce(text,actor)
        tx.attach(id,BODY,fragment)
        for field,targets in (("evidence",evidence),("depends_on",depends_on)):
            for target in targets:tx.connect(id,relation(field),target)
    return id


def promote(db,id,*,actor,reason):
    # Explicit operation only; caller identity is not authenticated.
    if not reason.strip():raise ValueError("reason required")
    with db.transaction(actor=actor,message=reason) as tx:
        if tx.values(id,KIND)!=frozenset([Literal("native")]) or tx.values(id,STATUS)!=frozenset([Literal("Proposed")]):
            raise Conflict("not a native proposal")
        tx.set_values(id,STATUS,["Active"])


def governing(view):
    values=" ".join(str(Literal(s)) for s in GOVERNING)
    rows=view.query(PREFIX+"SELECT ?id ?code ?ref WHERE { VALUES ?scheme { "+values+" } "
        '?id a ss:Object ; l:recordKind "native" ; l:scheme ?scheme ; l:status "Active" ; l:code ?code . '
        '?ref a ss:MaterialReference ; ss:owner ?id ; ss:role l:body . } ORDER BY ?code ?id ?ref')
    members=[(uid(r["id"]),r["code"].value,uid(r["ref"])) for r in rows]
    if len({id for id,_,_ in members})!=len(members):raise Conflict("multiple governing body references")
    return members


def capture(db,*,actor):
    with db.read() as r:
        generation=r.generation
        members=governing(r)
        parts=[]
        for _,_,ref in members:
            descriptor=r.entity(ref)
            parts.append(descriptor.address if descriptor.selection is None else descriptor.selection)
    with db.transaction(actor=actor,message="Capture governing context",expected_generation=generation) as tx:
        id=tx.create()
        tx.set_values(id,KIND,["capture"])
        tx.set_values(id,GENERATION,[generation])
        tx.set_values(id,MEMBERS,[json.dumps([[str(i),c,str(r)] for i,c,r in members],separators=(",",":"))])
        address=tx.compose(parts)
        ref=tx.attach(id,BODY,address)
    return id,ref


def exercise(db):
    """Independent native additions, explicit promotion and exact captures."""
    with db.transaction(actor="Pilot",message="Record observation") as t:
        observation=t.create()
        t.set_values(observation,KIND,["observation"])
        t.attach(observation,BODY,t.introduce("Observed evidence.\n","Pilot"))
    a=propose(db,"PILOT-001","PRINCIPLE","Preserve evidence","Preserve evidence.\n",actor="Pilot",evidence=[observation])
    b=propose(db,"PILOT-002","DECISION","Use explicit checks","Use explicit checks.\n",actor="Pilot",depends_on=[a])
    with db.read() as r:assert governing(r)==[]
    promote(db,a,actor="Pilot reviewer",reason="Explicit pilot approval")
    old,oldref=capture(db,actor="Pilot")
    promote(db,b,actor="Pilot reviewer",reason="Explicit pilot approval")
    new,newref=capture(db,actor="Pilot")
    with db.read() as r:
        assert [x[0] for x in governing(r)]==[a,b]
        assert r.material(oldref).text=="Preserve evidence.\n"
        assert r.material(newref).text=="Preserve evidence.\nUse explicit checks.\n"
        assert len(r.resolve(r.entity(newref).address).spans)==2
        q=PREFIX+"SELECT ?a WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(b))+" ; ss:predicate <"+relation("depends_on")+"> ; ss:target "+str(entity_iri(a))+" . }"
        assert len(r.query(q))==1
        assert len(json.loads(next(iter(r.values(new,MEMBERS))).value))==2
    return {"native_proposals":2,"captures":2,"old_capture_unchanged":True}
