"""Experimental schema-driven action and view interpreter; no domain ontology."""
import json
from hashlib import sha256
from uuid import UUID, uuid4
from urllib.parse import quote
from jinja2 import DictLoader, StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
from pyoxigraph import Literal
from simple_substrate import NS, entity_iri, Conflict, Assertion, MaterialReference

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
    from .native_checks import validate
    validate(p)
    schemes=p["catalog"]["schemes"]
    for name,a in p["actions"].items():
        fields=schemes[a["scheme"]]["fields"]
        if a["operation"]=="create":
            if set(a["inputs"])&set(a.get("fixed",{})):raise ValueError("input/fixed overlap")
            if not set(a.get("required",[]))<=set(a["inputs"]):raise ValueError("unknown required input")
            selected=set(a["inputs"])|set(a.get("fixed",{}))
            if "allocate_label" in a:
                spec=a["allocate_label"]
                if set(spec)!={"field","prefix","width"} or spec["field"] in selected or not isinstance(spec["prefix"],str) or not spec["prefix"] or type(spec["width"]) is not int or not 1<=spec["width"]<=12:raise ValueError("invalid label allocation")
                f=fields[spec["field"]]
                if f["kind"]!="text" or f["many"]:raise ValueError("label must be a scalar text field")
                selected.add(spec["field"])
        elif a["operation"] in ("link","retire-link","replace-link"):
            selected={a["field"]}
            if fields[a["field"]]["kind"]!="reference":raise ValueError("link action needs reference")
        elif a["operation"]=="insert-intermediary":
            from .insertion import validate_insertion
            validate_insertion(p,a)
            selected=set()
        elif a["operation"]=="set-field":
            selected={a["field"]}
            spec=fields[a["field"]]
            if spec["kind"]=="reference":raise ValueError("use link lifecycle for references")
            if "from" in a:
                if spec["many"] or not isinstance(a["from"],list) or not a["from"]:
                    raise ValueError("from requires nonempty scalar transition list")
                for old in a["from"]:scalar(spec,old)
            if "to" in a:values(spec,a["to"])
            if "allocate_label" in a:
                # Reallocation: the value comes from the allocator, never an input.
                alloc=a["allocate_label"]
                if (set(alloc)!={"field","prefix","width"} or alloc["field"]!=a["field"] or "to" in a
                    or not isinstance(alloc["prefix"],str) or not alloc["prefix"]
                    or type(alloc["width"]) is not int or not 1<=alloc["width"]<=12
                    or spec["kind"]!="text" or spec["many"]):
                    raise ValueError("invalid label allocation: reallocation sets its own scalar text label field")
        elif a["operation"]=="revise-body":
            selected=set()
        else:raise ValueError("unknown operation")
        if "allocate_label" in a and a["operation"] not in ("create","set-field"):raise ValueError("label allocation requires create or set-field")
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


def checks(tx,p,rules=()):
    """Profile checks, then governing native check entries (see native_checks)."""
    for c in p.get("checks",[]):tx.check(c["query"],expect=c["expect"])
    from .native_checks import register
    register(tx,rules)


def native(view,p,plan=None):
    from .native_checks import governing
    return governing(view,p,plan)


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


def entry_scheme(r,id,scheme):
    if r.values(id,SCHEME)!=frozenset([Literal(scheme)]):raise ValueError("source scheme mismatch")


def live_links(r,source,name):
    return r.query(PREFIX+"SELECT ?a ?t ?n WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(source))+" ; ss:predicate <"+predicate(name)+"> ; ss:target ?t ; sf:index ?n }")


def effective_fields(r,id,fields):
    """Action-local effective values, not a complete legacy evaluator."""
    raw={}
    for name,spec in fields.items():
        if spec.get("derived") or spec.get("source"):continue
        if spec["kind"]=="reference":
            rows=live_links(r,id,name)
            v=[str(uid(row["t"])) for row in sorted(rows,key=lambda row:int(row["n"].value))]
            if not v:continue
            if not spec["many"] and len(v)!=1:raise Conflict("ambiguous scalar reference")
            raw[name]=v if spec["many"] else v[0]
        else:
            v=r.values(id,field(name))
            if len(v)>1:raise Conflict("ambiguous field")
            if not v:
                default=spec.get("default")
                if default is not None:
                    raw[name]=default if spec["many"] or not isinstance(default,list) else default[0]
                continue
            v=next(iter(v)).value
            raw[name]=json.loads(v) if spec["many"] else int(v) if spec["kind"]=="integer" else v
    return raw


def check_conditions(fields,raw):
    for k,spec in fields.items():
        if spec.get("derived") or spec.get("source"):continue
        if k in raw and condition_holds(spec,"forbidden_when",raw):raise ValueError("forbidden field: "+k)
        if condition_holds(spec,"required_when",raw) and k not in raw:raise ValueError("conditional field required: "+k)


def next_label(spec,occupied):
    """Shared allocator over the occupied label namespace."""
    prefix=spec["prefix"]
    numbers=[]
    for v in occupied:
        suffix=v[len(prefix):]
        if v.startswith(prefix) and suffix.isascii() and suffix.isdigit():numbers.append(int(suffix))
    return prefix+str(max(numbers,default=0)+1).zfill(spec["width"])


