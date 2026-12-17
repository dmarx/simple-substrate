# scripts/test_label_actions.py
"""Display labels as ordinary data: set directly, or reallocated by an action.

A set-field action on a label field may declare allocate_label: invoked with
only an entry, it assigns the next free label from that allocator against the
current base, in the same transaction, so the relabel never passes through
an unlabeled state. Labels stay optional; the project's checks decide.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from luria_sdk import install, invoke, intent, preview
from luria_sdk.runtime import validate_profile, load
from simple_substrate import Store

ALLOC = {"field": "code", "prefix": "DEC-", "width": 3}
PROFILE = {"format": 1, "checks": [
    {"name": "duplicate-code", "expect": "empty", "query":
     "PREFIX sf: <urn:luria:surface:v1:> SELECT ?code WHERE { ?a <urn:luria:surface:v1:field/code> ?code . "
     "?b <urn:luria:surface:v1:field/code> ?code . FILTER(?a != ?b) }"}],
    "catalog": {"schemes": {"ITEM": {"title": "Item", "fields": {
        "code": {"kind": "text", "many": False}, "alias": {"kind": "text", "many": False}}}}},
    "actions": {
        "add": {"operation": "create", "scheme": "ITEM", "allocate_label": ALLOC, "inputs": []},
        "add-legacy": {"operation": "create", "scheme": "ITEM", "inputs": ["code"], "required": ["code"]},
        "relabel": {"operation": "set-field", "scheme": "ITEM", "field": "code", "allocate_label": ALLOC},
        "set-label": {"operation": "set-field", "scheme": "ITEM", "field": "code"}},
    "views": {"codes": {"parameters": {"role": ["reader"]}, "template": "codes", "query":
        "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?ref ?code WHERE { #PARAMETERS "
        "?id <urn:luria:surface:v1:field/code> ?code . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?code"}},
    "templates": {"codes": "{% for e in entries %}{{ e.fields.code }} {% endfor %}"}}
ACTOR = "Test fixture"


def rejected(fn, expect):
    try:
        fn()
    except Exception as e:  # noqa: BLE001 - message is the contract here
        assert expect in str(e), (expect, str(e))
        return
    raise AssertionError("expected refusal: " + expect)


def codes(db):
    with db.read() as r:
        return preview(r, "codes", {"role": "reader"})["text"].split()


def entry(db, name, inputs):
    id = invoke(db, name, {"title": "t", "body": "b", **inputs}, actor=ACTOR, reason="fixture")
    return str(id)


def main():
    validate_profile(PROFILE)
    for bad, expect in (
            ({**PROFILE["actions"]["relabel"], "field": "alias"}, "label allocation"),
            ({**PROFILE["actions"]["relabel"], "to": "DEC-001"}, "label allocation"),
            ({"operation": "link", "scheme": "ITEM", "field": "code", "allocate_label": ALLOC}, "")):
        p = {**PROFILE, "actions": {**PROFILE["actions"], "bad": bad}}
        rejected(lambda: validate_profile(p), expect)
    with TemporaryDirectory() as t, Store(Path(t) / "db") as db:
        install(db, PROFILE, actor=ACTOR)
        first = entry(db, "add", {})
        legacy_a = entry(db, "add-legacy", {"code": "PROP-001"})
        legacy_b = entry(db, "add-legacy", {"code": "PROP-002"})
        assert codes(db) == ["DEC-001", "PROP-001", "PROP-002"], codes(db)
        # Reallocation needs only the entry; the label comes from the allocator.
        invoke(db, "relabel", {"entry": legacy_a}, actor=ACTOR, reason="drop legacy prefix")
        invoke(db, "relabel", {"entry": legacy_b}, actor=ACTOR, reason="drop legacy prefix")
        assert codes(db) == ["DEC-001", "DEC-002", "DEC-003"], codes(db)
        rejected(lambda: invoke(db, "relabel", {"entry": legacy_a, "value": "X"}, actor=ACTOR, reason="x"),
                 "invalid field edit inputs")
        # A canonical label is reallocated too when asked: always the next free one.
        invoke(db, "relabel", {"entry": first}, actor=ACTOR, reason="explicit")
        assert codes(db) == ["DEC-002", "DEC-003", "DEC-004"], codes(db)
        # Direct setting is ordinary data, guarded only by the project's checks.
        invoke(db, "set-label", {"entry": first, "value": "DEC-001"}, actor=ACTOR, reason="restore")
        assert codes(db) == ["DEC-001", "DEC-002", "DEC-003"], codes(db)
        rejected(lambda: invoke(db, "set-label", {"entry": first, "value": "DEC-002"}, actor=ACTOR, reason="dup"),
                 "candidate check failed")
        # Relabel is a set-field: a rebasing intent must guard the label it replaces.
        from luria_sdk.concurrent import verify_intent
        with db.read() as r:
            from luria_sdk.runtime import digest
            base = {"format": 1, "schema": "urn:simple-substrate:v3:", "generation": r.generation,
                    "head": str(r.commit(r.generation).id), "profile": digest(load(r)), "sha256": "0" * 64}
            c = intent(base, actor=ACTOR, reason="r", action="relabel", inputs={"entry": first}, rebase=True)
            rejected(lambda: verify_intent(r, c, base), "exact field precondition")
    print("LABEL_ACTIONS_OK")



if __name__ == "__main__":
    main()
