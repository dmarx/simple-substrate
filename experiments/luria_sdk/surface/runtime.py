"""Experimental schema-driven action and view interpreter; no domain ontology."""
import json
from hashlib import sha256
from uuid import UUID, uuid4
from urllib.parse import quote
from jinja2 import DictLoader, StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
from pyoxigraph import Literal
from simple_substrate import NS, entity_iri, Conflict

EX="urn:luria:surface:v1:"
PREFIX=f"PREFIX ss: <{NS}> PREFIX sf: <{EX}> "
PROFILE=UUID("1c8ebafa-c9df-47e4-a2df-d0353a69aac7")
SCHEME=EX+"scheme"
TITLE=EX+"title"
BODY=EX+"body"
DEFINITION=EX+"definition"
DIGEST=EX+"digest"
INDEX=EX+"index"
SELECTION=EX+"selection"
PARAMETERS=EX+"parameters"
GENERATION=EX+"generation"
VIEW=EX+"view"
RENDERED=EX+"rendered"
SOURCES=EX+"sources"


def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"))
def digest(value):return sha256(canonical(value).encode()).hexdigest()
def field(name):return EX+"field/"+quote(name,safe="")
def predicate(name):return EX+"relation/"+quote(name,safe="")
def uid(node):
    if not node.value.startswith(NS+"entity/"):raise ValueError("not an entity IRI")
    return UUID(node.value.removeprefix(NS+"entity/"))


def validate_profile(p):
    if p["format"]!=1:raise ValueError("unsupported profile format")
    schemes=p["catalog"]["schemes"]
    for name,a in p["actions"].items():
        fields=schemes[a["scheme"]]["fields"]
        if a["operation"]=="create":
            if set(a["inputs"])&set(a.get("fixed",{})):raise ValueError("input/fixed overlap")
            if not set(a.get("required",[]))<=set(a["inputs"]):raise ValueError("unknown required input")
            selected=set(a["inputs"])|set(a.get("fixed",{}))
        elif a["operation"]=="link":
            selected={a["field"]}
            if fields[a["field"]]["kind"]!="reference":raise ValueError("link needs reference")
        else:raise ValueError("unknown operation")
        for f in selected:
            if fields[f].get("derived") or fields[f].get("source"):
                raise ValueError("derived or sourced field not writable: "+f)
    for v in p["views"].values():
        if v["query"].count("#PARAMETERS")!=1:raise ValueError("view requires one parameter marker")
        if v["template"] not in p["templates"]:raise ValueError("missing template")
        for k,choices in v["parameters"].items():
            if not k.isascii() or not k.isidentifier() or not choices or not all(isinstance(c,str) for c in choices):
                raise ValueError("invalid view parameter declaration")
    for check in p.get("checks",[]):
        if check["expect"] not in ("empty","nonempty","true","false",None):raise ValueError("invalid check expectation")


def checks(tx,p):
    for c in p.get("checks",[]):tx.check(c["query"],expect=c["expect"])


def load(view):
    raw=view.values(PROFILE,DEFINITION)
    if len(raw)!=1:raise Conflict("missing/ambiguous installed profile")
    p=json.loads(next(iter(raw)).value)
    if view.values(PROFILE,DIGEST)!=frozenset([Literal(digest(p))]):raise Conflict("profile digest mismatch")
    return p


def install(db,p,*,actor):
    validate_profile(p)
    with db.transaction(actor=actor,message="Install collaboration profile",expected_generation=0) as tx:
        tx.create(id=PROFILE)
        tx.set_values(PROFILE,DEFINITION,[canonical(p)])
        tx.set_values(PROFILE,DIGEST,[digest(p)])
        checks(tx,p)


def discover(view):
    p=load(view)
    return {"digest":digest(p),"schemes":p["catalog"]["schemes"],
            "legacy_views":p["catalog"]["views"],"actions":p["actions"],"views":p["views"],
            "enforcement":"action-local subset plus explicit native checks, not complete legacy lint"}


def scalar(spec,value):
    kind=spec["kind"]
    if kind=="reference":
        return str(UUID(value))
    if kind=="integer":
        if type(value) is not int:raise ValueError("expected integer")
        if spec["min"] is not None and value<spec["min"]:raise ValueError("below minimum")
        if spec["max"] is not None and value>spec["max"]:raise ValueError("above maximum")
    elif not isinstance(value,str) or not value.strip():raise ValueError("expected nonempty text")
    if kind=="vocabulary" and spec["closed"] and value not in spec["terms"]:
        raise ValueError("unknown vocabulary term: "+str(value))
    return value


