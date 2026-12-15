"""Bounded concurrent authoring. No implicit rebase or authorization.

The immutable draft records the inspected descriptor. Native review is
always tied to the actual integration head. For small trusted snapshots
we verify the historical inspected hash by reversing native deltas.
"""
from uuid import UUID,uuid4,uuid5
from hashlib import sha256
from pyoxigraph import Literal,NamedNode
from simple_substrate import Conflict,NS,entity_iri
from .runtime import (load,digest,field,effective_fields,entry_scheme,PROFILE,DIGEST)


class Blocked(Conflict):
    """A well-formed intent awaits a declared committed dependency."""


def canonical_uuid(value):
    result=str(UUID(value))
    if result!=value:raise ValueError("noncanonical UUID")
    return result


def first_identity(id):
    """Permanent first allocated identity (e.g. a create action's entry).

    For actions that allocate no entity, this is not their result.
    """
    return uuid5(UUID(str(id)),"surface-operation/1")


def intent(base,*,actor,reason,action,inputs,depends_on=(),requires=(),rebase=False,allow_profile_extension=False,id=None):
    c={"format":3,"id":str(uuid4() if id is None else UUID(str(id))),
       "base":base,"actor":actor,"reason":reason,"action":{"name":action,"inputs":inputs},
       "profile":None,"depends_on":list(depends_on),"requires":list(requires),"rebase":rebase}
    if type(allow_profile_extension) is not bool:raise ValueError("invalid profile extension opt-in")
    if allow_profile_extension:c["allow_profile_extension"]=True
    validate(c)
    return c


def validate(c):
    keys={"format","id","base","actor","reason","action","profile","depends_on","requires","rebase"}
    if "allow_profile_extension" in c:
        keys.add("allow_profile_extension")
        if c["allow_profile_extension"] is not True or c.get("rebase") is not True:
            raise ValueError("profile extension requires explicit rebase opt-in")
    if set(c)!=keys or c["format"]!=3:
        raise ValueError("unsupported concurrent intent")
    id=canonical_uuid(c["id"])
    if c["profile"] is not None:raise ValueError("schema changes require exact-base contribution")
    if not all(isinstance(c[k],str) and c[k].strip() for k in ("actor","reason")):raise ValueError("actor and reason required")
    a=c["action"]
    if not isinstance(a,dict) or set(a)!={"name","inputs"} or not isinstance(a["name"],str) or not a["name"] or not isinstance(a["inputs"],dict):
        raise ValueError("invalid action")
    deps=c["depends_on"]
    if not isinstance(deps,list) or len(set(deps))!=len(deps) or id in deps:raise ValueError("invalid dependencies")
    for d in deps:canonical_uuid(d)
    if type(c["rebase"]) is not bool or not isinstance(c["requires"],list):raise ValueError("invalid preconditions")
    if deps and not c["rebase"]:raise ValueError("dependencies require explicit rebase permission")
    seen=set()
    for g in c["requires"]:
        if not isinstance(g,dict) or set(g)!={"entry","scheme","field","equals"}:raise ValueError("invalid field precondition")
        canonical_uuid(g["entry"])
        if not all(isinstance(g[k],str) and g[k] for k in ("scheme","field")):raise ValueError("invalid guard field")
        key=(g["entry"],g["scheme"],g["field"])
        if key in seen:raise ValueError("duplicate field precondition")
        seen.add(key)
    b=c["base"]
    if not isinstance(b,dict) or set(b)!={"format","schema","generation","head","profile","sha256"} or b["format"]!=1 or b["schema"]!=NS or type(b["generation"]) is not int or b["generation"]<1:raise ValueError("invalid inspected descriptor")
    canonical_uuid(b["head"])
    for key in ("profile","sha256"):
        if not isinstance(b[key],str) or len(b[key])!=64 or any(ch not in "0123456789abcdef" for ch in b[key]):raise ValueError("invalid inspected digest")


