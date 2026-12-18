# experiments/path-queries/bench.py
"""Run every arm over the nucleation corpus and record correctness and latency (WS-022).

    python -I experiments/path-queries/bench.py --corpus corpus.json --output results

The corpus comes from `extract.py`. Before any arm runs, the oracle is held
to two independent answers: OBS-039's supersession figures and luria's own
`dependents` counts. Each scale is planted (`corpus.plant`) so live-only
semantics (F5) is tested everywhere. A feature's latency is the median and
95th percentile of `--runs` timed runs after one warm-up; build is the load,
including any derived data, timed once.
"""
import argparse
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus  # noqa: E402
import oracle  # noqa: E402
from sql_arms import SQL_ARMS  # noqa: E402
from oxigraph_arms import ARMS  # noqa: E402

FEATURES = ("F1-supersession", "F2-reliance", "F3-lines", "F4-argument")


def timed(fn):
    start = perf_counter()
    value = fn()
    return value, perf_counter() - start


def size(answer):
    return len(answer)


def bench(data, runs, arms):
    want, oracle_s = timed(lambda: oracle.features(data))
    out = {"docs": len(data.docs), "assertions": len(data.assertions),
           "retired_assertions": sum(1 for a in data.assertions if not a[4]),
           "answer_sizes": {f: size(v) for f, v in want.items()}, "arms": {}}
    for arm in arms:
        built, build_s = timed(lambda: arm(data))
        row = {"build_s": round(build_s, 4), "features": {}}
        for feature in FEATURES:
            got = built.run(feature)
            times = [timed(lambda: built.run(feature))[1] for _ in range(runs)]
            row["features"][feature] = {
                "correct": got == want[feature],
                "median_ms": round(1000 * statistics.median(times), 2),
                "p95_ms": round(1000 * sorted(times)[max(0, round(0.95 * len(times)) - 1)], 2),
            }
            print(f"  {arm.name} {feature}: {row['features'][feature]}", flush=True)
        out["arms"][arm.name] = row
        del built
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--scales", default="1,10,100")
    p.add_argument("--runs", type=int, default=20)
    p.add_argument("--plant-every", type=int, default=25)
    p.add_argument("--arms", help="comma-separated arm names to run (default: all)")
    p.add_argument("--enforce", action="store_true", help="exit 1 unless every check and every answer is correct")
    a = p.parse_args(argv)
    base, luria_dependents = corpus.load(a.corpus)
    checks = {
        "supersession_profile": oracle.supersession_profile(base),
        "oracle_dependents_equal_luria": oracle.dependents(base) == luria_dependents,
        "luria_premises": len(luria_dependents),
    }
    print(json.dumps(checks), flush=True)
    arms = [arm for arm in ARMS + SQL_ARMS if not a.arms or arm.name in a.arms.split(",")]
    report = {"checks": checks, "plant_every": a.plant_every, "runs": a.runs, "scales": {}}
    for k in [int(s) for s in a.scales.split(",")]:
        print(f"scale {k}x", flush=True)
        report["scales"][str(k)] = bench(corpus.plant(corpus.scale(base, k), a.plant_every), a.runs, arms)
    a.output.mkdir(parents=True, exist_ok=True)
    name = "path-queries.json" if not a.arms else f"path-queries-{'+'.join(arm.name for arm in arms)}.json"
    (a.output / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    ok = checks["oracle_dependents_equal_luria"] and all(
        f["correct"] for s in report["scales"].values() for arm in s["arms"].values() for f in arm["features"].values())
    print("ALL CORRECT" if ok else "MISMATCH")
    return 0 if ok or not a.enforce else 1


if __name__ == "__main__":
    sys.exit(main())
