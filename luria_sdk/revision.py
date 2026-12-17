"""Bounded schema evolution: closed scalar term rename, label reallocation, compatible entry reclassification or check nativization.

This is not general schema migration. Existing meaning is not inferred.
The reviewer asserts that the new name is the intended replacement.
Existing checks and queries must be reviewed separately if dependent.
"""
from copy import deepcopy
from uuid import UUID
from pyoxigraph import Literal
from simple_substrate import Conflict
from .runtime import (load, validate_profile, digest, field, uid, PREFIX, scalar)
from .relabel import label_profile, plan_relabel, stage_relabel
from .mediate import mediation_profile, plan_mediation, stage_mediation, offer_mediation_profile, plan_offer_mediation
from .reclassify import reclassification_profile, plan_reclassification, stage_reclassification


def expected_profile(old,migration):
    if migration.get("kind")=="nativize-checks":
        from .nativize import nativize_profile
        return nativize_profile(old,migration),[]
    if migration.get("kind")=="offer-reference-mediation":
        return offer_mediation_profile(old,migration)
    if migration.get("kind")=="mediate-reference":
        return mediation_profile(old,migration)
    if migration.get("kind")=="reclassify-entry":
        return reclassification_profile(old,migration)
    if migration.get("kind")=="reallocate-labels":
        return label_profile(old,migration)
    if set(migration)!={"scheme","field","from","to"}:raise ValueError("invalid migration descriptor")
    scheme,key,source,target=(migration[k] for k in ("scheme","field","from","to"))
    if not all(isinstance(v,str) and v.strip() for v in (scheme,key,source,target)):
        raise ValueError("migration requires nonempty names")
    if source==target:raise ValueError("unchanged term")
    p=deepcopy(old)
    spec=p["catalog"]["schemes"][scheme]["fields"][key]
    if spec["kind"]!="vocabulary" or spec["many"] or not spec["closed"] or spec.get("derived") or spec.get("source"):
        raise ValueError("only writable closed scalar vocabulary supported")
    terms=spec["terms"]
    if not isinstance(terms,dict) or source not in terms or target in terms:
        raise ValueError("rename requires existing term and unused target")
    # Free-form metadata, conditional requirements, query/template code and
    # defaults can encode dependencies. Do not attempt to rewrite them.
    # Conservative textual screening is not semantic dependency analysis.
    # Only explicitly enumerated occurrences below are rewritten.
    terms[target]=terms.pop(source)
    if spec.get("default")==source:spec["default"]=target
    elif isinstance(spec.get("default"),list) and source in spec["default"]:
        raise ValueError("list default requires separate migration")
    changed=[]
    for name,a in p["actions"].items():
        if a["scheme"]!=scheme:continue
        before=deepcopy(a)
        if a["operation"]=="create" and a.get("fixed",{}).get(key)==source:a["fixed"][key]=target
        if a["operation"]=="set-field" and a["field"]==key:
            if a.get("to")==source:a["to"]=target
            if "from" in a:a["from"]=[target if v==source else v for v in a["from"]]
        if a!=before:changed.append(name)
    # Fail on explicit old-term references outside the rewritten slots,
    # including metadata. This is deliberately conservative and cannot
    # detect computed or indirect dependencies.
    import json
    if source in json.dumps(p,ensure_ascii=False,sort_keys=True):
        raise ValueError("remaining old-term reference requires explicit broader migration")
    validate_profile(p)
    return p,sorted(changed)


def plan_revision(view,new,migration):
    if migration.get("kind")=="nativize-checks":
        from .nativize import plan_nativize
        return plan_nativize(view,new,migration)
    if migration.get("kind")=="offer-reference-mediation":
        return plan_offer_mediation(view,new,migration)
    if migration.get("kind")=="mediate-reference":
        return plan_mediation(view,new,migration)
    if migration.get("kind")=="reclassify-entry":
        return plan_reclassification(view,new,migration)
    if migration.get("kind")=="reallocate-labels":
        return plan_relabel(view,new,migration)
    old=load(view)
    expected,changed=expected_profile(old,migration)
    if new!=expected:raise ValueError("candidate profile differs from bounded migration")
    scheme,key,source,target=(migration[k] for k in ("scheme","field","from","to"))
    spec=old["catalog"]["schemes"][scheme]["fields"][key]
    pred="<"+field(key)+">"
    q=PREFIX+"SELECT ?id ?value WHERE { ?id sf:scheme "+str(Literal(scheme))+" ; "+pred+" ?value }"
    rows=view.query(q)
    seen=set();affected=[]
    for row in rows:
        id=str(uid(row["id"]))
        if id in seen:raise Conflict("ambiguous scalar field during migration")
        seen.add(id)
        value=row["value"]
        if not isinstance(value,Literal) or value!=Literal(value.value):raise Conflict("expected plain vocabulary literal")
        scalar(spec,value.value)
        if value.value==source:affected.append(id)
    return {"kind":"rename-scalar-vocabulary-term","base_generation":view.generation,
            "base_digest":digest(old),"candidate_digest":digest(new),"migration":migration,
            "affected_entries":sorted(affected),"existing_values":len(rows),"changed_actions":changed,
            "dependency_limit":"Direct text screening only; reviewer must assess indirect semantic dependencies."}


def stage_revision(tx,plan,actor=None):
    if plan["kind"] in ("offer-reference-mediation","nativize-checks"):
        return
    if plan["kind"]=="mediate-reference":
        return stage_mediation(tx,plan,actor)
    if plan["kind"]=="reclassify-entry":
        return stage_reclassification(tx,plan)
    if plan["kind"]=="reallocate-labels":
        return stage_relabel(tx,plan)
    m=plan["migration"]
    for id in plan["affected_entries"]:
        tx.set_values(UUID(id),field(m["field"]),[m["to"]])