def historical_hash(view,number):
    """Exact old snapshot bytes from native domain deltas and history.

    Full scan/reverse reconstruction, for the small portable-record path.
    No new journal or historical SPARQL semantics.
    """
    domain={tuple(str(row[k]) for k in ("s","p","o")) for row in view.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o }")}
    history=[]
    for row in view.query("SELECT ?s ?p ?o ?g WHERE { GRAPH ?g { ?s ?p ?o } }"):
        g=row["g"].value
        if g==NS+"history":
            subject=row["s"].value
            if not subject.startswith(NS+"commit/"):raise Conflict("unknown history subject")
            n=int(subject.removeprefix(NS+"commit/"))
        elif g.startswith(NS+"delta/"):
            n,kind=g.removeprefix(NS+"delta/").split("/")
            n=int(n)
            if kind not in ("add","remove"):raise Conflict("unknown history delta kind")
        else:raise Conflict("unknown named graph in portable history")
        if n<=number:history.append(" ".join(str(row[k]) for k in ("s","p","o","g"))+" .\n")
    def triples(items):return {(str(t.subject),str(t.predicate),str(t.object)) for t in items}
    for n in range(view.generation,number,-1):
        change=view.changes(n);added=triples(change.added);removed=triples(change.removed)
        if not added<=domain or removed&domain:raise Conflict("native history does not reverse cleanly")
        domain.difference_update(added);domain.update(removed)
    meta=str(NamedNode(NS+"store"));pred=str(NamedNode(NS+"generation"))
    domain.remove((meta,pred,str(Literal(view.generation))))
    domain.add((meta,pred,str(Literal(number))))
    profile_terms={o for s,p,o in domain if s==str(entity_iri(PROFILE)) and p==str(NamedNode(DIGEST))}
    lines=[" ".join(row)+" .\n" for row in domain]+history
    return sha256("".join(sorted(lines)).encode("utf-8")).hexdigest(),profile_terms


def verify_intent(view,c,actual):
    validate(c)
    base=c["base"]
    account=None
    extension=c.get("allow_profile_extension",False)
    changed_profile=base["profile"]!=actual["profile"]
    if base!=actual:
        if not c["rebase"]:raise Conflict("contribution base differs; rebase not permitted")
        if extension and changed_profile:
            # The historical-profile proof includes the exact snapshot hash.
            # Import locally: reconciliation uses historical_hash above.
            from .reconciliation import historical_profile, reconcile_create_intent
            authored=historical_profile(view,base,actual)
            account=reconcile_create_intent(authored,load(view),c)
        else:
            n=base["generation"]
            if n>=actual["generation"] or str(view.commit(n).id)!=base["head"]:raise Conflict("inspected head is not an ancestor")
            h,profiles=historical_hash(view,n)
            if h!=base["sha256"] or profiles!={str(Literal(base["profile"]))}:raise Conflict("inspected snapshot does not match native history")
    if changed_profile and not extension:raise Conflict("inspected profile differs; explicit new authorship required")
    p=load(view)
    name=c["action"]["name"];a=p["actions"].get(name)
    if not a:raise ValueError("unknown action: "+name)
    if extension and a["operation"]!="create":raise Conflict("profile extension opt-in supports create actions only")
    inputs=c["action"]["inputs"]
    # A scalar/list write is never last-writer-wins across heads. Require
    # the inspected field value even on the original base when opted in.
    if c["rebase"] and a["operation"]=="set-field":
        key=(inputs.get("entry"),a["scheme"],a["field"])
        if not any((g["entry"],g["scheme"],g["field"])==key for g in c["requires"]):
            raise ValueError("rebasing set-field requires an exact field precondition")
    for g in c["requires"]:
        spec=p["catalog"]["schemes"][g["scheme"]]["fields"][g["field"]]
        if spec.get("derived") or spec.get("source"):raise ValueError("cannot guard derived/sourced field")
    missing=[d for d in c["depends_on"] if view.find_commit(UUID(d)) is None]
    if missing:raise Blocked("awaiting committed dependencies: "+", ".join(missing))
    for g in c["requires"]:
        id=UUID(g["entry"]);entry_scheme(view,id,g["scheme"])
        fields=p["catalog"]["schemes"][g["scheme"]]["fields"]
        if effective_fields(view,id,fields).get(g["field"])!=g["equals"]:raise Conflict("field precondition failed: "+g["entry"]+" "+g["field"])
    return account


def review_difference(previous,current):
    """Conservative comparison; no implied authorization of a new review."""
    if previous.get("contribution_sha256")!=current.get("contribution_sha256"):raise Conflict("reviews describe different intentions")
    keys=("identity","amendment","action","candidate_profile","delta","checks","eligible","profile_reconciliation")
    changed=[k for k in keys if previous.get(k)!=current.get(k)]
    return {"previous_base":previous["base"],"current_base":current["base"],
            "changed":changed,"materially_changed":bool(changed),
            "fresh_authorization_required":previous!=current}
