"""Bounded exact-base mediation of required plural typed references.

One explicitly authored intermediary per source entry, retaining all original
evidence targets and retired assertion identities. No automatic interpretation,
arbitrary profile edits, kernel changes, or general migration language.
"""
from copy import deepcopy
from uuid import UUID, uuid5
from pyoxigraph import Literal
from simple_substrate import Conflict
from .runtime import (PREFIX, EX, DIGEST, INDEX, predicate, uid, load, digest,
                      field, values, check_target, check_conditions, live_links,
                      next_label, validate_profile, stage_action)


def name(value):
    if not isinstance(value, str) or not value.isascii() or not value.isidentifier():
        raise ValueError("expected identifier")
    return value


def reference_checks(scheme, key, targets):
    """Compile the declared endpoint types and requiredness, not a path rule."""
    pred = "<" + predicate(key) + ">"
    source = str(Literal(scheme))
    allowed = ", ".join(str(Literal(t)) for t in targets)
    prefix = "typed-" + scheme + "-" + key
    pattern = "?id sf:scheme " + source + " . "
    edge = "?a a ss:Assertion ; ss:source ?id ; ss:predicate " + pred + " ; ss:target ?target . "
    return [
        {"name": prefix + "-required", "expect": "empty", "query":
         PREFIX + "SELECT ?id WHERE { " + pattern + "FILTER NOT EXISTS { " + edge + "} }"},
        {"name": prefix + "-target", "expect": "empty", "query":
         PREFIX + "SELECT ?id ?a WHERE { " + pattern + edge +
         "FILTER(NOT EXISTS { ?target sf:scheme ?type . FILTER(?type IN (" + allowed +
         ")) } || EXISTS { ?target sf:scheme ?other . FILTER(?other NOT IN (" + allowed + ")) }) }"},
    ]


def mediation_profile(old, m):
    if set(m) != {"kind", "source", "old_field", "ground_field", "bridge",
                  "evidence_field", "definition", "create_action", "actions", "entries"}:
        raise ValueError("invalid mediation descriptor")
    source, oldkey, ground, bridge, evidence = [name(m[k]) for k in
        ("source", "old_field", "ground_field", "bridge", "evidence_field")]
    p = deepcopy(old)
    schemes = p["catalog"]["schemes"]
    if bridge in schemes or ground == oldkey or ground in schemes[source]["fields"]:
        raise ValueError("mediation requires a new scheme and grounding field")
    if any(ground in s["fields"] for s in schemes.values()):
        raise ValueError("grounding relation already declared")
    fields = schemes[source]["fields"]
    oldspec = fields[oldkey]
    if oldspec["kind"] != "reference" or not oldspec["many"] or not oldspec.get("required"):
        raise ValueError("expected a required plural reference")
    if oldspec.get("required_when") or oldspec.get("forbidden_when") or oldspec.get("derived") or oldspec.get("source"):
        raise ValueError("conditional or derived source field requires broader migration")
    if any(oldkey == spec.get(k, {}).get("on") for spec in fields.values()
           for k in ("required_when", "forbidden_when")):
        raise ValueError("source field is used by a condition")
    definition = deepcopy(m["definition"])
    bf = definition["fields"]
    es = bf[evidence]
    if (es["kind"] != "reference" or not es["many"] or not es.get("required")
            or es["targets"] != oldspec["targets"]):
        raise ValueError("intermediary evidence must retain the original reference type")
    if any(spec.get("derived") or spec.get("source") or
           (spec["kind"] == "reference" and key != evidence) for key, spec in bf.items()):
        raise ValueError("unsupported intermediary fields")
    if ground in bf:
        raise ValueError("intermediary cannot declare the new grounding relation")
    schemes[bridge] = definition
    del fields[oldkey]
    fields[ground] = {"kind": "reference", "many": True, "required": True,
                      "targets": [bridge], "label": "Grounded in"}
    changed = []
    for action, a in p["actions"].items():
        if a["scheme"] != source:
            continue
        if a["operation"] == "create":
            if oldkey not in a["inputs"] or oldkey not in a.get("required", []):
                raise ValueError("source create action does not require the old reference")
            for k in ("inputs", "required"):
                a[k] = [ground if f == oldkey else f for f in a[k]]
            changed.append(action)
        elif a.get("field") == oldkey:
            if a["operation"] not in ("link", "replace-link", "retire-link"):
                raise ValueError("unsupported old reference action")
            a["field"] = ground
            changed.append(action)
    for action, a in m["actions"].items():
        if action in p["actions"]:
            raise ValueError("new action collides")
        if a["scheme"] != bridge and not (a["scheme"] == source and a.get("field") == ground
                and a["operation"] in ("link", "replace-link", "retire-link")):
            raise ValueError("unrelated action in mediation")
        p["actions"][action] = deepcopy(a)
    create = p["actions"][m["create_action"]]
    if create["scheme"] != bridge or create["operation"] != "create" or evidence not in create.get("required", []):
        raise ValueError("intermediary create action must require evidence")
    if not create.get("allocate_label") or create["allocate_label"]["field"] != "code":
        raise ValueError("intermediary requires allocated display labels")
    # Keep final-state enforcement for low-level writes as well as action typing.
    rules = reference_checks(source, ground, [bridge]) + reference_checks(bridge, evidence, es["targets"])
    rules += [
        {"name": "retired-" + source + "-" + oldkey, "expect": "empty", "query":
         PREFIX + "SELECT ?a WHERE { ?id sf:scheme " + str(Literal(source)) +
         " . ?a a ss:Assertion ; ss:source ?id ; ss:predicate <" + predicate(oldkey) + "> . }"},
        {"name": "typed-" + source + "-" + ground + "-source", "expect": "empty", "query":
         PREFIX + "SELECT ?a WHERE { ?a a ss:Assertion ; ss:source ?id ; ss:predicate <" +
         predicate(ground) + "> . FILTER NOT EXISTS { ?id sf:scheme " + str(Literal(source)) + " } }"},
    ]
    existing = {r.get("name") for r in p.get("checks", [])}
    if any(r["name"] in existing for r in rules):
        raise ValueError("check name collision")
    p["checks"] = p.get("checks", []) + rules
    validate_profile(p)
    return p, sorted(changed)


