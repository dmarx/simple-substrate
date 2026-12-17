# luria_sdk/native_checks.py
"""Checks as native entries with status and lifecycle (DEC-003).

A scheme declaring "native_checks": true holds check entries. Each entry
carries a query, an expectation, a severity and a status. A transaction is
governed by the base's Active check entries plus any entry the transaction
itself activates, so retiring a check never escapes it and a new check
governs its own filing. Severity "advisory" observes without blocking.
"""
from pyoxigraph import Literal
from .runtime import PREFIX, field, uid, load

DEFINITION_FIELDS = ("query", "expect", "severity")
EXPECT = {"empty", "nonempty", "true", "false"}
SEVERITY = {"blocking", "advisory"}


def check_schemes(*profiles):
    return sorted({n for p in profiles for n, s in p["catalog"]["schemes"].items() if s.get("native_checks")})


def _vocabulary(fields, key, allowed=None, needs=frozenset()):
    s = fields.get(key)
    if (not s or s["kind"] != "vocabulary" or s["many"] or not s.get("closed")
            or (allowed is not None and not set(s["terms"]) <= allowed) or not needs <= set(s["terms"])):
        raise ValueError("native check field: " + key)


def validate_scheme(scheme):
    if scheme["native_checks"] is not True:raise ValueError("native_checks must be true")
    fields = scheme["fields"]
    q = fields.get("query")
    if not q or q["kind"] != "text" or q["many"]:raise ValueError("native check field: query")
    _vocabulary(fields, "expect", allowed=EXPECT)
    _vocabulary(fields, "severity", allowed=SEVERITY, needs=SEVERITY)
    _vocabulary(fields, "status", needs={"Active"})
    for k in DEFINITION_FIELDS + ("status",):
        if fields[k].get("derived") or fields[k].get("source") or "default" in fields[k]:
            raise ValueError("native check field must be stored: " + k)


def validate_action(a):
    op = a["operation"]
    if op == "create":
        supplied = set(a.get("required", [])) | set(a.get("fixed", {}))
        if not {*DEFINITION_FIELDS, "status"} <= supplied:
            raise ValueError("native check create must supply query, expect, severity and status")
    elif op == "set-field":
        if a["field"] in DEFINITION_FIELDS:
            raise ValueError("native check definitions are immutable; supersede with a new check")
        if a["field"] == "status" and "to" not in a:
            raise ValueError("native check status changes need a fixed target")
    elif op == "insert-intermediary":
        raise ValueError("native check schemes do not take intermediaries")


def validate(p):
    schemes = p["catalog"]["schemes"]
    for s in schemes.values():
        if "native_checks" in s:validate_scheme(s)
    native = set(check_schemes(p))
    for a in p["actions"].values():
        if a.get("scheme") in native:validate_action(a)


def _value(view, id, key):
    v = view.values(id, field(key))
    if len(v) != 1:raise ValueError("native check lacks a unique " + key)
    return next(iter(v)).value


def active(view, schemes):
    """Base Active check entries, ordered by identity."""
    if not schemes:return []
    values = " ".join(str(Literal(s)) for s in schemes)
    rows = view.query(PREFIX + "SELECT ?id WHERE { VALUES ?scheme { " + values + " } ?id sf:scheme ?scheme ; <"
                      + field("status") + "> \"Active\" }")
    rules = []
    for id in sorted((uid(row["id"]) for row in rows), key=str):
        rules.append({"check": str(id), **{k: _value(view, id, k) for k in DEFINITION_FIELDS}})
    return rules


def governing(view, p, plan=None):
    """Base Active checks plus any check this plan activates (id None if new)."""
    schemes = check_schemes(load(view), p)
    rules = active(view, schemes)
    if not plan or plan.get("scheme") not in schemes:return rules
    a = plan["action"]
    if a["operation"] == "create" and plan["prepared"].get("status") == ["Active"]:
        rules.append({"check": None, **{k: plan["prepared"][k][0] for k in DEFINITION_FIELDS}})
    elif a["operation"] == "set-field" and a["field"] == "status" and plan["prepared"] == ["Active"]:
        id = plan["id"]
        rules.append({"check": str(id), **{k: _value(view, id, k) for k in DEFINITION_FIELDS}})
    return rules


def register(tx, rules):
    """Enforce blocking checks; observe advisory ones."""
    for c in rules:tx.check(c["query"], expect=c["expect"] if c["severity"] == "blocking" else None)
