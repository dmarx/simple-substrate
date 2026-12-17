"""Observe justified Git document clauses using the existing source sensor.

Historical Git pins and native evidence are checked at an exact observed
commit. Reports are advisory unless a clause sets "enforcement" (see
enforcement.py): warn and blocking clauses that need review are annotated,
and with --enforce a blocking one fails the run. No automatic repin,
adoption, or primary record writes. Each run may persist source
observations in a separate DB.
"""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import (git, commit_id, blob_at, blob_text, make_pin, observe,
                    init_sensor, persist)
from simple_substrate import Store, Conflict, Missing, entity_iri
from luria_sdk import restore, snapshot, load
from luria_sdk.runtime import PREFIX, SCHEME, field, canonical
from suite_sensor import REGISTRY, checked_registry, unit_digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPOSITORY_ID = "04e5b554-66a8-5334-a1b8-67cbcd559298"
SENSOR_ID = str(uuid5(UUID(REPOSITORY_ID), "document-justification-sensor"))
RELATIONS = {"governed-by", "evidence", "proposed-scope", "standing-of", "executed-by", "interpreted-by",
             "specified-by"}
LEVELS = ("advisory", "warn", "blocking")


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


def display_lines(text, interval):
    a, b = interval
    return [text.count("\n", 0, a) + 1, text.count("\n", 0, b-1) + 1]


def checked_manifest(repo, manifest):
    require(manifest["format"] == 1, "unsupported manifest")
    identity = manifest["repository"]
    require(identity["provider"] == "github" and identity["provider_id"] == 1496691016
            and identity["repository_id"] == REPOSITORY_ID
            and str(uuid5(NAMESPACE_URL, "https://api.github.com/repositories/"+
                         str(identity["provider_id"]))) == REPOSITORY_ID,
            "wrong configured repository identity")
    anchor = commit_id(repo, manifest["anchor_commit"])
    require(descriptor(repo, anchor) == manifest["native_base"], "wrong pinned record")
    docs = {}
    for doc in manifest["documents"]:
        path = doc["path"]
        require(path not in docs, "duplicate document")
        require(blob_at(repo, anchor, path) == doc["blob"], "wrong historical document blob")
        text = blob_text(repo, doc["blob"])
        require(bool(text), "empty historical document")
        docs[path] = (text, make_pin(repo, REPOSITORY_ID, anchor, path,
                                     [[0, len(text)]], "file"))
    require(bool(docs), "no monitored documents")
    ids = set()
    clauses = []
    sources = manifest["sources"]
    for clause in manifest["clauses"]:
        require(clause["id"] not in ids, "duplicate clause identity")
        ids.add(clause["id"])
        path = clause["document"]
        text, _ = docs[path]
        interval = clause["interval"]
        pin = make_pin(repo, REPOSITORY_ID, anchor, path, [interval], clause["scope"])
        require(display_lines(text, interval) == clause["lines"], "wrong display lines")
        require(bool(clause["justifications"]), "unjustified selected clause")
        require(clause.get("enforcement", "advisory") in LEVELS, "unknown clause enforcement")
        seen = set()
        for link in clause["justifications"]:
            key, relation = link["source"], link["relation"]
            require(key in sources and relation in RELATIONS and bool(link["reason"].strip()),
                    "invalid justification")
            require((key, relation) not in seen, "duplicate justification")
            seen.add((key, relation))
            source = sources[key]
            if relation == "governed-by":
                require(source["kind"] == "native-entry" and source["scheme"] == "DECISION"
                        and source["standing"] == "Active", "non-active governing source")
            if relation == "proposed-scope":
                require(source["kind"] == "native-entry" and source["standing"] == "Proposed",
                        "proposed scope must remain distinct from governance")
            if relation == "interpreted-by":
                require(source["kind"] == "native-entry" and source["scheme"] == "CONCEPT",
                        "interpretation must cite a native concept")
            if relation == "executed-by":
                require(source["kind"] == "executed-action", "not an executed action")
            # A test specifies behaviour; it is neither evidence nor governance.
            require((relation == "specified-by") == (source["kind"] == "test"),
                    "specified-by cites a test, and a test is cited only as specified-by")
            if source["kind"] == "test":
                try:
                    canonical_id = str(UUID(source["test"])) == source["test"]
                except (ValueError, TypeError):
                    canonical_id = False
                require(canonical_id, "noncanonical test identity")
                require(unit_digest(repo, anchor, source["locator"]) is not None,
                        "cited test absent at the anchor: " + source["locator"])
        clauses.append((clause, pin))
    require(bool(clauses), "no selected clauses")
    return docs, clauses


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


