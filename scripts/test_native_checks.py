# scripts/test_native_checks.py
"""Checks as native entries with status and lifecycle (DEC-003, WS-015).

A scheme declaring native_checks holds check entries. A transaction is
governed by the profile's JSON checks, the base's Active check entries, and
any check entry the transaction itself activates. Retiring a check therefore
cannot violate it, and a new check governs its own filing.
"""
from pathlib import Path
from tempfile import TemporaryDirectory

from luria_sdk import install, invoke, contribution, revision_contribution, review, apply, snapshot, load, intent, review_difference
from luria_sdk.runtime import validate_profile, PREFIX, field
from simple_substrate import Store

SF = "urn:luria:surface:v1:"
CHECK_FIELDS = {
    "code": {"kind": "text", "many": False},
    "query": {"kind": "text", "many": False},
    "expect": {"kind": "vocabulary", "many": False, "closed": True, "terms": {"empty": {}, "nonempty": {}}},
    "severity": {"kind": "vocabulary", "many": False, "closed": True, "terms": {"blocking": {}, "advisory": {}}},
    "status": {"kind": "vocabulary", "many": False, "closed": True,
               "terms": {"Proposed": {}, "Active": {}, "Superseded": {}, "Retired": {}}},
    "supersedes": {"kind": "reference", "many": True, "targets": ["CHECK"]}}
PROFILE = {"format": 1, "checks": [],
    "catalog": {"schemes": {
        "ITEM": {"title": "Item", "fields": {"tag": {"kind": "text", "many": False}}},
        "CHECK": {"title": "Check", "native_checks": True, "fields": CHECK_FIELDS}}},
    "actions": {
        "add": {"operation": "create", "scheme": "ITEM", "inputs": ["tag"]},
        "define-check": {"operation": "create", "scheme": "CHECK", "fixed": {"status": "Active"},
                         "inputs": ["query", "expect", "severity", "supersedes"],
                         "required": ["query", "expect", "severity"],
                         "allocate_label": {"field": "code", "prefix": "CHK-", "width": 3}},
        "propose-check": {"operation": "create", "scheme": "CHECK", "fixed": {"status": "Proposed"},
                          "inputs": ["query", "expect", "severity"], "required": ["query", "expect", "severity"]},
        "adopt-check": {"operation": "set-field", "scheme": "CHECK", "field": "status", "from": ["Proposed"], "to": "Active"},
        "retire-check": {"operation": "set-field", "scheme": "CHECK", "field": "status", "from": ["Active"], "to": "Retired"},
        "supersede-check": {"operation": "set-field", "scheme": "CHECK", "field": "status", "from": ["Active"], "to": "Superseded"}},
    "views": {}, "templates": {}}
ACTOR = "Test fixture"
UNTAGGED = PREFIX + "SELECT ?id WHERE { ?id sf:scheme \"ITEM\" . FILTER NOT EXISTS { ?id <" + field("tag") + "> ?t } }"
RETIRED = PREFIX + "SELECT ?id WHERE { ?id <" + field("status") + "> \"Retired\" }"


def rejected(fn, expect):
    try:
        fn()
    except Exception as e:  # noqa: BLE001 - message is the contract here
        assert expect in str(e), (expect, str(e))
        return
    raise AssertionError("expected refusal: " + expect)


def act(db, name, inputs):
    return str(invoke(db, name, inputs, actor=ACTOR, reason="fixture"))


def item(db, **tag):
    return act(db, "add", {"title": "t", "body": "b", **tag})


def check(db, query, severity="blocking", name="define-check", **more):
    return act(db, name, {"title": "c", "body": "why", "query": query, "expect": "empty", "severity": severity, **more})


def variant(**changes):
    p = {**PROFILE, "catalog": {"schemes": {**PROFILE["catalog"]["schemes"]}}, "actions": {**PROFILE["actions"]}}
    for k, v in changes.items():
        if k == "fields":
            p["catalog"]["schemes"]["CHECK"] = {**p["catalog"]["schemes"]["CHECK"], "fields": v}
        else:
            p["actions"][k] = v
    return p


