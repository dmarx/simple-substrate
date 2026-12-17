# experiments/git-file-sensor/span_sensor.py
"""Citation spans: documentation text tagged in place with what it relies on.

Each citation in a span marker (span_markers.py) carries a stamp: a hex
prefix of the digest of its target when the citation was last affirmed.
A scan at an exact commit recomputes each digest:

    test (specified-by)        the unit's implementation (suite_sensor.py), found
                               by locator or, after a rename, by its stamp
    native entry (by label)    the entry's fingerprint in the published record
    contribution:UUID          the archived contribution and the native commit
      (executed-by)            it produced (native_sources.py)
    ci:RUN/JOB (evidence)      a historical pointer: never stamped, never re-fetched

A stamp is the anchor, per citation, so a new span never waits on anyone
else's review. `affirm` computes stamps from the working tree: write the
span, affirm it, commit once. Affirming a flagged span after review is the
acknowledgement that clears it.

    python -I span_sensor.py scan --head SHA --output DIR [--enforce]
    python -I span_sensor.py affirm --unstamped
    python -I span_sensor.py affirm --span docs/acceptance.md#I1-reliance [...]
"""
import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import commit_id
from simple_substrate import Conflict, Store
import native_sources
import span_markers
import suite_sensor
import tree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "project-record/baseline/"
STAMP_LENGTH = 12
NATIVE = {"governed-by", "evidence", "proposed-scope", "standing-of", "interpreted-by"}
CI = re.compile(r"ci:(\d+)/(\d+)\Z")
CONTRIBUTION = re.compile(r"contribution:([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\Z")
REVIEW = ("changed", "renamed", "unknown", "invalid-relation")
ENFORCED = ("malformed-marker", "unclosed-span", "unopened-close", "duplicate-span", "unstamped")


class Sources:
    """Everything a citation can resolve against, at one commit (None: the working tree), read lazily."""

    def __init__(self, repo, commit):
        self.repo, self.commit = repo, commit
        self._units = self._index = self._fingerprints = None

    def units(self):
        if self._units is None:
            self._units = suite_sensor.units_at(self.repo, self.commit, problems=[])
        return self._units

    def index(self):
        """Native record label -> entry, scheme and standing, from the published index."""
        if self._index is None:
            raw = tree.text(self.repo, self.commit, BASE + "index.json")
            rows = json.loads(raw)["entries"] if raw else []
            value = lambda v: json.loads(v) if v else None
            self._index = {value(r["code"]): {"entry": r["id"].rsplit("/", 1)[1].rstrip(">"),
                                              "scheme": value(r.get("scheme")), "status": value(r.get("status"))}
                           for r in rows if r.get("code")}
        return self._index

    def _view(self):
        """The published record at this commit, restored once on first use and kept until close()."""
        if self._fingerprints is None:
            from luria_sdk import restore
            base = json.loads(tree.text(self.repo, self.commit, BASE + "base.json"))
            data = tree.text(self.repo, self.commit, BASE + "base.nq").encode("utf-8")
            self._tmp = TemporaryDirectory()
            restore(Path(self._tmp.name)/"record", base, data, trusted_sha256=base["sha256"])
            self._store = Store(Path(self._tmp.name)/"record")
            self._fingerprints = {}
        return self._store.read()

    def fingerprint(self, entry):
        if self._fingerprints is None or entry not in self._fingerprints:
            with self._view() as view:
                self._fingerprints[entry] = native_sources.native_entry(view, {"entry": entry})["fingerprint"]
        return self._fingerprints[entry]

    def executed(self, contribution):
        """Fingerprint of an archived contribution and its native commit; Conflict if it cannot be bound."""
        folder = native_sources.CONTRIBUTIONS + contribution + "/"
        receipt = tree.text(self.repo, self.commit, folder + "receipt.json")
        body = tree.text(self.repo, self.commit, folder + "contribution.json")
        with self._view() as view:
            return native_sources.executed_contribution(view, contribution, receipt, body)

    def close(self):
        if self._fingerprints is not None:
            self._store.close()
            self._tmp.cleanup()
            self._fingerprints = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

