"""Bounded reconciliation of additive, historically anchored profile amendments.

No generic JSON merge, migrations, or automatic authorization.
"""
from copy import deepcopy
import json
from pyoxigraph import Literal, NamedNode
from simple_substrate import Conflict, NS, entity_iri
from .concurrent import historical_hash
from .runtime import PROFILE, DEFINITION, digest, canonical, validate_profile


def additive_paths(base, extension):
    """Return atomic added declarations; reject edits/removals and policy changes."""
    def preserved(before, after, path):
        if not isinstance(after, dict):
            raise Conflict("nonadditive profile change: " + "/".join(path))
        for key, value in before.items():
            if key not in after or canonical(value) != canonical(after[key]):
                raise Conflict("nonadditive profile change: " + "/".join((*path, key)))

    def envelope(before, after, expandable, path):
        if not isinstance(after, dict) or set(before) != set(after):
            raise Conflict("profile envelope changed: " + "/".join(path))
        preserved({k: v for k, v in before.items() if k not in expandable}, after, path)

    envelope(base, extension, {"catalog", "actions", "views", "templates"}, ())
    envelope(base["catalog"], extension["catalog"], {"schemes"}, ("catalog",))
    schemes = base["catalog"]["schemes"]
    incoming = extension["catalog"]["schemes"]
    if not isinstance(incoming, dict):
        raise Conflict("invalid scheme declarations")
    added = {}
    root = ("catalog", "schemes")
    for name, scheme in schemes.items():
        if name not in incoming:
            raise Conflict("nonadditive profile change: " + "/".join((*root, name)))
        nxt = incoming[name]
        envelope(scheme, nxt, {"fields"}, (*root, name))
        fields, extra = scheme["fields"], nxt["fields"]
        preserved(fields, extra, (*root, name, "fields"))
        for key in sorted(set(extra) - set(fields)):
            spec = extra[key]
            if spec.get("required") or spec.get("required_when"):
                raise Conflict("new requirement needs migration: " + key)
            added[(*root, name, "fields", key)] = spec
    for name in sorted(set(incoming) - set(schemes)):
        added[(*root, name)] = incoming[name]
    for family in ("actions", "views", "templates"):
        before, after = base[family], extension[family]
        preserved(before, after, (family,))
        for name in sorted(set(after) - set(before)):
            added[(family, name)] = after[name]
    return added


def reconcile_profiles(authored, incoming, current):
    """Three-way additive declaration union with explicit dispositions."""
    wanted = additive_paths(authored, incoming)
    if not wanted:
        raise Conflict("empty authored amendment")
    intervening = additive_paths(authored, current)
    combined = deepcopy(current)
    dispositions = []
    for path, value in sorted(wanted.items()):
        if path in intervening:
            if canonical(value) != canonical(intervening[path]):
                raise Conflict("incompatible profile additions: " + "/".join(path))
            disposition = "already-present"
        else:
            parent = combined
            for part in path[:-1]:
                parent = parent[part]
            parent[path[-1]] = deepcopy(value)
            disposition = "add"
        dispositions.append({"path": list(path), "disposition": disposition})
    validate_profile(combined)
    return combined, {
        "format": 1,
        "authored_profile": digest(authored),
        "incoming_profile": digest(incoming),
        "integration_profile": digest(current),
        "candidate_profile": digest(combined),
        "incoming": dispositions,
        "intervening": [list(path) for path in sorted(intervening)],
    }


def historical_profile(view, base, actual):
    """Prove exact authored ancestry and recover the historical definition."""
    if (not isinstance(base, dict) or set(base) != set(actual)
            or base["format"] != 1 or base["schema"] != NS
            or type(base["generation"]) is not int
            or not 1 <= base["generation"] < actual["generation"]):
        raise Conflict("invalid authored descriptor for reconciliation")
    n = base["generation"]
    if str(view.commit(n).id) != base["head"]:
        raise Conflict("inspected head is not an ancestor")
    h, profiles = historical_hash(view, n)
    if h != base["sha256"] or profiles != {str(Literal(base["profile"]))}:
        raise Conflict("inspected snapshot does not match native history")
    subject, predicate = entity_iri(PROFILE), NamedNode(DEFINITION)
    values = set(view.values(PROFILE, DEFINITION))
    for generation in range(view.generation, n, -1):
        change = view.changes(generation)
        for triple in change.added:
            if triple.subject == subject and triple.predicate == predicate:
                values.remove(triple.object)
        for triple in change.removed:
            if triple.subject == subject and triple.predicate == predicate:
                values.add(triple.object)
    if len(values) != 1:
        raise Conflict("historical profile definition is ambiguous")
    p = json.loads(next(iter(values)).value)
    if digest(p) != base["profile"]:
        raise Conflict("historical profile definition does not match inspected digest")
    return p


def reconcile_amendment(view, c, actual, current):
    """Only pure additive amendments and first use of a new scheme (create)."""
    authored = historical_profile(view, c["base"], actual)
    incoming = c["profile"]
    combined, account = reconcile_profiles(authored, incoming, current)
    action = c["action"]
    if action is not None:
        if not isinstance(action, dict) or set(action) != {"name", "inputs"}:
            raise Conflict("invalid amendment action")
        name = action["name"]
        spec = incoming["actions"].get(name)
        if (spec is None or name in authored["actions"] or spec["operation"] != "create"
                or spec["scheme"] in authored["catalog"]["schemes"]):
            raise Conflict("stale amendment action must create in a newly introduced scheme")
        for field in incoming["catalog"]["schemes"][spec["scheme"]]["fields"].values():
            if field["kind"] == "reference":
                for target in field["targets"]:
                    if canonical(incoming["catalog"]["schemes"].get(target)) != canonical(combined["catalog"]["schemes"].get(target)):
                        raise Conflict("reference target scheme changed: " + target)
    elif digest(combined) == digest(current):
        raise Conflict("amendment already satisfied; no new native transition")
    return combined, account



def reconcile_create_intent(authored, current, c):
    """Prove bounded grammar compatibility, not semantic equivalence.

    Check the entire action source scheme, its allowed reference target
    schemes and any guarded schemes, not just individual supplied fields.
    Intervening declarations may be added only; policy remains unchanged.
    """
    intervening = additive_paths(authored, current)
    name = c["action"]["name"]
    a = authored["actions"].get(name)
    if a is None or a["operation"] != "create":
        raise Conflict("profile extension requires an authored create action")
    if canonical(a) != canonical(current["actions"].get(name)):
        raise Conflict("authored action declaration changed")
    before = authored["catalog"]["schemes"]
    after = current["catalog"]["schemes"]
    scheme = a["scheme"]
    scope = {scheme} | {g["scheme"] for g in c["requires"]}
    for spec in before[scheme]["fields"].values():
        if spec["kind"] == "reference":
            scope.update(spec["targets"])
    for name_ in sorted(scope):
        if name_ not in before or canonical(before[name_]) != canonical(after.get(name_)):
            raise Conflict("action or guard scheme changed: " + name_)
    return {"format": 1, "authored_profile": digest(authored),
            "integration_profile": digest(current), "action": name,
            "unchanged_schemes": sorted(scope),
            "intervening": [list(path) for path in sorted(intervening)]}