def plan_mediation(view, new, m):
    old = load(view)
    expected, changed = mediation_profile(old, m)
    if new != expected:
        raise ValueError("candidate profile differs from bounded mediation")
    source, oldkey, bridge, evidence = (m[k] for k in ("source", "old_field", "bridge", "evidence_field"))
    rows = view.query(PREFIX + "SELECT ?id WHERE { ?id sf:scheme " + str(Literal(source)) + " }")
    population = sorted(str(uid(r["id"])) for r in rows)
    if not population or set(population) != set(m["entries"]):
        raise Conflict("mediation requires explicit coverage of the entire source population")
    create = new["actions"][m["create_action"]]
    bf = new["catalog"]["schemes"][bridge]["fields"]
    alloc = create["allocate_label"]
    occupied = {r["label"].value for r in view.query(PREFIX + "SELECT ?label WHERE { ?id <" +
                field(alloc["field"]) + "> ?label }")}
    plans = []
    identities = set()
    for source_id in population:
        item = m["entries"][source_id]
        if set(item) != {"id", "assertions", "inputs"}:
            raise ValueError("invalid authored intermediary")
        identity = str(UUID(item["id"]))
        if identity != item["id"] or identity in identities:
            raise ValueError("duplicate or noncanonical intermediary identity")
        identities.add(identity)
        links = sorted(live_links(view, UUID(source_id), oldkey), key=lambda r: int(r["n"].value))
        assertions = [str(uid(r["a"])) for r in links]
        if not links or sorted(assertions) != sorted(item["assertions"]):
            raise Conflict("original assertion set differs: " + source_id)
        targets = [str(uid(r["t"])) for r in links]
        for t in targets:
            check_target(view, bf[evidence], t)
        inputs = deepcopy(item["inputs"])
        if evidence in inputs or not {"title", "body"} <= set(inputs):
            raise ValueError("author must supply title/body; evidence comes from exact old assertions")
        if any(not isinstance(inputs[k], str) or not inputs[k].strip() for k in ("title", "body")):
            raise ValueError("nonempty title/body required")
        inputs[evidence] = targets
        if set(inputs) - ({"title", "body"} | set(create["inputs"])) or not set(create["required"]) <= set(inputs):
            raise ValueError("invalid intermediary inputs")
        raw = {**create.get("fixed", {}), **{k: v for k, v in inputs.items() if k not in ("title", "body")}}
        label = next_label(alloc, occupied)
        occupied.add(label)
        raw[alloc["field"]] = label
        if any(spec.get("required") and key not in raw for key, spec in bf.items()):
            raise ValueError("intermediary missing required field")
        check_conditions(bf, raw)
        prepared = {k: values(bf[k], v) for k, v in raw.items()}
        plans.append({"source": source_id, "id": identity, "assertions": assertions,
                      "targets": targets, "inputs": inputs, "prepared": prepared, "code": label})
    return {"kind": m["kind"], "base_generation": view.generation, "base_digest": digest(old),
            "candidate_digest": digest(new), "migration": m, "affected_entries": population,
            "changed_actions": changed, "intermediaries": plans,
            "preserves": ["source identity", "source material", "source standing", "historical assertions"],
            "dependency_limit": "One authored intermediary per source; external query semantics require review."}