def resolve(sources, citation):
    """State of one citation: unchanged, changed, renamed, insensitive, unstamped, unknown,
    invalid-relation or historical-reference, with the digest observed now."""
    relation, target, stamp = citation["relation"], citation["target"], citation["stamp"]
    result = {**citation, "observed": target, "digest": None}
    if relation == "specified-by":
        units = sources.units()
        unit = units.get(target)
        if unit is None and stamp:
            same = [u for u in units.values() if u["implementation"].startswith(stamp)]
            unit = same[0] if len(same) == 1 else None
        if unit is None:
            return {**result, "kind": "test", "state": "unknown", "error": "no such test"}
        result.update(kind="test", observed=unit["locator"], digest=unit["implementation"])
        if not unit["docs_sensitive"]:
            return {**result, "state": "insensitive", "reason": unit["reason"]}
        if unit["locator"] != target:
            return {**result, "state": "renamed"}
    elif (c := CONTRIBUTION.match(target)) or relation == "executed-by":
        if not (c and relation == "executed-by"):
            return {**result, "kind": "executed-action", "state": "invalid-relation"}
        try:
            result.update(kind="executed-action", digest=sources.executed(c.group(1)))
        except Conflict as exc:
            return {**result, "kind": "executed-action", "state": "unknown", "error": str(exc)}
    elif CI.match(target):
        state = "historical-reference" if relation == "evidence" else "invalid-relation"
        return {**result, "kind": "ci-observation", "state": state}
    elif relation in NATIVE:
        entry = sources.index().get(target)
        if entry is None:
            return {**result, "kind": "native-entry", "state": "unknown", "error": "no such record entry"}
        result.update(kind="native-entry", scheme=entry["scheme"], standing=entry["status"])
        valid = {"governed-by": entry["scheme"] == "DECISION" and entry["status"] == "Active",
                 "proposed-scope": entry["status"] == "Proposed",
                 "interpreted-by": entry["scheme"] == "CONCEPT"}.get(relation, True)
        if not valid:
            return {**result, "state": "invalid-relation"}
        result["digest"] = sources.fingerprint(entry["entry"])
    else:
        return {**result, "kind": None, "state": "invalid-relation"}
    if stamp is None:
        return {**result, "state": "unstamped"}
    return {**result, "state": "unchanged" if result["digest"].startswith(stamp) else "changed"}


def documents(repo, commit):
    """Markdown files that hold markers: path -> (text, spans, problems)."""
    result = {}
    for path in tree.files(repo, commit):
        if not path.endswith(".md"):
            continue
        text = tree.text(repo, commit, path)
        if text and "cite" in text and "<!--" in text:
            spans, problems = span_markers.parse(text)
            if spans or problems:
                result[path] = (text, spans, problems)
    return result


def test_citations(repo, commit):
    """Test locator -> path#id of every span citing it (markers only; nothing resolved)."""
    result = {}
    for path, (_, spans, _) in documents(repo, commit).items():
        for span in spans:
            for c in span["citations"]:
                if c["relation"] == "specified-by":
                    result.setdefault(c["target"], []).append(path + "#" + span["id"])
    return {k: sorted(set(v)) for k, v in result.items()}


def scan(repo, observed):
    observed = commit_id(repo, observed)
    spans, findings = [], []
    with Sources(repo, observed) as sources:
        _scan(repo, observed, sources, spans, findings)
    findings.sort(key=lambda f: (f["path"], f["line"], f["kind"]))
    return {"format": 1, "observed_head": observed, "spans": spans, "findings": findings,
            "counts": {"spans": len(spans), "citations": sum(len(s["citations"]) for s in spans),
                       "review_required": sum(s["review_required"] for s in spans)},
            "scope": "Cited spans and the current digests of what they cite. Not whether the text "
                     "follows from its sources; text outside spans is not watched here."}


def _scan(repo, observed, sources, spans, findings):
    for path, (text, found, problems) in sorted(documents(repo, observed).items()):
        findings += [{**p, "path": path} for p in problems]
        for span in found:
            citations = [resolve(sources, c) for c in span["citations"]]
            review = any(c["state"] in REVIEW for c in citations)
            a, b = span["interval"]
            spans.append({"path": path, "id": span["id"], "line": span["line"], "reason": span["reason"],
                          "text_sha256": suite_sensor._digest(text[a:b]),
                          "citations": [{k: v for k, v in c.items() if k != "digest"} for c in citations],
                          "review_required": review})
            findings += [{"kind": c["state"], "path": path, "line": span["line"], "id": span["id"],
                          "relation": c["relation"], "target": c["target"], "observed": c["observed"]}
                         for c in citations if c["state"] in REVIEW + ("unstamped",)]


def enforced(report):
    return sorted(f["path"] + ":" + str(f["line"]) for f in report["findings"] if f["kind"] in ENFORCED)


