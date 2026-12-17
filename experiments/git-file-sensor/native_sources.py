# experiments/git-file-sensor/native_sources.py
"""Fingerprints of what documentation can cite in the published native record.

An entry's fingerprint covers its triples, owned material and the scheme
parts it relies on. An executed contribution's covers the native commit it
produced and its archived receipt and contribution bytes. Both are read
from a record restored to a disposable store; the primary record is never
opened for writing.
"""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import blob_at, git
from simple_substrate import Conflict, entity_iri
from luria_sdk import restore, load
from luria_sdk.runtime import PREFIX, SCHEME, field, canonical

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONTRIBUTIONS = "project-record/contributions/"


def require(ok, message):
    if not ok:
        raise Conflict(message)


def digest(value):
    return sha256(canonical(value).encode("utf-8")).hexdigest()


def at(repo, commit, path):
    blob = blob_at(repo, commit, path)
    require(blob is not None, "missing pinned file: " + path)
    return git(repo, "cat-file", "blob", blob).stdout


def descriptor(repo, commit):
    return json.loads(at(repo, commit, "project-record/baseline/base.json"))


def restore_at(repo, commit, path, expected=None):
    base = descriptor(repo, commit)
    if expected is not None:
        require(base == expected, "historical native descriptor differs")
    restore(path, base, at(repo, commit, "project-record/baseline/base.nq"),
            trusted_sha256=base["sha256"])
    return base


def native_entry(view, source):
    """Conservative direct entry/owned material/outgoing assertion fingerprint.

    This is not the transitive dependency of arbitrary SPARQL. Include
    the scheme declaration parts the entry relies on and resolved text
    hashes without copying native text into the report.
    """
    uid = UUID(source["entry"])
    view.entity(uid)
    scheme = sorted(v.value for v in view.values(uid, SCHEME))
    standing = sorted(v.value for v in view.values(uid, field("status")))
    require(len(scheme) == 1, "ambiguous source scheme")
    iri = str(entity_iri(uid))
    rows = view.query(PREFIX + "SELECT ?node ?p ?o WHERE { "
                      "{ BIND(" + iri + " AS ?node) } UNION "
                      "{ ?node ss:owner " + iri + " } UNION "
                      "{ ?node ss:source " + iri + " } ?node ?p ?o }")
    triples = sorted([str(r[k]) for k in ("node", "p", "o")] for r in rows)
    refs = view.query(PREFIX + "SELECT ?ref WHERE { ?ref ss:owner " + iri + " }")
    material = sorted([r["ref"].value,
                       sha256(view.material(UUID(r["ref"].value.rsplit("/", 1)[1]))
                              .text.encode("utf-8")).hexdigest()] for r in refs)
    spec = load(view)["catalog"]["schemes"][scheme[0]]
    # Only the scheme parts this entry relies on: its own description and the
    # definitions of fields that occur in its triples. Additive growth (a new
    # field the entry does not use) is not a change to the cited entry; a
    # changed or removed definition of a used field still is.
    terms = {term for row in triples for term in row}
    used = {name: d for name, d in spec.get("fields", {}).items() if "<" + field(name) + ">" in terms}
    relied = {k: v for k, v in spec.items() if k != "fields"} | {"fields": used}
    return {"scheme": scheme, "standing": standing,
            "fingerprint": digest({"triples": triples, "material": material, "scheme": relied})}


def executed_contribution(view, contribution, receipt_text, contribution_text):
    """Fingerprint of an archived contribution and the native commit it produced.

    The receipt must bind the contribution to that commit; a contribution
    with no archived files or no native commit is refused, never fresh.
    """
    require(receipt_text is not None and contribution_text is not None, "contribution not archived")
    receipt, body = json.loads(receipt_text), json.loads(contribution_text)
    native = view.find_commit(UUID(contribution))
    require(native is not None, "no native commit for the contribution")
    require(receipt["native_receipt"]["commit"] == contribution and receipt["result"]["head"] == contribution
            and receipt["native_receipt"]["generation"] == native.generation and body["id"] == contribution,
            "receipt does not bind the contribution to its native commit")
    action = body["action"]
    return digest({"commit": json.loads(json.dumps(asdict(native), default=str)),
                   "action": None if action is None else action["name"],
                   "receipt": sha256(receipt_text.encode("utf-8")).hexdigest(),
                   "contribution": sha256(contribution_text.encode("utf-8")).hexdigest()})
