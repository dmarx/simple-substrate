# experiments/path-queries/migration.py
"""Measure 6 of WS-022: what moving a real record to each arm would touch.

    python -I experiments/path-queries/migration.py --record project-record --output results

Counts, on the record's published base:
- quads in the current state and in history, and the assertions among them;
- A1: the derived triples to add (one per distinct live relation);
- A2: per assertion, `ss:source`, `ss:predicate` and `ss:target` are replaced
  by one `rdf:reifies` triple term, plus one asserted triple per distinct
  live relation. History deltas hold the same assertion triples, so either
  history is rewritten or format-1 archives replay through a converter;
- the check language: profile checks, native CHECK entries, and how many
  name the assertion shape A2 changes. Any SQL arm rewrites every one;
- the published contributions a format change must keep replaying.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from pyoxigraph import DefaultGraph, RdfFormat, parse

NS = "urn:simple-substrate:v3:"
TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
SHAPE = ("ss:source", "ss:target", "ss:predicate", NS + "source", NS + "target", NS + "predicate", "Assertion")


def inventory(record: Path) -> dict:
    base = record / "baseline"
    quads = list(parse(path=base / "base.nq", format=RdfFormat.N_QUADS))
    current = [q for q in quads if isinstance(q.graph_name, DefaultGraph)]
    kinds = Counter(q.object.value for q in current if q.predicate.value == TYPE)
    live = {q.subject for q in current if q.predicate.value == TYPE and q.object.value == NS + "Assertion"}
    parts = {}
    for q in current:
        if q.subject in live and q.predicate.value in (NS + "source", NS + "predicate", NS + "target"):
            parts.setdefault(q.subject, {})[q.predicate.value.rsplit(":", 1)[1]] = q.object
    relations = {(p["source"], p["predicate"], p["target"]) for p in parts.values()}
    assertions = kinds[NS + "Assertion"] + kinds[NS + "RetiredAssertion"]
    shape_preds = {NS + "source", NS + "predicate", NS + "target"}
    history_shape = sum(1 for q in quads if not isinstance(q.graph_name, DefaultGraph) and q.predicate.value in shape_preds)
    profile = json.loads((record / "profile.json").read_text(encoding="utf-8"))
    checks = [c["query"] for c in profile.get("checks", [])]
    index = json.loads((base / "index.json").read_text(encoding="utf-8"))
    entries = index["entries"] if isinstance(index, dict) else index
    native_checks = [e for e in entries if json.loads(e.get("scheme", '""')) == "CHECK"]
    return {
        "generation": json.loads((base / "base.json").read_text(encoding="utf-8"))["generation"],
        "quads": {"total": len(quads), "current": len(current), "history": len(quads) - len(current)},
        "assertions": {"live": kinds[NS + "Assertion"], "retired": kinds[NS + "RetiredAssertion"],
                       "distinct_live_relations": len(relations)},
        "A1": {"derived_triples_added": len(relations)},
        "A2": {"current_quads_removed": 3 * assertions, "current_quads_added": assertions + len(relations),
               "history_shape_quads_to_rewrite_or_convert": history_shape},
        "checks": {"profile": len(checks), "native_check_entries": len(native_checks),
                   "native_check_entries_active": sum(1 for e in native_checks if json.loads(e.get("status", '""')) == "Active"),
                   "profile_using_property_paths": sum(1 for c in checks if "+" in c or "*" in c),
                   "profile_naming_assertion_shape": sum(1 for c in checks if any(s in c for s in SHAPE)),
                   "rewritten_for_sql": len(checks) + len(native_checks)},
        "published_contributions": sum(1 for d in (record / "contributions").iterdir() if d.is_dir()),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args(argv)
    data = inventory(a.record)
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "migration.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
