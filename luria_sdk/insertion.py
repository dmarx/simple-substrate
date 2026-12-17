"""Configured subdivision of one exact live typed assertion.

No domain ontology or automatic interpretation. The source and target are
derived from the selected assertion; the intermediary is authored material.
"""
from uuid import UUID
from simple_substrate import Assertion, Conflict, entity_iri
from .runtime import (EX, INDEX, DIGEST, predicate, digest, uid, entry_scheme,
                      check_target, live_links, effective_fields, check_conditions)


def validate_insertion(p, a):
    schemes = p["catalog"]["schemes"]
    fields = schemes[a["scheme"]]["fields"]
    if set(a) - {"operation", "scheme", "field", "incoming", "outgoing", "create", "label"}:
        raise ValueError("unknown insertion declaration field")
    if a["field"] == a["incoming"]:
        raise ValueError("insertion currently requires distinct source relation fields")
    create = p["actions"][a["create"]]
    if create["operation"] != "create":
        raise ValueError("insertion needs an intermediary create action")
    bridge = create["scheme"]
    bf = schemes[bridge]["fields"]
    old, incoming, outgoing = fields[a["field"]], fields[a["incoming"]], bf[a["outgoing"]]
    if any(s["kind"] != "reference" or s.get("derived") or s.get("source")
           for s in (old, incoming, outgoing)):
        raise ValueError("insertion requires writable typed references")
    if bridge not in incoming["targets"] or not set(old["targets"]) <= set(outgoing["targets"]):
        raise ValueError("insertion endpoint declarations incompatible")
    if a["outgoing"] not in create["inputs"] or a["outgoing"] in create.get("fixed", {}):
        raise ValueError("outgoing field must be a create input")
    # The incoming target UUID is allocated only during staging. Do not
    # pretend a condition on that not-yet-created identity can be evaluated.
    if any(spec.get(k, {}).get("on") in (a["field"], a["incoming"])
           for spec in fields.values() for k in ("required_when", "forbidden_when")):
        raise ValueError("conditions on rewritten references require broader planning")
    return create


def plan_insertion(r, p, a, inputs):
    from .runtime import plan_action
    create = validate_insertion(p, a)
    if set(inputs) != {"assertion", "intermediary"} or not isinstance(inputs["intermediary"], dict):
        raise ValueError("insertion requires exact assertion and intermediary inputs")
    previous = UUID(inputs["assertion"])
    old = r.entity(previous)
    if not isinstance(old, Assertion) or old.retired or old.predicate.value != predicate(a["field"]):
        raise Conflict("expected matching live assertion")
    entry_scheme(r, old.source, a["scheme"])
    fields = p["catalog"]["schemes"][a["scheme"]]["fields"]
    check_target(r, fields[a["field"]], str(old.target))
    direct = live_links(r, old.source, a["field"])
    if sum(row["a"] == entity_iri(previous) for row in direct) != 1:
        raise Conflict("selected assertion lacks unique indexed occurrence")
    remaining = [str(uid(row["t"])) for row in sorted(direct, key=lambda x:int(x["n"].value))
                 if row["a"] != entity_iri(previous)]
    if not remaining and fields[a["field"]].get("required"):
        raise ValueError("insertion would remove the required direct relation")
    incoming = live_links(r, old.source, a["incoming"])
    if incoming and not fields[a["incoming"]]["many"]:
        raise Conflict("incoming scalar relation already occupied")
    raw = effective_fields(r, old.source, fields)
    if remaining:
        raw[a["field"]] = remaining if fields[a["field"]]["many"] else remaining[0]
    else:
        raw.pop(a["field"], None)
    # Conditions on these reference values were excluded in declaration validation.
    existing = [str(uid(row["t"])) for row in incoming]
    raw[a["incoming"]] = existing + ["new-intermediary"] if fields[a["incoming"]]["many"] else "new-intermediary"
    check_conditions(fields, raw)
    if a["outgoing"] in inputs["intermediary"]:
        raise ValueError("outgoing endpoint is derived from selected assertion")
    authored = dict(inputs["intermediary"])
    outgoing = p["catalog"]["schemes"][create["scheme"]]["fields"][a["outgoing"]]
    authored[a["outgoing"]] = [str(old.target)] if outgoing["many"] else str(old.target)
    bridge = plan_action(r, p, a["create"], authored)
    for key, spec in bridge["fields"].items():
        if spec.get("required") and key not in bridge["prepared"]:
            raise ValueError("intermediary required field absent: " + key)
    return {"action":a, "source":old.source, "previous":previous, "bridge":bridge,
            "index":max((int(row["n"].value) for row in incoming), default=-1)+1}


def stage_insertion(tx, p, plan, actor, allocate):
    from .runtime import stage_action
    a = plan["action"]
    identity = stage_action(tx, p, plan["bridge"], actor, allocate)
    tx.retire(plan["previous"])
    edge = tx.connect(plan["source"], predicate(a["incoming"]), identity, id=allocate())
    tx.set_values(edge, INDEX, [plan["index"]])
    tx.set_values(edge, DIGEST, [digest(p)])
    tx.connect(edge, EX+"replaces", plan["previous"], id=allocate())
    return identity
