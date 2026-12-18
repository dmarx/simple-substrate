# experiments/path-queries/extract.py
"""Read the path-query corpus from a nucleation checkout (WS-022).

Run from the checkout's root with the luria version it pins (2.0.0 for
staging 85ec15fd). The relations are luria's own `held/4` reading, so a
relation stated only on its converse side is read once, on its forward
field, exactly as luria's chains and reliance closure read it. Also writes
luria's own `dependents` counts (clingo, `logic/reliance.lp`), an oracle
for F2 that shares no code with this experiment.
"""
import argparse
import json
from pathlib import Path

FIELDS = ("superseded_by", "rests_on", "grounds", "uses", "presupposes",
          "extends", "corrects", "concludes")


def corpus():
    from luria import logic, ref_status, reliance
    docs = ref_status.load_docs()
    held = logic.derive("relations")["held"]
    edges = sorted({(c, f, x) for _, f, c, x in held if f in FIELDS})
    return {
        "docs": sorted([d.code, d.code.rsplit("-", 1)[0], d.status] for d in docs.values()),
        "edges": [list(e) for e in edges],
        "luria_dependents": dict(sorted(reliance.dependents().items())),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args(argv)
    data = corpus()
    a.output.write_text(json.dumps(data, indent=0) + "\n", encoding="utf-8")
    print(f"{len(data['docs'])} docs, {len(data['edges'])} edges -> {a.output}")


if __name__ == "__main__":
    main()