def executed_action(repo, commit, view, source):
    uid = UUID(source["contribution"])
    folder = "project-record/contributions/" + str(uid) + "/"
    for name, key in (("receipt.json", "receipt_blob"), ("contribution.json", "contribution_blob")):
        require(blob_at(repo, commit, folder+name) == source[key], "archived action bytes differ")
    receipt = json.loads(at(repo, commit, folder+"receipt.json"))
    contribution = json.loads(at(repo, commit, folder+"contribution.json"))
    native = view.find_commit(uid)
    require(native is not None and native == view.commit(source["generation"]),
            "executed native commit missing or generation differs")
    require(receipt["native_receipt"]["commit"] == str(uid)
            and receipt["native_receipt"]["generation"] == source["generation"]
            and receipt["result"]["head"] == str(uid)
            and contribution["id"] == str(uid), "receipt/contribution binding differs")
    action = contribution["action"]
    require((None if action is None else action["name"]) == source["action"], "action name differs")
    # Native Commit includes UUID, so stringify before canonical hashing.
    return {"fingerprint": digest(json.loads(json.dumps(asdict(native), default=str))),
            "generation": source["generation"], "action": source["action"]}


def test_state(repo, anchor, observed, registry, source):
    """A cited test at the anchor against its registered unit at the observed commit.

    The registry's predicate decides whether documentation is sensitive to
    the test at all. An identity the registry no longer knows, or a unit no
    longer found, is unknown, never fresh.
    """
    old = {"locator": source["locator"], "sha256": unit_digest(repo, anchor, source["locator"])}
    entry = next((t for t in registry["tests"] if t["id"] == source["test"]), None)
    if entry is None:
        return {"state": "unknown", "review_required": True, "pinned": old, "error": "unregistered test identity"}
    if not entry["docs_sensitive"]:
        return {"state": "insensitive", "review_required": False, "pinned": old, "reason": entry["reason"]}
    try:
        new = {"locator": entry["locator"], "sha256": unit_digest(repo, observed, entry["locator"])}
    except Conflict as exc:
        return {"state": "unknown", "review_required": True, "pinned": old, "error": str(exc)}
    if new["sha256"] is None:
        return {"state": "unknown", "review_required": True, "pinned": old, "error": "test not found"}
    same = new["sha256"] == old["sha256"]
    return {"state": "unchanged" if same else "changed", "review_required": not same,
            "pinned": old, "observed": new}


def source_state(repo, manifest, observed, prior, current, source, registry=None):
    kind = source["kind"]
    anchor = manifest["anchor_commit"]
    if kind == "test":
        return test_state(repo, anchor, observed, registry, source)
    if kind == "ci-observation":
        require(type(source["run"]) is int and type(source["job"]) is int
                and bool(source["markers"]), "incomplete CI observation pointer")
        # Historical links are not re-fetched or treated as native observations.
        return {"state": "historical-reference", "review_required": False}
    if kind == "native-entry":
        old = native_entry(prior, source)
        require(old["scheme"] == [source["scheme"]] and old["standing"] == [source["standing"]],
                "pinned entry scheme or standing differs")
        read = lambda: native_entry(current, source)
    elif kind == "executed-action":
        old = executed_action(repo, anchor, prior, source)
        read = lambda: executed_action(repo, observed, current, source)
    else:
        raise Conflict("unsupported justification source kind")
    try:
        new = read()
    except (Conflict, Missing, KeyError, ValueError) as exc:
        return {"state": "unknown", "review_required": True, "pinned": old, "error": str(exc)}
    same = new == old
    return {"state": "unchanged" if same else "changed", "review_required": not same,
            "pinned": old, "observed": new}