def allocate_label(r,spec):
    """Project-selected human label, assigned against current serialized base."""
    rows=r.query(PREFIX+"SELECT ?label WHERE { ?id <"+field(spec["field"])+"> ?label }")
    return next_label(spec,(row["label"].value for row in rows))


def plan_action(r,p,name,inputs):
    """Validate an invocation against a coherent base and chosen profile."""
    if name not in p["actions"]:raise ValueError("unknown action: "+name)
    a=p["actions"][name];scheme=a["scheme"];fields=p["catalog"]["schemes"][scheme]["fields"]
    if a["operation"]=="insert-intermediary":
        from .insertion import plan_insertion
        return plan_insertion(r,p,a,inputs)
    if a["operation"]=="create":
        supplied=set(inputs)
        if not {"title","body"}<=supplied or not set(a.get("required",[]))<=supplied:
            raise ValueError("missing action input")
        if supplied-({"title","body"}|set(a["inputs"])):raise ValueError("unknown action input")
        if not all(isinstance(inputs[k],str) and inputs[k].strip() for k in ("title","body")):
            raise ValueError("title/body required")
        raw={**a.get("fixed",{}),**{k:v for k,v in inputs.items() if k not in ("title","body")}}
        if "allocate_label" in a:
            spec=a["allocate_label"];raw[spec["field"]]=allocate_label(r,spec)
        prepared={k:values(fields[k],v) for k,v in raw.items()}
        check_conditions(fields,raw)
        for k,vs in prepared.items():
            if fields[k]["kind"]=="reference":
                for target in vs:check_target(r,fields[k],target)
    elif a["operation"]=="link":
        if set(inputs)!={"source","target"}:raise ValueError("link requires source and target")
        source,target=UUID(inputs["source"]),UUID(inputs["target"])
        entry_scheme(r,source,scheme)
        spec=fields[a["field"]];check_target(r,spec,str(target))
        rows=live_links(r,source,a["field"])
        if (rows and not spec["many"]) or any(row["t"]==entity_iri(target) for row in rows):
            raise Conflict("reference cardinality or duplicate target")
        index=max((int(row["n"].value) for row in rows),default=-1)+1
        raw=effective_fields(r,source,fields)
        raw[a["field"]]=[str(uid(row["t"])) for row in rows]+[str(target)] if spec["many"] else str(target)
        check_conditions(fields,raw)
    elif a["operation"] in ("retire-link","replace-link"):
        replace=a["operation"]=="replace-link"
        if set(inputs)!=({"assertion","target"} if replace else {"assertion"}):raise ValueError("invalid relation correction inputs")
        previous=UUID(inputs["assertion"]);old=r.entity(previous)
        if not isinstance(old,Assertion) or old.retired or old.predicate.value!=predicate(a["field"]):
            raise Conflict("expected matching live assertion")
        source=old.source;entry_scheme(r,source,scheme)
        rows=live_links(r,source,a["field"])
        indexes=[int(row["n"].value) for row in rows if row["a"]==entity_iri(previous)]
        if len(indexes)!=1:raise Conflict("missing or ambiguous occurrence index")
        index=indexes[0]
        spec=fields[a["field"]]
        if replace:
            target=UUID(inputs["target"]);check_target(r,spec,str(target))
            if any(row["t"]==entity_iri(target) for row in rows):raise Conflict("duplicate or unchanged target")
        raw=effective_fields(r,source,fields)
        remaining=[str(target) if row["a"]==entity_iri(previous) else str(uid(row["t"])) for row in sorted(rows,key=lambda row:int(row["n"].value)) if replace or row["a"]!=entity_iri(previous)]
        if remaining:raw[a["field"]]=remaining if spec["many"] else remaining[0]
        else:
            raw.pop(a["field"],None)
            if spec.get("required"):raise ValueError("required relation cannot be withdrawn")
        check_conditions(fields,raw)
    elif a["operation"]=="set-field":
        fixed="to" in a or "allocate_label" in a
        if set(inputs)!=({"entry"} if fixed else {"entry","value"}):raise ValueError("invalid field edit inputs")
        id=UUID(inputs["entry"]);entry_scheme(r,id,scheme)
        key=a["field"];spec=fields[key];raw=effective_fields(r,id,fields)
        if "from" in a and raw.get(key) not in a["from"]:raise Conflict("transition source not allowed")
        # Allocated against the current base like create, so replay is deterministic.
        value=a["to"] if "to" in a else allocate_label(r,a["allocate_label"]) if "allocate_label" in a else inputs["value"]
        prepared=values(spec,value)
        if raw.get(key)==value:raise Conflict("unchanged field")
        raw[key]=value;check_conditions(fields,raw)
    elif a["operation"]=="revise-body":
        if set(inputs)!={"entry","reference","body"}:raise ValueError("revision requires entry, current reference and body")
        id=UUID(inputs["entry"]);entry_scheme(r,id,scheme)
        previous=UUID(inputs["reference"]);ref=r.entity(previous)
        if not isinstance(ref,MaterialReference) or ref.retired or ref.owner!=id or ref.role.value!=BODY:
            raise Conflict("expected current body reference")
        rows=r.query(PREFIX+"SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "+str(entity_iri(id))+" ; ss:role sf:body }")
        if len(rows)!=1 or uid(rows[0]["ref"])!=previous:raise Conflict("body is missing or ambiguous")
        if not isinstance(inputs["body"],str) or not inputs["body"].strip():raise ValueError("nonempty body required")
        if r.material(previous).text==inputs["body"]:raise Conflict("unchanged body")
    else:raise ValueError("unsupported action")
    plan={"action":a,"scheme":scheme,"fields":fields,"inputs":inputs}
    op=a["operation"]
    if op=="create":plan["prepared"]=prepared
    elif op=="link":plan.update(source=source,target=target,index=index)
    elif op=="replace-link":plan.update(source=source,target=target,index=index,previous=previous)
    elif op=="retire-link":plan["previous"]=previous
    elif op=="set-field":plan.update(id=id,prepared=prepared)
    else:plan.update(id=id,previous=previous)
    return plan