def profile_validation():
    validate_profile(PROFILE)
    fields = {k: v for k, v in CHECK_FIELDS.items() if k != "severity"}
    rejected(lambda: validate_profile(variant(fields=fields)), "native check field: severity")
    rejected(lambda: validate_profile(variant(fields={**CHECK_FIELDS, "expect": {**CHECK_FIELDS["expect"], "terms": {"maybe": {}}}})),
             "native check field: expect")
    rejected(lambda: validate_profile(variant(**{"edit-query": {"operation": "set-field", "scheme": "CHECK", "field": "query"}})),
             "native check definitions are immutable")
    rejected(lambda: validate_profile(variant(**{"free-status": {"operation": "set-field", "scheme": "CHECK", "field": "status"}})),
             "native check status changes need a fixed target")
    rejected(lambda: validate_profile(variant(**{"half": {"operation": "create", "scheme": "CHECK", "inputs": ["query"]}})),
             "native check create must supply")


def lifecycle(db):
    item(db)  # untagged item before any check exists
    rejected(lambda: check(db, UNTAGGED), "candidate check failed")  # a new check governs its own filing
    item_tagged = item(db, tag="x")
    # Advisory checks observe but do not block.
    advisory = check(db, UNTAGGED, severity="advisory")
    item(db)
    # Blocking check over tagged items only; then it governs later filings.
    tagged = PREFIX + "SELECT ?id WHERE { ?id <" + field("tag") + "> \"forbidden\" }"
    blocker = check(db, tagged)
    rejected(lambda: item(db, tag="forbidden"), "candidate check failed")
    # Counterfeit: retiring a check whose own condition the retirement violates.
    guard = check(db, RETIRED)
    rejected(lambda: act(db, "retire-check", {"entry": guard}), "candidate check failed")
    # Supersede: the successor is filed first, then the predecessor stands down.
    successor = check(db, tagged, supersedes=[blocker])
    act(db, "supersede-check", {"entry": blocker})
    rejected(lambda: item(db, tag="forbidden"), "candidate check failed")
    # Adopting a proposed check governs the adoption itself.
    proposed = check(db, UNTAGGED, name="propose-check")
    rejected(lambda: act(db, "adopt-check", {"entry": proposed}), "candidate check failed")
    return {"advisory": advisory, "successor": successor, "guard": guard, "tagged": item_tagged}


def transport(db, ids):
    with db.read() as r:
        base = snapshot(r)[0]
    c = contribution(base, actor=ACTOR, reason="untagged", action="add", inputs={"title": "t", "body": "b"})
    summary = review(db, c)
    native = [x for x in summary["checks"] if "check" in x]
    by_id = {x["check"]: x for x in native}
    assert by_id[ids["advisory"]]["severity"] == "advisory" and not by_id[ids["advisory"]]["satisfied"], by_id
    assert all(x["satisfied"] for x in native if x["severity"] == "blocking"), native
    assert summary["eligible"] and "check_set" in summary, summary
    apply(db, c, summary)
    # The counterfeit retirement is ineligible in review and refused at apply.
    with db.read() as r:
        base = snapshot(r)[0]
    c = contribution(base, actor=ACTOR, reason="counterfeit", action="retire-check", inputs={"entry": ids["guard"]})
    summary = review(db, c)
    assert not summary["eligible"], summary
    rejected(lambda: apply(db, c, summary), "failed checks")
    # A filing that creates an Active check reports it among the governing set.
    with db.read() as r:
        base = snapshot(r)[0]
    c = contribution(base, actor=ACTOR, reason="new check", action="define-check",
                     inputs={"title": "c", "body": "b", "query": UNTAGGED, "expect": "empty", "severity": "blocking"})
    summary = review(db, c)
    assert not summary["eligible"] and summary["identity"] in {x["check"] for x in summary["checks"] if "check" in x}, summary


