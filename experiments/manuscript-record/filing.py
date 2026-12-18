# experiments/manuscript-record/filing.py
"""File through the installed Luria SDK with identities derived from stable keys.

`runtime.invoke` allocates random identities. Here every entry, fragment and
assertion an action creates takes a UUIDv5 of the filing's key and a counter,
so the record replays to the same graph and later filings can name earlier
entries by key. Planning, staging and checks are the SDK's own, unchanged.
"""
from itertools import count
import json
from pathlib import Path
import subprocess
import sys
from uuid import UUID, uuid5

from simple_substrate import Store
from luria_sdk.runtime import load, plan_action, stage_action, checks, native

NAMESPACE = UUID("4f1d7c52-9b8e-5a0c-8d3e-6b2f0a9c1e77")
ACTOR = "Claude (assistant, at the owner's request)"


def identity(key, n=0):
    """The n-th identity a filing keyed `key` allocates; n=0 is the entry it creates."""
    return uuid5(NAMESPACE, f"{key}#{n}")


class Filer:
    """One open record; `ids` maps keys to the entries filed under them."""

    def __init__(self, db: Store):
        self.db, self.ids, self.log = db, {}, []

    def _resolve(self, inputs, resolve):
        inputs = dict(inputs)
        for f in resolve:
            v = inputs.get(f)
            if v is not None:
                inputs[f] = [str(self.ids[k]) for k in v] if isinstance(v, list) else str(self.ids[v])
        return inputs

    def __call__(self, key, action, inputs, reason, resolve=()):
        """Invoke `action` alone; keys named in `resolve` fields are replaced by identities."""
        return self.batch([(key, action, inputs, reason, resolve)], reason)[0]

    def batch(self, items, reason):
        """Plan every item against one base and file them in one checked transaction.

        Checks run once per transaction, and the SDK evaluates each over the whole
        candidate state, so one transaction per filing makes a build quadratic.
        Items must not depend on each other: a link's target must already exist,
        and two links from one source on one field would take the same index.
        """
        with self.db.read() as r:
            p = load(r)
            generation = r.generation
            plans, rules = [], {}
            for key, action, inputs, _, resolve in items:
                plan = plan_action(r, p, action, self._resolve(inputs, resolve))
                plans.append((key, action, plan))
                for rule in native(r, p, plan):
                    rules[rule["check"]] = rule
            links = [(pl["source"], pl["action"]["field"]) for _, _, pl in plans if pl["action"]["operation"] == "link"]
            if len(links) != len(set(links)):
                raise ValueError("a batch may hold one link per source and field")
        created = []
        with self.db.transaction(actor=ACTOR, message=reason, expected_generation=generation) as tx:
            for key, action, plan in plans:
                n = count()
                created.append(stage_action(tx, p, plan, ACTOR, lambda key=key, n=n: identity(key, next(n))))
            checks(tx, p, list(rules.values()))
        for (key, action, _), id in zip(plans, created):
            if p["actions"][action]["operation"] == "create":
                self.ids[key] = id
        self.log.append({"generation": generation + 1, "reason": reason,
                         "filings": [{"key": k, "action": a} for k, a, _ in plans]})
        return created


def cli(*args):
    """Run the installed `luria-record` console command; its JSON on success."""
    exe = Path(sys.executable).with_name("luria-record")
    done = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr.strip())
    return json.loads(done.stdout)


def observe(filer):
    """`luria-record check` in process: the committed state against profile and Active native checks."""
    from luria_sdk.transport import satisfied
    from luria_sdk.cli import query_result
    with filer.db.read() as r:
        p = load(r)
        results = []
        for rule in p.get("checks", []) + native(r, p):
            value = r.query(rule["query"])
            normalized = {"kind": "ask", "value": value} if type(value) is bool else {"kind": "rows", "rows": query_result(value)}
            result = {"expect": rule["expect"], "satisfied": satisfied(rule["expect"], normalized), "result": normalized}
            if "severity" in rule:
                result.update(check=rule["check"], severity=rule["severity"])
            results.append(result)
        return {"generation": r.generation, "checks": results,
                "eligible": all(x["satisfied"] or x.get("severity") == "advisory" for x in results)}


def live_assertion(filer, source, field, target):
    """The live assertion `source --field--> target`, by keys."""
    from luria_sdk.runtime import live_links, uid
    from simple_substrate import entity_iri
    with filer.db.read() as r:
        rows = [row for row in live_links(r, filer.ids[source], field) if row["t"] == entity_iri(filer.ids[target])]
        if len(rows) != 1:
            raise LookupError(f"no single live {source} {field} {target}")
        return uid(rows[0]["a"])


def body(filer, key):
    """The current body reference of an entry and its text."""
    from luria_sdk.runtime import PREFIX, uid
    from simple_substrate import entity_iri
    with filer.db.read() as r:
        rows = r.query(PREFIX + "SELECT ?ref WHERE { ?ref a ss:MaterialReference ; ss:owner "
                       + str(entity_iri(filer.ids[key])) + " ; ss:role sf:body }")
        ref = uid(rows[0]["ref"])
        return ref, r.material(ref).text