def values(spec,value):
    if spec["many"]:
        if not isinstance(value,list) or not value:raise ValueError("expected nonempty list")
        vals=[scalar(spec,v) for v in value]
        if len(set(vals))!=len(vals):raise ValueError("duplicate list value")
        return vals
    if isinstance(value,list):raise ValueError("expected scalar")
    return [scalar(spec,value)]


def check_target(view,spec,target):
    if len(view.values(UUID(target),SCHEME))!=1:raise Conflict("target lacks unique scheme")
    actual=next(iter(view.values(UUID(target),SCHEME))).value
    if actual not in spec["targets"]:raise ValueError("reference target scheme not allowed: "+actual)


def condition_holds(spec,key,provided):
    c=spec.get(key)
    if not c:return False
    value=provided.get(c["on"])
    return any(v in c["values"] for v in (value if isinstance(value,list) else [value]))


def plan_action(r,p,name,inputs):
    """Validate an invocation against a coherent base and chosen profile."""
    if name not in p["actions"]:raise ValueError("unknown action: "+name)
    a=p["actions"][name];scheme=a["scheme"];fields=p["catalog"]["schemes"][scheme]["fields"]
    if a["operation"]=="create":
        supplied=set(inputs)
        if not {"title","body"}<=supplied or not set(a.get("required",[]))<=supplied:
            raise ValueError("missing action input")
        if supplied-({"title","body"}|set(a["inputs"])):raise ValueError("unknown action input")
        if not all(isinstance(inputs[k],str) and inputs[k].strip() for k in ("title","body")):
            raise ValueError("title/body required")
        raw={**a.get("fixed",{}),**{k:v for k,v in inputs.items() if k not in ("title","body")}}
        prepared={k:values(fields[k],v) for k,v in raw.items()}
        for k,spec in fields.items():
            if spec.get("derived") or spec.get("source"):continue
            if k in raw and condition_holds(spec,"forbidden_when",raw):raise ValueError("forbidden field: "+k)
            if condition_holds(spec,"required_when",raw) and k not in raw:
                raise ValueError("conditional field required: "+k)
        for k,vs in prepared.items():
            if fields[k]["kind"]=="reference":
                for target in vs:check_target(r,fields[k],target)
    else:
        if set(inputs)!={"source","target"}:raise ValueError("link requires source and target")
        source,target=UUID(inputs["source"]),UUID(inputs["target"])
        if r.values(source,SCHEME)!=frozenset([Literal(scheme)]):raise ValueError("source scheme mismatch")
        spec=fields[a["field"]];check_target(r,spec,str(target))
        # Existing cardinality and order, protected by expected generation.
        q=PREFIX+"SELECT ?a ?t ?n WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(source))+" ; ss:predicate <"+predicate(a["field"])+"> ; ss:target ?t ; sf:index ?n }"
        rows=r.query(q)
        if (rows and not spec["many"]) or any(row["t"]==entity_iri(target) for row in rows):
            raise Conflict("reference cardinality or duplicate target")
        index=max((int(row["n"].value) for row in rows),default=-1)+1
    return {"action":a,"scheme":scheme,"fields":fields,"inputs":inputs,
            **({"prepared":prepared} if a["operation"]=="create" else
               {"source":source,"target":target,"index":index})}


def stage_action(tx,p,plan,actor,allocate=uuid4):
    """Stage one planned action; caller owns policy and transaction."""
    a=plan["action"];scheme=plan["scheme"];fields=plan["fields"];inputs=plan["inputs"]
    if a["operation"]=="create":prepared=plan["prepared"]
    else:source,target,index=plan["source"],plan["target"],plan["index"]
    if a["operation"]=="create":
        id=tx.create(id=allocate())
        tx.set_values(id,SCHEME,[scheme]);tx.set_values(id,TITLE,[inputs["title"]])
        tx.set_values(id,DIGEST,[digest(p)])
        tx.attach(id,BODY,tx.introduce(inputs["body"],actor,id=allocate()),id=allocate())
        for k,vs in sorted(prepared.items()):
            spec=fields[k]
            if spec["kind"]=="reference":
                for i,v in enumerate(vs):
                    edge=tx.connect(id,predicate(k),UUID(v),id=allocate())
                    tx.set_values(edge,INDEX,[i])
                    tx.set_values(edge,DIGEST,[digest(p)])
            else:
                tx.set_values(id,field(k),[canonical(vs) if spec["many"] else vs[0]])
    else:
        id=tx.connect(source,predicate(a["field"]),target,id=allocate())
        tx.set_values(id,INDEX,[index]);tx.set_values(id,DIGEST,[digest(p)])
    return id


