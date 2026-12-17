# experiments/remotes/layout_native.py
"""Layout `luria-native`: a published native record in another repository.

The model is this repository's own colocated native records (project-record,
sdk-record, the sensor batch records), treated as if they lived elsewhere.
At the pin, the remote record's directory holds `baseline/base.json` (the
snapshot descriptor) and `baseline/base.nq`; the snapshot must match the
descriptor's sha256. Citations name entries by identity (`[[SDK:<uuid>]]`),
so a relabel at the remote is presentation, reported, never a broken citation.

A native profile has no generic notion of standing, so `in_force` is unknown
(None) and no not-in-force finding is made; the status is still locked and
its changes reported.
"""
from hashlib import sha256
import json
import re

from common import ENTITY, NS, Unresolved, current_state, digest, fields_by_subject, require, show

CODE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z")


def prepare(repo, commit, spec):
    base = (spec.get("path") or ".").strip("/") + "/baseline"
    if base.startswith("./"):
        base = base[2:]
    text = show(repo, commit, f"{base}/base.json")
    data = show(repo, commit, f"{base}/base.nq", binary=True)
    require(text is not None and data is not None, f"no published native record at {base} at {commit}")
    descriptor = json.loads(text)
    require(sha256(data).hexdigest() == descriptor.get("sha256"),
            f"{base}/base.nq at {commit} does not match its descriptor")
    quads = current_state(data)
    owned = {}
    for q in quads:
        if q.predicate.value == NS + "owner":
            owned.setdefault(q.object.value, set()).add(q.subject.value)
    return {"descriptor": descriptor, "quads": quads, "fields": fields_by_subject(quads), "owned": owned}


def pinned(ctx):
    d = ctx["descriptor"]
    return {"generation": d.get("generation"), "sha256": d.get("sha256")}


def fingerprint(ctx, subject):
    """The entry's direct statements, plus its owned material references and their fragments' text."""
    nodes = {subject} | ctx["owned"].get(subject, set())
    material = {q.object.value for q in ctx["quads"]
                if q.subject.value in nodes - {subject} and q.predicate.value == NS + "material"}
    return digest(str(q) for q in ctx["quads"] if q.subject.value in nodes | material)


def resolve(ctx, code):
    if not CODE.match(code):
        raise Unresolved(f"{code}: native remotes are cited by entry identity (a UUID)")
    subject = ENTITY + code
    f = ctx["fields"].get(subject)
    require(f is not None and "scheme" in f, f"{code}: no entry in the pinned snapshot")
    one = lambda k: (f.get(k) or [None])[0]  # noqa: E731
    return {"scheme": one("scheme"), "label": one("code"), "content": fingerprint(ctx, subject),
            "title": one("title"), "status": one("status"), "in_force": None}
