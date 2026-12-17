# experiments/git-file-sensor/suite_record.py
"""The test-suite sensor's own native record: one substrate object per test identity.

Each scan is one native transaction. It creates or updates an object per
observed unit (locator, implementation digest, predicate and reason,
present, observed head), marks units no longer present, and records a
rename as a `continues` assertion from the new identity to the old one.
Native history keeps what every scan saw. This is a separate record from
the primary knowledge record; it never writes there.
"""
import json
from pathlib import Path
from uuid import UUID, uuid5

from luria_sdk import install, snapshot
from luria_sdk.runtime import digest
from simple_substrate import Conflict, Missing, Store
from pyoxigraph import Literal

ACTOR = "Test-suite sensor (trusted local adapter)"
META = "urn:luria:experiment:test-suite:v1:"
RECORD, LOCATOR, IMPLEMENTATION = META + "sensor-record", META + "locator", META + "implementation"
SENSITIVE, REASON, PRESENT, HEAD = META + "docs-sensitive", META + "reason", META + "present", META + "observed-head"
CONTINUES = META + "continues"
# The record object indexes its tests and renames, so historical structured reads need no SPARQL.
TESTS, RENAMES = META + "test", META + "rename"
# No schemes: the record holds sensor objects, not filed knowledge. A profile
# is installed only so the record exports as a verified snapshot.
PROFILE = {"format": 1, "catalog": {"schemes": {}, "views": {}}, "actions": {}, "views": {},
           "templates": {}, "checks": []}


def _record(record_id):
    if str(UUID(record_id)) != record_id:
        raise Conflict("noncanonical test-sensor record ID")
    return uuid5(UUID(record_id), "record")


def _exists(view, id):
    try:
        view.entity(id)
        return True
    except Missing:
        return False


def _one(view, id, predicate):
    values = sorted(v.value for v in view.values(id, predicate))
    return values[0] if values else None


def persist(path, record_id, report):
    """Apply one scan; return the generation that holds it. Exact retries are idempotent."""
    from suite_sensor import identity
    marker = _record(record_id)
    fresh = not Path(path).exists()
    observed = {"head": report["observed_head"], "tests": report["tests"],
                "renamed": sorted([f["from"], f["locator"]] for f in report["findings"] if f["kind"] == "renamed")}
    scan_id = uuid5(UUID(record_id), "scan/" + digest(observed))
    with Store(path) as db:
        if fresh:
            install(db, PROFILE, actor=ACTOR)
            with db.transaction(actor=ACTOR, message="Identify test-suite sensor record") as tx:
                tx.create(id=marker)
                tx.set_values(marker, RECORD, [record_id])
        with db.read() as view:
            if not _exists(view, marker) or view.values(marker, RECORD) != frozenset([Literal(record_id)]):
                raise Conflict("wrong test-sensor record")
            prior = view.find_commit(scan_id)
            if prior is not None:
                return prior.generation
            known = {v.value for v in view.values(marker, TESTS)}
            renames = {v.value for v in view.values(marker, RENAMES)}
            generation = view.generation
        with db.transaction(id=scan_id, actor=ACTOR, expected_generation=generation,
                            message="Observe test suite at " + report["observed_head"]) as tx:
            for id, test in report["tests"].items():
                if id not in known:
                    tx.create(id=UUID(id))
                tx.set_values(UUID(id), LOCATOR, [test["locator"]])
                tx.set_values(UUID(id), IMPLEMENTATION, [test["implementation"]])
                tx.set_values(UUID(id), SENSITIVE, [str(test["docs_sensitive"]).lower()])
                tx.set_values(UUID(id), REASON, [test["reason"]] if test["reason"] else [])
                tx.set_values(UUID(id), PRESENT, ["true"])
                tx.set_values(UUID(id), HEAD, [report["observed_head"]])
            for id in known - set(report["tests"]):
                tx.set_values(UUID(id), PRESENT, ["false"])
            for old, new in observed["renamed"]:
                old_id, new_id = identity(old), identity(new)
                if old_id not in known | set(report["tests"]):
                    tx.create(id=UUID(old_id))
                    tx.set_values(UUID(old_id), LOCATOR, [old])
                    tx.set_values(UUID(old_id), PRESENT, ["false"])
                    known.add(old_id)
                link = str(uuid5(UUID(new_id), "continues/" + old_id))
                if link not in renames:
                    tx.connect(UUID(new_id), CONTINUES, UUID(old_id), id=UUID(link))
                    renames.add(link)
            tx.set_values(marker, TESTS, sorted(known | set(report["tests"])))
            tx.set_values(marker, RENAMES, sorted(renames))
        with db.read() as view:
            return view.generation


def tests(view, record_id):
    """Every test identity the record holds, as of the view (current or historical)."""
    marker = _record(record_id)
    continues = {}
    for link in view.values(marker, RENAMES):
        a = view.entity(UUID(link.value))
        continues.setdefault(str(a.source), []).append(str(a.target))
    result = {}
    for value in view.values(marker, TESTS):
        uid = UUID(value.value)
        result[value.value] = {"locator": _one(view, uid, LOCATOR), "implementation": _one(view, uid, IMPLEMENTATION),
                               "docs_sensitive": _one(view, uid, SENSITIVE) != "false",
                               "reason": _one(view, uid, REASON), "present": _one(view, uid, PRESENT) == "true",
                               "observed_head": _one(view, uid, HEAD), "continues": sorted(continues.get(value.value, []))}
    return result


def export(path, out):
    """Write a verified snapshot of the record next to the report; return its descriptor."""
    with Store(path) as db, db.read() as view:
        base, data = snapshot(view)
    (Path(out)/"suite-record.nq").write_bytes(data)
    (Path(out)/"suite-record.json").write_text(json.dumps(base, indent=2) + "\n", encoding="utf-8")
    return base