def invoke(db,name,inputs,*,actor,reason):
    if not actor.strip() or not reason.strip():raise ValueError("actor and reason required")
    with db.read() as r:
        p=load(r);generation=r.generation
        plan=plan_action(r,p,name,inputs)
    with db.transaction(actor=actor,message=reason,expected_generation=generation) as tx:
        id=stage_action(tx,p,plan,actor)
        checks(tx,p)
    return id


def preview(view,name,params):
    p=load(view);v=p["views"][name]
    if set(params)!=set(v["parameters"]):raise ValueError("wrong view parameters")
    clauses=[]
    for k,choices in v["parameters"].items():
        if params[k] not in choices:raise ValueError("unknown parameter value")
        clauses.append("VALUES ?"+k+" { "+str(Literal(params[k]))+" }")
    rows=view.query(v["query"].replace("#PARAMETERS"," ".join(clauses)))
    entries=[]
    for row in rows:
        ref=uid(row["ref"])
        entries.append({"reference":str(ref),"text":view.material(ref).text})
    env=SandboxedEnvironment(loader=DictLoader(p["templates"]),undefined=StrictUndefined,autoescape=False)
    text=env.get_template(v["template"]).render(entries=entries,parameters=params)
    return {"view":name,"parameters":params,"generation":view.generation,"digest":digest(p),
            "entries":entries,"text":text}


def capture(db,name,params,*,actor):
    with db.read() as r:
        p=load(r);result=preview(r,name,params)
        parts=[]
        for e in result["entries"]:
            ref=r.entity(UUID(e["reference"]))
            parts.append(ref.address if ref.selection is None else ref.selection)
    with db.transaction(actor=actor,message="Capture configured view",expected_generation=result["generation"]) as tx:
        id=tx.create()
        for key,value in ((DIGEST,result["digest"]),(VIEW,name),(PARAMETERS,canonical(params)),
                         (GENERATION,result["generation"]),(SELECTION,canonical([e["reference"] for e in result["entries"]]))):
            tx.set_values(id,key,[value])
        source=tx.attach(id,SOURCES,tx.compose(parts))
        output=tx.attach(id,RENDERED,tx.introduce(result["text"],"Configured view renderer"))
        checks(tx,p)
    return id,source,output


def review_amendment(view,new):
    old=load(view);validate_profile(new)
    # Bounded extension only. No removal, meaning edits or policy relaxation.
    for key in old:
        if key not in ("catalog","actions","views","templates") and old[key]!=new.get(key):
            raise ValueError("nonadditive profile change: "+key)
    if set(new)!=set(old):raise ValueError("profile envelope changed")
    for k,v in old["catalog"].items():
        if k!="schemes" and new["catalog"].get(k)!=v:raise ValueError("nonadditive catalog change: "+k)
    if set(new["catalog"])!=set(old["catalog"]):raise ValueError("catalog envelope changed")
    added={}
    for scheme,s in old["catalog"]["schemes"].items():
        n=new["catalog"]["schemes"][scheme]
        if {k:v for k,v in s.items() if k!="fields"}!={k:v for k,v in n.items() if k!="fields"}:
            raise ValueError("existing scheme changed")
        if any(n["fields"].get(k)!=v for k,v in s["fields"].items()):raise ValueError("existing field changed")
        fields=sorted(set(n["fields"])-set(s["fields"]))
        if fields:
            # New required fields are not additive to an existing population.
            if any(n["fields"][f].get("required") or n["fields"][f].get("required_when") for f in fields):
                raise ValueError("new requirement needs migration")
            count=view.query(PREFIX+"SELECT (COUNT(?id) AS ?n) WHERE { ?id sf:scheme "+str(Literal(scheme))+" }")
            added[scheme]={"fields":fields,"existing_entries":int(count[0]["n"].value)}
    for family in ("actions","views","templates"):
        if any(new[family].get(k)!=v for k,v in old[family].items()):raise ValueError("existing "+family+" changed")
    return {"base_generation":view.generation,"base_digest":digest(old),"candidate_digest":digest(new),
            "added_fields":added,"added_schemes":sorted(set(new["catalog"]["schemes"])-set(old["catalog"]["schemes"])),
            "added_actions":sorted(set(new["actions"])-set(old["actions"])),
            "added_views":sorted(set(new["views"])-set(old["views"])),
            "added_templates":sorted(set(new["templates"])-set(old["templates"]))}


def amend(db,new,review,*,actor,reason):
    if not actor.strip() or not reason.strip():raise ValueError("actor and reason required")
    with db.read() as r:
        if review_amendment(r,new)!=review:raise Conflict("amendment review stale")
    with db.transaction(actor=actor,message=reason,expected_generation=review["base_generation"]) as tx:
        tx.set_values(PROFILE,DEFINITION,[canonical(new)])
        tx.set_values(PROFILE,DIGEST,[digest(new)])
        checks(tx,new)