def affirm(repo, spans=(), unstamped=False):
    """Stamp citations from the working tree; return the affirmed span ids.

    Named spans (the review of a flagged span) get every citation restamped,
    and a renamed test re-cited at its new locator. With unstamped, spans
    with a missing stamp get only the missing stamps. A citation that cannot
    be resolved is refused for a named span and skipped otherwise.
    """
    with Sources(repo, None) as sources:
        return _affirm(repo, set(spans), unstamped, sources)


def _affirm(repo, wanted, unstamped, sources):
    done = []
    docs = documents(repo, None)
    known = {path + "#" + s["id"] for path, (_, found, _) in docs.items() for s in found}
    missing = sorted(wanted - known)
    if missing:
        raise Conflict("no such span: " + ", ".join(missing))
    for path, (text, found, _) in docs.items():
        for span in sorted(found, key=lambda s: s["marker"][0], reverse=True):
            key = path + "#" + span["id"]
            named = key in wanted
            if not named and not (unstamped and any(c["stamp"] is None and not CI.match(c["target"])
                                                    for c in span["citations"])):
                continue
            resolved = [resolve(sources, c) for c in span["citations"]]
            bad = [c for c in resolved if c["state"] in ("unknown", "invalid-relation")]
            if bad:
                if named:
                    raise Conflict(key + ": cannot affirm " + ", ".join(c["relation"] + " " + c["target"] for c in bad))
                continue
            citations = []
            for c in resolved:
                keep = not named and c["stamp"] is not None
                stamp = c["stamp"] if keep or c["digest"] is None else c["digest"][:STAMP_LENGTH]
                citations.append((c["relation"], c["target"] if keep else c["observed"], stamp))
            text = span_markers.restamp(text, span, citations)
            done.append(key)
        (Path(repo)/path).write_text(text, encoding="utf-8")
    return sorted(done)


def annotations(report):
    result = []
    for f in report["findings"]:
        where = f"file={f['path']},line={f['line']}"
        if f["kind"] in ENFORCED:
            why = f.get("error") or (f"{f.get('relation')} {f.get('target')} has no stamp; run span_sensor.py affirm --unstamped"
                                     if f["kind"] == "unstamped" else f["kind"])
            result.append(f"::error {where},title=Citation span {f.get('id')}::{f['kind']}: {why}")
        else:
            moved = f" (now {f['observed']})" if f["observed"] != f["target"] else ""
            result.append(f"::warning {where},title=Citation span {f['id']}::{f['kind']}: {f['relation']} "
                          f"{f['target']}{moved}. Review the span, then span_sensor.py affirm --span {f['path']}#{f['id']}.")
    return result


def summary(report):
    c = report["counts"]
    lines = ["## Citation spans", "", "- Observed commit: `" + report["observed_head"] + "`",
             f"- Spans: {c['spans']}; citations: {c['citations']}; spans needing review: {c['review_required']}", ""]
    for s in report["spans"]:
        mark = "needs review" if s["review_required"] else "ok"
        cites = "; ".join(f"{x['relation']} {x['target']}: {x['state']}" for x in s["citations"])
        lines.append(f"- `{s['path']}#{s['id']}` ({mark}): {cites}")
    other = [f for f in report["findings"] if f["kind"] in ENFORCED and f["kind"] != "unstamped"]
    lines += [""] + [f"- {f['kind']} at `{f['path']}:{f['line']}`" for f in other]
    return "\n".join(lines).rstrip() + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["scan", "affirm"])
    p.add_argument("--repo", type=Path, default=ROOT)
    p.add_argument("--head", help="exact observed Git commit (scan)")
    p.add_argument("--output", type=Path)
    p.add_argument("--enforce", action="store_true", help="exit nonzero on markup problems or missing stamps")
    p.add_argument("--span", action="append", default=[], help="path#id of a reviewed span to affirm")
    p.add_argument("--unstamped", action="store_true", help="fill in missing stamps only")
    a = p.parse_args()
    if a.command == "affirm":
        print("AFFIRMED", json.dumps(affirm(a.repo, a.span, a.unstamped)))
        return
    if not (a.head and a.output):
        sys.exit("scan needs --head and --output")
    report = scan(a.repo, a.head)
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output/"report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    text = summary(report)
    (a.output/"summary.md").write_text(text, encoding="utf-8")
    print(text)
    for line in annotations(report):
        print(line)
    failing = enforced(report)
    print("SPAN_SENSOR_OK", json.dumps({**report["counts"], "enforced": len(failing)}))
    if a.enforce and failing:
        sys.exit("citation spans: " + ", ".join(failing))


if __name__ == "__main__":
    main()
