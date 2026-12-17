# experiments/git-file-sensor/enforcement.py
"""Per-clause enforcement of document-sensor findings, and re-pinning after review.

A clause in document-justifications.json may set "enforcement":
advisory (default: report only), warn (GitHub annotation) or blocking
(annotation, and with --enforce a failing exit). Annotations point at the
clause's current line where its text is found again, else its line at the
anchor.

Re-pinning moves the manifest's anchor to a reviewed commit; it is the
acknowledgement that clears a finding, so it is explicit: every clause the
report flags must be acknowledged, a clause whose text changed needs a new
interval (or removal), and the result must still pass checked_manifest.

    python -I enforcement.py repin --report REPORT.json --acknowledge ID ... \
        [--interval ID=START,END ...] [--drop ID ...]
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_sensor import HERE, ROOT, LEVELS, checked_manifest, descriptor, display_lines, native_entry, require, restore_at
from sensor import blob_at, blob_text, commit_id, git
from simple_substrate import Store
from luria_sdk.runtime import field
from suite_sensor import REGISTRY, checked_registry, unit_digest


def _current_text(repo, commit, path):
    blob = blob_at(repo, commit, path)
    return None if blob is None else blob_text(repo, blob)


def _located(clause):
    mapped = clause["observation"]["correspondence"]["mapped_intervals"]
    return mapped[0] if mapped and len(mapped) == 1 else None


def annotations(repo, report):
    """GitHub workflow commands for flagged warn/blocking clauses."""
    result = []
    for c in report["clauses"]:
        if not c["review_required"] or c["enforcement"] == "advisory":
            continue
        where = _located(c)
        text = _current_text(repo, report["observed_head"], c["document"]) if where else None
        line, basis = (display_lines(text, where)[0], "current") if text else (c["lines_at_anchor"][0], "at anchor")
        why = c["observation"]["state"]
        if c["sources_needing_review"]:
            why += "; evidence changed or unknown: " + ", ".join(c["sources_needing_review"])
        kind = "error" if c["enforcement"] == "blocking" else "warning"
        result.append(f"::{kind} file={c['document']},line={line},title=Clause out of sync::"
                      f"{c['id']} ({basis} line): {why}. Review it, then re-pin (enforcement.py repin).")
    return result


def blocking(report):
    return [c["id"] for c in report["clauses"] if c["review_required"] and c["enforcement"] == "blocking"]


def _sources_at(repo, commit, sources, registry):
    """Refresh native sources' standing and labels, and cited tests' locators, at the new anchor."""
    result = deepcopy(sources)
    by_id = {t["id"]: t for t in registry["tests"]}
    for source in result.values():
        if source["kind"] == "test":
            entry = by_id.get(source["test"])
            require(entry is not None, "cited test has no identity: " + source["test"])
            require(unit_digest(repo, commit, entry["locator"]) is not None,
                    "cited test absent at the new anchor: " + entry["locator"])
            source["locator"] = entry["locator"]
    with TemporaryDirectory() as tmp:
        restore_at(repo, commit, Path(tmp)/"db")
        with Store(Path(tmp)/"db") as db, db.read() as view:
            for source in result.values():
                if source["kind"] != "native-entry":
                    continue
                entry = native_entry(view, source)
                require(entry["scheme"] == [source["scheme"]], "source scheme changed: " + source["entry"])
                require(len(entry["standing"]) == 1, "ambiguous source standing: " + source["entry"])
                source["standing"] = entry["standing"][0]
                codes = sorted(v.value for v in view.values(UUID(source["entry"]), field("code")))
                if "label_at_inspection" in source and len(codes) == 1:
                    source["label_at_inspection"] = codes[0]
    return result


def repin(repo, manifest, report, *, acknowledge, intervals=None, drop=(), registry=None):
    """Return a manifest anchored at the report's observed commit."""
    registry = checked_registry(registry if registry is not None
                                else json.loads(REGISTRY.read_text(encoding="utf-8")))
    intervals, drop = dict(intervals or {}), set(drop)
    head = commit_id(repo, report["observed_head"])
    require(git(repo, "merge-base", "--is-ancestor", manifest["anchor_commit"], head,
                allow_failure=True).returncode == 0, "new anchor does not descend from the old one")
    flagged = {c["id"] for c in report["clauses"] if c["review_required"]}
    missing = sorted(flagged - set(acknowledge))
    require(not missing, "flagged clauses not acknowledged: " + ", ".join(missing))
    found = {c["id"]: c for c in report["clauses"]}
    require(set(intervals) | drop <= set(found), "unknown clause in --interval or --drop")
    new = deepcopy(manifest)
    new["anchor_commit"] = head
    new["native_base"] = descriptor(repo, head)
    texts = {}
    for doc in new["documents"]:
        blob = blob_at(repo, head, doc["path"])
        require(blob is not None, "monitored document missing: " + doc["path"])
        doc["blob"] = blob
        texts[doc["path"]] = blob_text(repo, blob)
    kept = []
    for clause in new["clauses"]:
        id = clause["id"]
        if id in drop:
            continue
        interval = intervals.get(id) or _located(found[id])
        require(interval is not None, id + " changed and needs an interval (--interval) or --drop")
        clause["interval"] = list(interval)
        clause["lines"] = display_lines(texts[clause["document"]], clause["interval"])
        kept.append(clause)
    new["clauses"] = kept
    new["sources"] = _sources_at(repo, head, new["sources"], registry)
    checked_manifest(repo, new)
    return new


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["repin"])
    p.add_argument("--repo", type=Path, default=ROOT)
    p.add_argument("--manifest", type=Path, default=HERE/"document-justifications.json")
    p.add_argument("--report", type=Path, required=True, help="report.json from document_sensor.py at the reviewed commit")
    p.add_argument("--acknowledge", nargs="*", default=[], help="reviewed clause IDs")
    p.add_argument("--interval", action="append", default=[], help="ID=START,END in the new document text")
    p.add_argument("--drop", action="append", default=[])
    a = p.parse_args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    report = json.loads(a.report.read_text(encoding="utf-8"))
    intervals = {}
    for item in a.interval:
        id, span = item.split("=", 1)
        intervals[id] = [int(x) for x in span.split(",")]
    new = repin(a.repo, manifest, report, acknowledge=set(a.acknowledge), intervals=intervals, drop=a.drop)
    a.manifest.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("REPINNED", new["anchor_commit"], len(new["clauses"]))


if __name__ == "__main__":
    main()