def scan(repo, manifest, observed, ref, event, out, sensor_db=None, sensor_record_id=None, registry=None):
    require((sensor_db is None) == (sensor_record_id is None),
            "sensor DB and explicit record identity must be supplied together")
    registry = checked_registry(registry if registry is not None
                                else json.loads(REGISTRY.read_text(encoding="utf-8")))
    observed = commit_id(repo, observed)
    docs, clauses = checked_manifest(repo, manifest)
    anchor = manifest["anchor_commit"]
    ancestry = git(repo, "merge-base", "--is-ancestor", anchor, observed, allow_failure=True).returncode == 0
    with TemporaryDirectory() as temp:
        prior_path, current_path = Path(temp)/"pinned", Path(temp)/"observed"
        old_base = restore_at(repo, anchor, prior_path, manifest["native_base"])
        new_base = restore_at(repo, observed, current_path)
        with Store(prior_path) as prior, Store(current_path) as current:
            with prior.read() as p, current.read() as c:
                states = {key: source_state(repo, manifest, observed, p, c, source, registry)
                          for key, source in manifest["sources"].items()}
    document_results = []
    clause_results = []
    observations = []

    def sense(pin):
        obs = observe(repo, REPOSITORY_ID, pin, ref, head=observed)
        observations.append(obs)
        return obs

    for path, (text, pin) in docs.items():
        obs = sense(pin)
        # Document-level context and unselected changes require review even
        # when one selected slice has proven unchanged endpoint text.
        document_results.append({"path": path, "pin": pin, "observation": obs,
                                 "selected_clauses": sum(c["document"] == path for c, _ in clauses),
                                 "review_required": obs["review_required"] or not ancestry})
    for clause, pin in clauses:
        obs = sense(pin)
        changed = [x["source"] for x in clause["justifications"] if states[x["source"]]["review_required"]]
        clause_results.append({"id": clause["id"], "document": clause["document"],
                               "enforcement": clause.get("enforcement", "advisory"),
                               "lines_at_anchor": clause["lines"], "pin": pin, "observation": obs,
                               "justifications": clause["justifications"], "sources_needing_review": changed,
                               "review_required": obs["review_required"] or bool(changed) or not ancestry})
    profile_changed = old_base["profile"] != new_base["profile"]
    record = {"format": 1, "repository_id": REPOSITORY_ID, "sensor_id": SENSOR_ID, "event": event,
              "observed_ref": ref, "observed_head": observed, "anchor": anchor,
              "anchor_is_ancestor": ancestry, "manifest_sha256": digest(manifest),
              "pinned_native_base": old_base, "observed_native_base": new_base,
              "native_base_changed": old_base != new_base,
              "profile_changed": profile_changed,
              "documents": document_results, "clauses": clause_results,
              "sources": {k: {**manifest["sources"][k], **v} for k,v in states.items()},
              "review_required": old_base != new_base or not ancestry or
                  any(x["review_required"] for x in document_results + clause_results),
              "scope": "Selected-clause and whole-document endpoint observations; not semantic validity, "
                       "complete coverage, current CI verification or a primary record authorization."}
    out.mkdir(parents=True, exist_ok=True)
    if sensor_db is not None:
        if not sensor_db.exists():
            init_sensor(sensor_db, sensor_record_id)
        with Store(sensor_db) as db:
            for item, observation in zip(document_results + clause_results, observations, strict=True):
                item["sensor_entry"] = str(persist(db, sensor_record_id, observation))
            with db.read() as r:
                base, data = snapshot(r)
            (out/"sensor-base.nq").write_bytes(data)
            (out/"sensor-base.json").write_text(json.dumps(base, indent=2)+"\n", encoding="utf-8")
            record["sensor_record"] = {"id": sensor_record_id, "base": base}
    (out/"report.json").write_text(json.dumps(record, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return record


def summary(report):
    result = ["## Git document sensor", "",
              "- Observed commit: `"+report["observed_head"]+"`",
              "- Event: "+report["event"]+"; ref: `"+report["observed_ref"]+"`",
              "- Native generation: "+str(report["observed_native_base"]["generation"]),
              "- Review required: "+str(report["review_required"]).lower(),
              "- Native descriptor changed: "+str(report["native_base_changed"]).lower(),
              "- Profile changed: "+str(report["profile_changed"]).lower(),
              "", "| Document | Endpoint state | Selected clauses |",
              "| --- | --- | ---: |"]
    for d in report["documents"]:
        result.append("| "+d["path"]+" | "+d["observation"]["state"]+" | "+str(d["selected_clauses"])+" |")
    result += ["", "### Selected clauses requiring review", ""]
    for c in report["clauses"]:
        if c["review_required"]:
            result.append("- `"+c["id"]+"` ["+c["enforcement"]+"]: "+c["observation"]["state"]+
                          ("; evidence changed/unknown: "+", ".join(c["sources_needing_review"])
                           if c["sources_needing_review"] else ""))
    if not any(c["review_required"] for c in report["clauses"]):
        result.append("No selected clause flagged by this endpoint scan.")
    result += ["", "Whole-document changes include unselected text; review context and coverage separately. "
               "A changed native descriptor calls for review of the current-state overview even if linked entries are unchanged. "
               "Unchanged selections are not a verdict of truth, semantic freshness or approval."]
    return "\n".join(result)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path, default=HERE/"document-justifications.json")
    parser.add_argument("--head", required=True, help="exact observed Git commit")
    parser.add_argument("--ref", required=True, help="event ref (caller-supplied provenance)")
    parser.add_argument("--event", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sensor-db", type=Path, help="separate local sensor store, never primary record")
    parser.add_argument("--sensor-record-id", help="explicit identity of the separate record (unique per fresh CI batch)")
    parser.add_argument("--enforce", action="store_true", help="exit nonzero when a blocking clause needs review")
    args = parser.parse_args()
    report = scan(args.repo, json.loads(args.manifest.read_text(encoding="utf-8")),
                  args.head, args.ref, args.event, args.output, args.sensor_db, args.sensor_record_id)
    text = summary(report)
    (args.output/"summary.md").write_text(text, encoding="utf-8")
    print(text)
    from enforcement import annotations, blocking
    for line in annotations(args.repo, report):
        print(line)
    blocked = blocking(report)
    print("DOCUMENT_SENSOR_OK", json.dumps({"documents": len(report["documents"]),
          "clauses": len(report["clauses"]), "review_required": report["review_required"],
          "blocking": blocked}))
    if args.enforce and blocked:
        sys.exit("blocking clauses out of sync: " + ", ".join(blocked))


if __name__ == "__main__":
    main()
