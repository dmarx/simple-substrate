# experiments/git-file-sensor/span_attribution.py
"""Attribute citation spans natively: one SPAN_CITATION entry per span.

A span (SPANS.md) stays authoritative where it is written, in Markdown in
Git. Its native entry records what the documentation relies on as typed
references the record can query and check: governing decisions, evidence,
interpreting concepts. Its external citations (tests, executed
contributions, CI pointers) and every stamp are kept as canonical text,
next to the span's external address at the commit it was read from. No
documentation text is copied into the record.

Each contribution carries the same additive profile amendment, so any one
of them can be filed first and the others reconcile against it. Attributing
a span does not endorse the text or the sources it cites. This tool
prepares contributions; it never publishes them.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_substrate import Conflict, Store
from luria_sdk import contribution, load, review, snapshot
from luria_sdk.runtime import canonical
from native_sources import ROOT, digest, require, restore_at
from repository import REPOSITORY_ID
import span_sensor
import tree

SCHEME_NAME = "SPAN_CITATION"
ACTION = "attribute-span-citation"
ACTOR = "Assistant (project-record contribution; documentation citations attributed)"
REPOSITORY = "dmarx/simple-substrate"
# Native relation -> (typed reference field, target schemes). Narrow on
# purpose, following the record's own evidence -> OBSERVATION convention:
# a citation outside these is refused, which is the signal to widen them.
NATIVE = {"governed-by": ("governed_by", ["DECISION"]),
          "standing-of": ("standing_of", ["DECISION"]),
          "proposed-scope": ("proposed_scope", ["DECISION"]),
          "evidence": ("evidence", ["OBSERVATION"]),
          "interpreted-by": ("interpreted_by", ["CONCEPT"])}
ATTRIBUTABLE = ("unchanged", "historical-reference")
ARCHIVE = "project-record/contributions/"
SUBMITTED = "project-record/submitted/"


def extend(old):
    """The profile with the SPAN_CITATION grammar added; refuses a conflicting declaration."""
    p = deepcopy(old)
    fields = {
        "code": {"kind": "text", "many": False, "required": False},
        "status": {"kind": "vocabulary", "many": False, "closed": True, "terms": {"Cited": {}}},
        "span": {"kind": "text", "many": False, "required": True,
                 "blurb": "Canonical external address: repository path, span id, the commit read and "
                          "the sha256 of the span text. The text itself stays in Git."},
        "citations": {"kind": "text", "many": True, "required": True,
                      "blurb": "Every citation as written: relation, target and stamp. External "
                               "targets (tests, executed contributions, CI runs) live only here."},
        "provenance": {"kind": "text", "many": False, "required": True},
    }
    for relation, (name, targets) in NATIVE.items():
        fields[name] = {"kind": "reference", "many": True, "required": False, "targets": targets,
                        "blurb": "Native entries the span cites as " + relation + ". Reliance by "
                                 "documentation text, not endorsement of it."}
    scheme = {"title": "Span citation",
              "blurb": "What one span of repository documentation relies on, addressed in Git "
                       "without copying its text.",
              "fields": fields}
    inputs = ["span", "citations", "provenance"] + [name for name, _ in NATIVE.values()]
    action = {"operation": "create", "scheme": SCHEME_NAME, "label": "Attribute a documentation span's citations",
              "inputs": inputs, "required": ["span", "citations", "provenance"],
              "fixed": {"status": "Cited"}, "allocate_label": {"field": "code", "prefix": "CITE-", "width": 3}}
    for family, key, value in ((p["catalog"]["schemes"], SCHEME_NAME, scheme), (p["actions"], ACTION, action)):
        if key in family and family[key] != value:
            raise Conflict("incompatible existing span citation declaration: " + key)
        family[key] = value
    return p


def address(span, commit):
    return {"commit": commit, "path": span["path"], "span": span["id"], "text_sha256": span["text_sha256"]}


def written(span):
    return [{"relation": c["relation"], "target": c["target"], "stamp": c["stamp"]} for c in span["citations"]]


def contribution_id(span):
    """Computed, not assigned: an unchanged span is the same contribution at any commit.

    The commit read is provenance in the inputs, not identity, so a span
    attributed once keeps reading as attributed until its text, reason or
    citations change."""
    key = digest({"path": span["path"], "span": span["id"], "text_sha256": span["text_sha256"],
                  "citations": written(span), "reason": span["reason"]})
    return uuid5(UUID(REPOSITORY_ID), "span-citation/" + key)


def inputs_for(span, index, commit):
    """Action inputs for one scanned span; refuses a span whose citations are not settled."""
    where = span["path"] + "#" + span["id"]
    require(not span["review_required"], "span needs review before attribution: " + where)
    references = {}
    for c in span["citations"]:
        require(c["state"] in ATTRIBUTABLE, where + ": " + c["target"] + " is " + c["state"])
        if c["kind"] != "native-entry":
            continue
        entry = index.get(c["target"])
        require(entry is not None, where + ": no record entry " + c["target"])
        name, targets = NATIVE[c["relation"]]
        require(entry["scheme"] in targets, where + ": " + c["relation"] + " " + c["target"] + " is a "
                + str(entry["scheme"]) + "; this grammar accepts " + ", ".join(targets))
        references.setdefault(name, [])
        if entry["entry"] not in references[name]:
            references[name].append(entry["entry"])
    url = "https://github.com/" + REPOSITORY + "/blob/" + commit + "/" + span["path"] + "#L" + str(span["line"])
    lines = ["Documentation span [`" + where + "`](" + url + ") at " + commit + ".", "",
             "Reason given: " + span["reason"], "", "Cites:"]
    lines += ["- " + c["relation"] + " " + c["target"] + ("" if c["stamp"] is None else " #" + c["stamp"])
              for c in span["citations"]]
    lines += ["", "The span text stays in Git (sha256 " + span["text_sha256"] + "). This entry records what it "
              "relies on; it does not endorse the text or the sources it cites."]
    return {"title": "Citations of " + where, "body": "\n".join(lines),
            "span": canonical(address(span, commit)),
            "citations": [canonical(c) for c in written(span)],
            "provenance": "Read by span_sensor.py from " + REPOSITORY + " at " + commit + ".",
            **references}


def standing(repo, commit, report):
    """Each span's attribution at a commit: published (an archived receipt), submitted (an
    intent awaiting integration) or unattributed. A changed span is unattributed again."""
    paths = set(tree.files(repo, commit))
    result = {}
    for s in report["spans"]:
        c = str(contribution_id(s))
        state = ("published" if ARCHIVE + c + "/receipt.json" in paths else
                 "submitted" if SUBMITTED + c + ".json" in paths else "unattributed")
        result[s["path"] + "#" + s["id"]] = {"contribution": c, "state": state}
    return result


def prepare(db, report, index):
    """One contribution per scanned span, against the record actually installed in db."""
    commit = report["observed_head"]
    with db.read() as r:
        old = load(r)
        base, _ = snapshot(r)
    p = extend(old)
    return [contribution(base, id=contribution_id(s), actor=ACTOR,
                         reason="Attribute what documentation span " + s["path"] + "#" + s["id"]
                                + " relies on, natively, without copying its text.",
                         action=ACTION, inputs=inputs_for(s, index, commit), profile=None if p == old else p)
            for s in report["spans"]]


def summary(report, states):
    counts = {k: sum(s["state"] == k for s in states.values()) for k in ("published", "submitted", "unattributed")}
    lines = ["# Span attribution", "", "At `" + report["observed_head"] + "`: " +
             ", ".join(str(v) + " " + k for k, v in counts.items()) + ".", ""]
    lines += ["- `" + k + "`: " + v["state"] + " (" + v["contribution"] + ")" for k, v in sorted(states.items())]
    return "\n".join(lines) + "\n", counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["status", "prepare"],
                        help="status: each span published, submitted or unattributed; "
                             "prepare: write a reviewed contribution for every unattributed span")
    parser.add_argument("--head", required=True, help="Full commit SHA whose documentation and published record are read")
    parser.add_argument("--output", type=Path, required=True,
                        help="Nonexistent directory: status writes report.json and summary.md; "
                             "prepare writes <contribution id>.json files")
    args = parser.parse_args()
    head = span_sensor.commit_id(ROOT, args.head)
    report = span_sensor.scan(ROOT, head)
    states = standing(ROOT, head, report)
    args.output.mkdir(parents=True, exist_ok=False)
    if args.command == "status":
        text, counts = summary(report, states)
        (args.output/"report.json").write_text(json.dumps({"format": 1, "observed_head": head, "spans": states},
                                                          indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (args.output/"summary.md").write_text(text, encoding="utf-8")
        for where, s in sorted(states.items()):
            if s["state"] == "unattributed":
                path, _ = where.split("#", 1)
                print("::notice file=" + path + "::span " + where + " has no native attribution "
                      "(span_attribution.py prepare)")
        print("SPAN_ATTRIBUTION_STATUS " + json.dumps(counts, sort_keys=True))
        return
    report = {**report, "spans": [s for s in report["spans"]
                                  if states[s["path"] + "#" + s["id"]]["state"] == "unattributed"]}
    with TemporaryDirectory() as tmp, span_sensor.Sources(ROOT, head) as sources:
        restore_at(ROOT, head, Path(tmp)/"record")
        with Store(Path(tmp)/"record") as db:
            prepared = prepare(db, report, sources.index())
            for c in prepared:
                v = review(db, c)
                require(v["eligible"] and all(x["satisfied"] or x.get("severity") == "advisory"
                                              for x in v["checks"]), "not eligible: " + c["id"])
                (args.output/(c["id"] + ".json")).write_text(
                    json.dumps(c, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("SPAN_ATTRIBUTION_PREPARED " + json.dumps({"head": head, "contributions": len(prepared)}))


if __name__ == "__main__":
    main()
