# experiments/path-queries/write_bench.py
"""Measures 4 and 5 of WS-022: checked writes, and the canonical form a digest hashes.

    python -I experiments/path-queries/write_bench.py --corpus corpus.json --output results

Needs the forked binding's `checked_update` for A1 and A2. Per arm and
scale, on the planted corpus:
- canonical: time and bytes to produce the sorted canonical text and its
  SHA-256 (A1 also without its derived graph, which is rebuildable);
- writes: five workloads of `--writes` writes each, every write its own
  checked transaction refusing a supersession cycle. W1 connects a
  supersession that cannot close a cycle, W2 retires one, W3 gives an ARG
  a new premise and W4 rejects an ARG (both re-derive `argued_from` in A1
  and A2), W5 tries to close a cycle and must be refused. A0 has no
  expressible cycle check, so its writes are unchecked and it skips W5.
Every write's acceptance must equal the oracle's, and afterwards every
feature must equal the oracle on the corpus the accepted writes leave.
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus  # noqa: E402
import oracle  # noqa: E402
import writes  # noqa: E402
from oxigraph_arms import A0, A1, A2, SCOPED  # noqa: E402
from sql_arms import SQL_ARMS, SQL_SCOPED  # noqa: E402

ARMS = (A0, A1, A2) + SCOPED + SQL_ARMS + SQL_SCOPED


def workloads(data, n):
    """Deterministic write workloads over `data`."""
    succ = {s for s, _ in data.held(corpus.SUPERSESSION)}
    live_sup = [a for a in data.assertions if a[4] and a[2] == "superseded_by"]
    docs = sorted(data.docs)
    sinks = [c for c in docs if c not in succ]
    concluding = sorted({s for _, s, f, _, live in data.assertions if live and f == "concludes"
                         and data.scheme(s) == "ARG" and data.status(s) != "Rejected"})
    claims = [c for c in docs if data.scheme(c) == "CLAIM"]
    step = max(1, len(sinks) // (2 * n))
    w1 = [("connect", f"w1-{i}", sinks[2 * i * step], "superseded_by", sinks[(2 * i + 1) * step]) for i in range(n)]
    w2 = [("retire", a[0]) for a in live_sup[:n]]
    w3 = [("connect", f"w3-{i}", g, "rests_on", claims[(i * 7919) % len(claims)]) for i, g in enumerate(concluding[:n])]
    w4 = [("status", g, "Rejected") for g in concluding[n:2 * n]]
    w5 = [("connect", f"w5-{i}", a[3], "superseded_by", a[1]) for i, a in enumerate(live_sup[n:2 * n])]
    return {"W1-connect-supersession": w1, "W2-retire-supersession": w2, "W3-connect-arg-premise": w3,
            "W4-reject-arg": w4, "W5-close-cycle-refused": w5}


def ms(times):
    return {"median_ms": round(1000 * statistics.median(times), 2),
            "p95_ms": round(1000 * sorted(times)[max(0, round(0.95 * len(times)) - 1)], 2), "n": len(times)}


def canonical(arm):
    out = {}
    for label, kwargs in (("all", {}), ("without_derived", {"derived": False})):
        if kwargs and arm.__class__ is not A1:
            continue
        start = perf_counter()
        text = arm.canonical(**kwargs).encode("utf-8")
        hashlib.sha256(text).hexdigest()
        out[label] = {"seconds": round(perf_counter() - start, 3), "bytes": len(text)}
    return out


def bench_arm(arm_class, data, loads):
    arm, mirror = arm_class(data), data
    row = {"canonical": canonical(arm), "workloads": {}}
    agree = True
    for name, ops in loads.items():
        if arm_class is A0 and name.startswith("W5"):
            row["workloads"][name] = "not run: no expressible cycle check"
            continue
        times = []
        for op in ops:
            accepted, mirror = writes.expect(mirror, op)
            start = perf_counter()
            got = writes.perform(arm, op)
            times.append(perf_counter() - start)
            agree &= got == accepted
        row["workloads"][name] = ms(times)
        print(f"  {arm_class.name} {name}: {row['workloads'][name]}", flush=True)
    want = oracle.features(mirror)
    row["acceptance_matches_oracle"] = agree
    row["features_match_oracle_after"] = all(arm.run(f) == v for f, v in want.items())
    print(f"  {arm_class.name}: acceptance {agree}, features {row['features_match_oracle_after']}, "
          f"canonical {row['canonical']}", flush=True)
    return row


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--scales", default="1,10,100")
    p.add_argument("--writes", type=int, default=20)
    p.add_argument("--plant-every", type=int, default=25)
    p.add_argument("--arms", help="comma-separated arm names to run (default: all)")
    p.add_argument("--label", help="results file suffix: write-path-<label>.json")
    p.add_argument("--enforce", action="store_true")
    a = p.parse_args(argv)
    base, _ = corpus.load(a.corpus)
    report = {"writes_per_workload": a.writes, "plant_every": a.plant_every, "scales": {}}
    for k in [int(s) for s in a.scales.split(",")]:
        print(f"scale {k}x", flush=True)
        data = corpus.plant(corpus.scale(base, k), a.plant_every)
        loads = workloads(data, a.writes)
        arms = [arm for arm in ARMS if not a.arms or arm.name in a.arms.split(",")]
        report["scales"][str(k)] = {arm.name: bench_arm(arm, data, loads) for arm in arms}
    a.output.mkdir(parents=True, exist_ok=True)
    name = f"write-path-{a.label}.json" if a.label else "write-path.json"
    (a.output / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    ok = all(r["acceptance_matches_oracle"] and r["features_match_oracle_after"]
             for s in report["scales"].values() for r in s.values())
    print("ALL CORRECT" if ok else "MISMATCH")
    return 0 if ok or not a.enforce else 1


if __name__ == "__main__":
    sys.exit(main())
