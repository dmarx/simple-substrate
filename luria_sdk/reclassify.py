"""Exact-base, field-compatible reclassification of one published entry.

The reviewer asserts a new classification, not equivalence of scheme meanings.
Preserve object, material, assertions, authored profile digest, standing and
display label. General field mapping, cross-record moves and query dependency
analysis are deliberately out of scope.
"""
from copy import deepcopy
from uuid import UUID
from pyoxigraph import Literal
from simple_substrate import Conflict, entity_iri
from .runtime import (EX, PREFIX, SCHEME, field, predicate, uid, load, digest,
                      effective_fields, check_conditions, values)


def reclassification_profile(old, migration):
    if set(migration) != {"kind", "entry", "from", "to"} or migration["kind"] != "reclassify-entry":
        raise ValueError("invalid reclassification descriptor")
    entry = migration["entry"]
    if not isinstance(entry, str) or str(UUID(entry)) != entry:
        raise ValueError("entry must be a canonical UUID")
    source, target = migration["from"], migration["to"]
    schemes = old["catalog"]["schemes"]
    if (not isinstance(source, str) or not isinstance(target, str)
            or source == target or source not in schemes or target not in schemes):
        raise ValueError("select distinct installed schemes")
    fields = schemes[source]["fields"]
    if fields != schemes[target]["fields"]:
        raise ValueError("field declarations differ; explicit mapping migration required")
    if any(s.get("derived") or s.get("source") for s in fields.values()):
        raise ValueError("derived or sourced fields require broader migration review")
    return deepcopy(old), []


def unique_scheme(view, id):
    stored = view.values(id, SCHEME)
    if len(stored) != 1:
        raise Conflict("entry lacks unique scheme")
    term = next(iter(stored))
    if not isinstance(term, Literal) or term != Literal(term.value):
        raise Conflict("expected plain scheme literal")
    return term.value


def plan_reclassification(view, new, migration):
    old = load(view)
    expected, _ = reclassification_profile(old, migration)
    if new != expected:
        raise ValueError("entry reclassification cannot change the profile")
    id = UUID(migration["entry"])
    source, target = migration["from"], migration["to"]
    if unique_scheme(view, id) != source:
        raise Conflict("reclassification source scheme differs")
    schemes = old["catalog"]["schemes"]
    fields = schemes[source]["fields"]

    # Fail closed on undeclared or reference-valued scalar SDK properties.
    scalar_fields = {field(k) for k, spec in fields.items() if spec["kind"] != "reference"}
    subject = str(entity_iri(id))
    rows = view.query(PREFIX + "SELECT DISTINCT ?p WHERE { " + subject +
                      " ?p ?v . FILTER(STRSTARTS(STR(?p), " + str(Literal(EX + "field/")) + ")) }")
    if any(row["p"].value not in scalar_fields for row in rows):
        raise Conflict("entry has undeclared scalar SDK fields")
    raw = effective_fields(view, id, fields)
    for k, spec in fields.items():
        if k in raw:
            values(spec, raw[k])
        elif spec.get("required"):
            raise ValueError("required field absent: " + k)
    check_conditions(fields, raw)

    # Only the current SDK typed-reference surface is validated here.
    # Native arbitrary relations retain their identity; their application
    # semantics, historical refs and external queries need separate review.
    links = view.query(PREFIX + "SELECT ?a ?s ?p ?t WHERE { "
                       "?a a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t . "
                       "FILTER(?s = " + subject + " || ?t = " + subject + ") "
                       "FILTER(STRSTARTS(STR(?p), " + str(Literal(EX + "relation/")) + ")) }")
    witnesses = []
    for row in links:
        s, t = uid(row["s"]), uid(row["t"])
        s_scheme = target if s == id else unique_scheme(view, s)
        t_scheme = target if t == id else unique_scheme(view, t)
        if s_scheme not in schemes or t_scheme not in schemes:
            raise Conflict("unknown scheme in incident SDK reference")
        specs = {predicate(k): spec for k, spec in schemes[s_scheme]["fields"].items()
                 if spec["kind"] == "reference"}
        spec = specs.get(row["p"].value)
        if spec is None or t_scheme not in spec["targets"]:
            raise Conflict("incident typed reference incompatible with target scheme: " + str(uid(row["a"])))
        witnesses.append({"assertion": str(uid(row["a"])), "source": str(s),
                          "predicate": row["p"].value, "target": str(t),
                          "candidate_source_scheme": s_scheme,
                          "candidate_target_scheme": t_scheme})

    return {"kind": "reclassify-entry", "base_generation": view.generation,
            "base_digest": digest(old), "candidate_digest": digest(new),
            "migration": migration, "affected_entries": [str(id)],
            "incident_typed_references": sorted(witnesses, key=lambda w: w["assertion"]),
            "preserves": ["identity", "label", "standing", "authored-profile-digest", "material", "assertions"],
            "dependency_limit": "Current incident SDK typed references only; reviewer must assess semantic applicability, arbitrary native relations, external queries, historical captures and view selection."}


def stage_reclassification(tx, plan):
    m = plan["migration"]
    tx.set_values(UUID(m["entry"]), SCHEME, [m["to"]])
