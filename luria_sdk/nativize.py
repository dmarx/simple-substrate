# luria_sdk/nativize.py
"""Bounded migration: move profile checks onto native check entries (DEC-003).

Each named profile check is removed only if an Active native check entry in
the base has the identical query and expectation, blocking for an enforced
check and advisory for an observed (expect null) one. The governing
constraint set is therefore unchanged; only where it lives changes.
"""
from copy import deepcopy
from uuid import UUID
from .runtime import load, digest
from .native_checks import active, check_schemes


def nativize_profile(old, migration):
    if set(migration) != {"kind", "checks"} or migration["kind"] != "nativize-checks":
        raise ValueError("invalid nativize descriptor")
    mapping = migration["checks"]
    if not isinstance(mapping, dict) or not mapping:raise ValueError("nativize requires named checks")
    names = [c.get("name") for c in old.get("checks", [])]
    for name, entry in mapping.items():
        if name not in names:raise ValueError("unknown profile check: " + str(name))
        if names.count(name) != 1:raise ValueError("ambiguous profile check name: " + name)
        if not isinstance(entry, str) or str(UUID(entry)) != entry:raise ValueError("entry must be a canonical UUID")
    if len(set(mapping.values())) != len(mapping):raise ValueError("one native entry per profile check")
    p = deepcopy(old)
    p["checks"] = [c for c in p["checks"] if c.get("name") not in mapping]
    return p


def plan_nativize(view, new, migration):
    old = load(view)
    if new != nativize_profile(old, migration):raise ValueError("candidate profile differs from bounded migration")
    native = {c["check"]: c for c in active(view, check_schemes(old))}
    for name, entry in sorted(migration["checks"].items()):
        rule = next(c for c in old["checks"] if c.get("name") == name)
        target = native.get(entry)
        if target is None:raise ValueError("not an Active native check: " + entry)
        severity = "advisory" if rule["expect"] is None else "blocking"
        expect_ok = rule["expect"] is None or target["expect"] == rule["expect"]
        if target["query"] != rule["query"] or not expect_ok or target["severity"] != severity:
            raise ValueError("native check does not match profile check: " + name)
    return {"kind": "nativize-checks", "base_generation": view.generation,
            "base_digest": digest(old), "candidate_digest": digest(new), "migration": migration,
            "retired_profile_checks": sorted(migration["checks"])}
