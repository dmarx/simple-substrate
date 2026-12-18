# experiments/path-queries/rollback.py
"""W6 of WS-022: what rolling back costs, apart from what checking costs.

    python -I experiments/path-queries/rollback.py --corpus corpus.json --output results

Per arm and scale, one transaction of N writes (new `uses` assertions
between existing entries, which cannot close a supersession cycle) runs
twice: once ending in commit, once in rollback. Both paths do the same
check work, and the expectation alone decides the outcome:
- `trivial`: `ASK {}` (SQL: `SELECT 1`). This isolates the cost of
  applying and then publishing or discarding the writes.
- `global`: the arm's supersession-cycle check, fully evaluated. This is
  the cost run 2 measured per write, at transaction sizes above one.
The Oxigraph arms use the forked binding's `checked_update`, where a failed
expectation discards the transaction. The SQL arms use `BEGIN`, the writes,
the check, then `COMMIT` or `ROLLBACK`. Every run checks that a commit
added exactly N live assertions and a rollback none.
"""
import argparse
import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus  # noqa: E402
from oxigraph_arms import A0, A1, A2, PREFIX  # noqa: E402
from sql_arms import CYCLE, SQL_ARMS  # noqa: E402

ARMS = (A0, A1, A2) + SQL_ARMS
SIZES = (1, 100, 10_000)


def ops(data, n, tag):
    docs = sorted(data.docs)
    return [(f"{tag}-{i}", docs[(i * 7919) % len(docs)], "uses", docs[(i * 104729 + 1) % len(docs)]) for i in range(n)]


def count_live(arm):
    if hasattr(arm, "store"):
        q = "SELECT (COUNT(*) AS ?n) { ?a a ss:Assertion }"
        return int(next(iter(arm.store.query(PREFIX + q)))[0].value)
    return arm.rows("SELECT count(*) FROM a WHERE live")[0][0]


def oxigraph_txn(arm, writes, mode, commit):
    update = PREFIX + " ; ".join(arm.connect_update(i, s, f, t) for i, s, f, t in writes)
    if mode == "trivial":
        check = (PREFIX + "ASK {}", "true" if commit else "false")
    else:
        check = (PREFIX + arm.check, "false" if commit else "true")
    start = perf_counter()
    accepted, _ = arm.store.checked_update(update, [check])
    elapsed = perf_counter() - start
    assert accepted is commit
    return elapsed


def insert(arm, writes, chunk=1000):
    """Multi-row VALUES in chunks: DuckDB's executemany inserts row by row (1.75 s for
    10,000 rows at 1x), and SQLite caps a statement at 32,766 parameters."""
    for k in range(0, len(writes), chunk):
        part = writes[k:k + chunk]
        sql = "INSERT INTO a VALUES " + ", ".join(["(?, ?, ?, ?, true)"] * len(part))
        arm.db.execute(sql, [v for w in part for v in w])


def sql_txn(arm, writes, mode, commit):
    start = perf_counter()
    arm.db.execute("BEGIN")
    insert(arm, writes)
    arm.rows("SELECT 1" if mode == "trivial" else CYCLE)
    arm.db.execute("COMMIT" if commit else "ROLLBACK")
    return perf_counter() - start


def probe(arm_class, data, reps):
    arm = arm_class(data)
    txn = oxigraph_txn if hasattr(arm, "store") else sql_txn
    out = {}
    for mode in ("trivial", "global"):
        if mode == "global" and arm_class is A0:
            out[mode] = "not run: no expressible cycle check"
            continue
        for n in SIZES:
            for commit in (True, False):
                times = []
                for r in range(reps if n < 10_000 else max(3, reps // 4)):
                    writes = ops(data, n, f"{mode}-{n}-{commit}-{r}")
                    before = count_live(arm)
                    times.append(txn(arm, writes, mode, commit))
                    assert count_live(arm) - before == (n if commit else 0)
                key = f"{mode}/{n}/{'commit' if commit else 'rollback'}"
                out[key] = round(1000 * statistics.median(times), 2)
                print(f"  {arm_class.name} {key}: {out[key]} ms", flush=True)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--scales", default="1,100")
    p.add_argument("--reps", type=int, default=12)
    a = p.parse_args(argv)
    base, _ = corpus.load(a.corpus)
    report = {"reps": a.reps, "sizes": list(SIZES), "scales": {}}
    for k in [int(s) for s in a.scales.split(",")]:
        print(f"scale {k}x", flush=True)
        data = corpus.plant(corpus.scale(base, k), 25)
        report["scales"][str(k)] = {arm.name: probe(arm, data, a.reps) for arm in ARMS}
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output / "rollback.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