def stage_mediation(tx, plan, actor):
    p = load(tx)
    m = plan["migration"]
    a = p["actions"][m["create_action"]]
    fields = p["catalog"]["schemes"][m["bridge"]]["fields"]
    for row in plan["intermediaries"]:
        namespace = UUID(row["id"])
        counter = 0
        def allocate():
            nonlocal counter
            counter += 1
            return namespace if counter == 1 else uuid5(namespace, "mediation/" + str(counter))
        identity = stage_action(tx, p, {"action": a, "scheme": m["bridge"], "fields": fields,
            "inputs": row["inputs"], "prepared": row["prepared"]}, actor, allocate)
        for old in row["assertions"]:
            tx.retire(UUID(old))
        ground = tx.connect(UUID(row["source"]), predicate(m["ground_field"]), identity, id=allocate())
        tx.set_values(ground, INDEX, [0])
        tx.set_values(ground, DIGEST, [digest(p)])
        for old in row["assertions"]:
            tx.connect(ground, EX + "replaces", UUID(old), id=allocate())

def offer_mediation_profile(old, m):
    """Install typed optional paths and an advisory direct-edge witness.

    No reinterpretation or data rewriting. Preserve at least one ground.
    This is a bounded exact-base profile change, not a general amendment.
    """
    if m.get("kind") != "offer-reference-mediation" or m.get("entries") != {}:
        raise ValueError("advisory mediation does not rewrite entries")
    # Reuse the bounded declaration and action checks of the hard migration.
    # Insertion references the old field, so validate it after restoring it.
    base = deepcopy(m)
    insertion = {k:v for k,v in base["actions"].items() if v["operation"] == "insert-intermediary"}
    base["actions"] = {k:v for k,v in base["actions"].items() if k not in insertion}
    p, changed = mediation_profile(old, base)
    source, direct, ground, bridge, evidence = (m[k] for k in
        ("source", "old_field", "ground_field", "bridge", "evidence_field"))
    fields = p["catalog"]["schemes"][source]["fields"]
    oldspec = deepcopy(old["catalog"]["schemes"][source]["fields"][direct])
    oldspec["required"] = False
    fields[direct] = oldspec
    fields[ground]["required"] = False
    for key, original in old["actions"].items():
        if original["scheme"] == source:
            action = p["actions"][key]
            if original["operation"] == "create":
                action["inputs"] = list(original["inputs"]) + [ground]
                action["required"] = [f for f in original["required"] if f != direct]
            elif original.get("field") == direct:
                p["actions"][key] = deepcopy(original)
    for key, action in insertion.items():
        if key in p["actions"] or action["scheme"] != source or action["field"] != direct or action["incoming"] != ground or action["outgoing"] != evidence or action["create"] != m["create_action"]:
            raise ValueError("insertion declaration differs from mediation")
        p["actions"][key] = action
    # The hard profile removed the old relation and required the new one.
    # Replace only these newly generated rules, never existing policy checks.
    rules = p["checks"][len(old.get("checks", [])):]
    excluded = {"typed-"+source+"-"+ground+"-required", "retired-"+source+"-"+direct}
    rules = [rule for rule in rules if rule["name"] not in excluded]
    rules += reference_checks(source, direct, oldspec["targets"])[1:]
    pred = "<"+predicate(direct)+">"
    alt = "<"+predicate(ground)+">"
    scope = "?id sf:scheme "+str(Literal(source))+" . "
    rules += [
        {"name":"grounded-"+source, "expect":"empty", "query":
         PREFIX+"SELECT ?id WHERE { "+scope+
         "FILTER NOT EXISTS { ?a a ss:Assertion ; ss:source ?id ; ss:predicate ?rel . FILTER(?rel IN ("+pred+", "+alt+")) } }"},
        {"name":"opportunity-"+source+"-"+direct, "expect":None, "query":
         PREFIX+"SELECT ?a ?id ?target WHERE { "+scope+"?a a ss:Assertion ; ss:source ?id ; ss:predicate "+pred+" ; ss:target ?target . } ORDER BY ?a"},
    ]
    names = [r.get("name") for r in old.get("checks", []) + rules]
    if len(names) != len(set(names)):
        raise ValueError("check name collision")
    p["checks"] = old.get("checks", []) + rules
    validate_profile(p)
    return p, changed


def plan_offer_mediation(view, new, m):
    old = load(view)
    expected, changed = offer_mediation_profile(old, m)
    if new != expected:
        raise ValueError("candidate profile differs from advisory mediation")
    rows = view.query(PREFIX+"SELECT ?id WHERE { ?id sf:scheme "+str(Literal(m["source"]))+" }")
    return {"kind":m["kind"], "base_generation":view.generation, "base_digest":digest(old),
            "candidate_digest":digest(new), "migration":m, "affected_entries":sorted(str(uid(row["id"])) for row in rows),
            "changed_actions":changed, "preserves":["all existing graph assertions", "material", "standing"],
            "dependency_limit":"Profile-only typed alternatives; direct evidence remains valid and advisory."}
