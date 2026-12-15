"""Bounded deterministic reallocation using an installed create allocator."""
from copy import deepcopy
import json
from uuid import UUID
from pyoxigraph import Literal, NamedNode
from simple_substrate import Conflict, NS, entity_iri
from .runtime import load, validate_profile, digest, field, uid, PREFIX, next_label


def label_profile(old,migration):
    """Keep the selected allocator; explicitly retire competing label-writing creates."""
    if set(migration)!={"kind","action","retire_actions"} or migration["kind"]!="reallocate-labels":
        raise ValueError("invalid reallocation descriptor")
    name=migration["action"]
    retired=migration["retire_actions"]
    if not isinstance(name,str) or not isinstance(retired,list) or not all(isinstance(k,str) for k in retired) or len(set(retired))!=len(retired):
        raise ValueError("invalid allocator or retired actions")
    a=old["actions"].get(name)
    if not a or a["operation"]!="create" or "allocate_label" not in a:
        raise ValueError("select an installed create allocator")
    key=a["allocate_label"]["field"]
    p=deepcopy(old)
    for k in retired:
        candidate=p["actions"].get(k)
        if (not candidate or k==name or candidate["scheme"]!=a["scheme"] or candidate["operation"]!="create"
            or not (key in candidate.get("inputs",[]) or key in candidate.get("fixed",{}) or candidate.get("allocate_label",{}).get("field")==key)):
            raise ValueError("retire only competing label-writing creates of the selected scheme")
        del p["actions"][k]
    for k in retired:
        if json.dumps(k,ensure_ascii=False) in json.dumps(p,ensure_ascii=False,sort_keys=True):
            raise ValueError("remaining reference to retired action")
    validate_profile(p)
    return p,sorted(retired)


def canonical_label(value,spec):
    prefix=spec["prefix"]
    if value is None or not value.startswith(prefix):return False
    suffix=value[len(prefix):]
    return (suffix.isascii() and suffix.isdigit() and int(suffix)>0
            and suffix==str(int(suffix)).zfill(spec["width"]))


def creation_generations(view,ids):
    """Find first object creation in immutable native history, not label history."""
    wanted={entity_iri(UUID(id)):id for id in ids}
    created={}
    rdf_type=NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
    object_type=NamedNode(NS+"Object")
    for generation in range(1,view.generation+1):
        for triple in view.changes(generation).added:
            if triple.subject in wanted and triple.predicate==rdf_type and triple.object==object_type:
                id=wanted[triple.subject]
                if id in created:raise Conflict("ambiguous object creation history")
                created[id]=generation
    if set(created)!=set(ids):raise Conflict("missing object creation history")
    return created


def plan_relabel(view,new,migration):
    old=load(view)
    expected,retired=label_profile(old,migration)
    if new!=expected:raise ValueError("candidate profile differs from bounded reallocation")
    action=old["actions"][migration["action"]]
    scheme=action["scheme"]
    spec=action["allocate_label"]
    key=spec["field"]
    pred="<"+field(key)+">"
    rows=view.query(PREFIX+"SELECT ?id ?label WHERE { ?id sf:scheme "+str(Literal(scheme))+" . OPTIONAL { ?id "+pred+" ?label } }")
    labels={}
    for row in rows:
        id=str(uid(row["id"]))
        if id in labels:raise Conflict("ambiguous scalar label")
        label=row["label"]
        if label is not None and (not isinstance(label,Literal) or label!=Literal(label.value)):
            raise Conflict("expected plain label literal")
        labels[id]=None if label is None else label.value
    selected={id for id,value in labels.items() if not canonical_label(value,spec)}
    if not selected and not retired:raise ValueError("no labels or actions to change")
    # Logically clear selected fields while planning; no unlabeled committed state.
    excluded={entity_iri(UUID(id)) for id in selected}
    occupied={row["label"].value for row in view.query(PREFIX+"SELECT ?id ?label WHERE { ?id "+pred+" ?label }") if row["id"] not in excluded}
    created=creation_generations(view,selected) if selected else {}
    changes=[]
    for id in sorted(selected,key=lambda id:(created[id],id)):
        label=next_label(spec,occupied)
        occupied.add(label)
        changes.append({"entry":id,"creation_generation":created[id],"old":labels[id],"new":label})
    return {"kind":"reallocate-labels","base_generation":view.generation,
            "base_digest":digest(old),"candidate_digest":digest(new),"migration":migration,
            "scheme":scheme,"field":key,"allocator":spec,
            "order":"native-object-creation-generation-then-uuid",
            "labels":changes,"affected_entries":[row["entry"] for row in changes],
            "retired_actions":retired,
            "dependency_limit":"Direct text screening only; reviewer must assess indirect and external label/action references."}


def stage_relabel(tx,plan):
    for row in plan["labels"]:
        tx.set_values(UUID(row["entry"]),field(plan["field"]),[row["new"]])