def review_identity(db, ids):
    """A check-set change between two reviews of one intent is reported (dmarx/simple-substrate#159).

    Check definitions are immutable (query, expect and severity cannot be edited
    in place), so the governing set changes only by checks being added, superseded
    or retired. Each changes the check identities a review lists, which
    review_difference compares.
    """
    banned = PREFIX + "SELECT ?id WHERE { ?id <" + field("tag") + "> \"banned\" }"
    original = check(db, banned)
    with db.read() as r:
        base = snapshot(r)[0]
    c = intent(base, actor=ACTOR, reason="intent across a check change", action="add",
               inputs={"title": "t", "body": "b", "tag": "x"}, rebase=True)
    before = review(db, c)
    replacement = check(db, banned, supersedes=[original])
    act(db, "supersede-check", {"entry": original})
    after = review(db, c)
    governing = lambda s: {x["check"] for x in s["checks"] if "check" in x}
    assert original in governing(before) - governing(after), (governing(before), governing(after))
    assert replacement in governing(after) - governing(before)
    assert before["check_set"] != after["check_set"]
    diff = review_difference(before, after)
    assert "checks" in diff["changed"] and diff["fresh_authorization_required"], diff
    apply(db, c, after)


def cli(path, ids):
    from luria_sdk.cli import parser, execute
    report = execute(parser().parse_args(["check", "--db", str(path)]))
    native = {x["check"]: x for x in report["checks"] if "check" in x}
    assert ids["advisory"] in native and not native[ids["advisory"]]["satisfied"], report
    assert ids["successor"] in native and report["eligible"], report


def nativize(tmp):
    """Profile checks move onto native entries only with an exact Active match."""
    p = {**PROFILE, "checks": [{"name": "tagged", "expect": "empty", "query": UNTAGGED},
                               {"name": "observed", "expect": None, "query": RETIRED}]}
    with Store(Path(tmp) / "nativize") as db:
        install(db, p, actor=ACTOR)
        item(db, tag="x")
        exact = check(db, UNTAGGED)
        observed = check(db, RETIRED, severity="advisory")
        wrong = check(db, UNTAGGED + " LIMIT 1")

        def attempt(mapping, profile=None):
            with db.read() as r:
                base, old = snapshot(r)[0], load(r)
            new = profile or {**old, "checks": [c for c in old["checks"] if c["name"] not in mapping]}
            c = revision_contribution(base, actor=ACTOR, reason="nativize", profile=new,
                                      migration={"kind": "nativize-checks", "checks": mapping})
            return c, review(db, c)

        rejected(lambda: attempt({"tagged": wrong}), "does not match")
        rejected(lambda: attempt({"observed": exact}), "does not match")
        rejected(lambda: attempt({"missing": exact}), "unknown profile check")
        rejected(lambda: attempt({"tagged": exact}, profile={**p, "checks": []}), "differs from bounded migration")
        act(db, "retire-check", {"entry": wrong})
        rejected(lambda: attempt({"tagged": wrong}), "not an Active native check")
        c, summary = attempt({"tagged": exact, "observed": observed})
        assert summary["eligible"] and summary["amendment"]["retired_profile_checks"] == ["observed", "tagged"], summary
        apply(db, c, summary)
        with db.read() as r:
            assert load(r)["checks"] == []
        rejected(lambda: item(db), "candidate check failed")  # still governed, now natively


def main():
    profile_validation()
    with TemporaryDirectory() as tmp:
        with Store(Path(tmp) / "db") as db:
            install(db, PROFILE, actor=ACTOR)
            ids = lifecycle(db)
            transport(db, ids)
            review_identity(db, ids)
        cli(Path(tmp) / "db", ids)
        nativize(tmp)
    print("NATIVE_CHECKS_OK")


if __name__ == "__main__":
    main()