def stage_action(tx,p,plan,actor,allocate=uuid4):
    """Stage one planned action; caller owns policy and transaction."""
    a=plan["action"]
    if a["operation"]=="insert-intermediary":
        from .insertion import stage_insertion
        return stage_insertion(tx,p,plan,actor,allocate)
    scheme=plan["scheme"];fields=plan["fields"];inputs=plan["inputs"]
    op=a["operation"]
    if op=="create":
        id=tx.create(id=allocate())
        tx.set_values(id,SCHEME,[scheme]);tx.set_values(id,TITLE,[inputs["title"]])
        tx.set_values(id,DIGEST,[digest(p)])
        tx.attach(id,BODY,tx.introduce(inputs["body"],actor,id=allocate()),id=allocate())
        for k,vs in sorted(plan["prepared"].items()):
            spec=fields[k]
            if spec["kind"]=="reference":
                for i,v in enumerate(vs):
                    edge=tx.connect(id,predicate(k),UUID(v),id=allocate())
                    tx.set_values(edge,INDEX,[i])
                    tx.set_values(edge,DIGEST,[digest(p)])
            else:
                tx.set_values(id,field(k),[canonical(vs) if spec["many"] else vs[0]])
    elif op in ("link","replace-link"):
        if op=="replace-link":tx.retire(plan["previous"])
        id=tx.connect(plan["source"],predicate(a["field"]),plan["target"],id=allocate())
        tx.set_values(id,INDEX,[plan["index"]]);tx.set_values(id,DIGEST,[digest(p)])
        if op=="replace-link":tx.connect(id,EX+"replaces",plan["previous"],id=allocate())
    elif op=="retire-link":
        id=plan["previous"];tx.retire(id)
    elif op=="set-field":
        id=plan["id"];vs=plan["prepared"]
        tx.set_values(id,field(a["field"]),[canonical(vs) if fields[a["field"]]["many"] else vs[0]])
    else:
        tx.retire(plan["previous"])
        id=tx.attach(plan["id"],BODY,tx.introduce(inputs["body"],actor,id=allocate()),id=allocate())
        tx.set_values(id,DIGEST,[digest(p)])
        tx.connect(id,EX+"replaces",plan["previous"],id=allocate())
    return id


def invoke(db,name,inputs,*,actor,reason):
    if not actor.strip() or not reason.strip():raise ValueError("actor and reason required")
    with db.read() as r:
        p=load(r);generation=r.generation
        plan=plan_action(r,p,name,inputs);rules=native(r,p,plan)
    with db.transaction(actor=actor,message=reason,expected_generation=generation) as tx:
        id=stage_action(tx,p,plan,actor)
        checks(tx,p,rules)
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
        entry={"reference":str(ref),"text":view.material(ref).text}
        # Other projected variables (e.g. priority, standing) reach templates
        # as plain strings; views selecting only ?ref render unchanged.
        extra={k:(v.value if isinstance(v,Literal) else str(v)) for k,v in row.items() if k!="ref" and v is not None}
        if extra:entry["fields"]=extra
        entries.append(entry)
    env=SandboxedEnvironment(loader=DictLoader(p["templates"]),undefined=StrictUndefined,autoescape=False)
    text=env.get_template(v["template"]).render(entries=entries,parameters=params)
    return {"view":name,"parameters":params,"generation":view.generation,"digest":digest(p),
            "entries":entries,"text":text}


def capture(db,name,params,*,actor):
    with db.read() as r:
        p=load(r);result=preview(r,name,params);rules=native(r,p)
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
        checks(tx,p,rules)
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
        rules=native(r,new)
    with db.transaction(actor=actor,message=reason,expected_generation=review["base_generation"]) as tx:
        tx.set_values(PROFILE,DEFINITION,[canonical(new)])
        tx.set_values(PROFILE,DIGEST,[digest(new)])
        checks(tx,new,rules)
