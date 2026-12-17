# experiments/in-force-conversion/parity.py
"""Convert a legacy checkout's in-force semantics and compare findings site by site.

    python -I experiments/in-force-conversion/parity.py --root PATH/TO/nucleation --output DIR

Run with the luria version the checkout pins, and the SDK, installed. The
checkout must be clean. Writes DIR/report.json and DIR/inventory-summary.json;
`--enforce` exits 1 unless every converted check matches its legacy verdict.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert  # noqa: E402
from simple_substrate import Store  # noqa: E402


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def compare(legacy, native, sample=20):
    return {"legacy": len(legacy), "native": len(native), "matched": len(legacy & native),
            "legacy_only": sorted(legacy - native)[:sample], "native_only": sorted(native - legacy)[:sample],
            "equal": legacy == native}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--root", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--enforce", action="store_true")
    a = p.parse_args(argv)
    root, out = Path(a.root).resolve(), Path(a.output).resolve()  # before chdir below
    assert not git(root, "status", "--porcelain"), "source checkout must be clean"
    out.mkdir(parents=True, exist_ok=False)
    # Luria's scan reads the wall clock for directive expiry, so the converted
    # record's clock is set to the same day: parity holds for that day.
    today = dt.date.today()
    os.chdir(root)  # luria reads its configuration from the working directory
    import legacy
    t = {}
    t0 = perf_counter()
    inputs, (docs, result, _) = legacy.inventory(root, today)
    t["legacy_scan_s"] = perf_counter() - t0
    t0 = perf_counter()
    verdicts, gate = legacy.oracle(root, docs, result)
    t["legacy_verdict_s"] = perf_counter() - t0
    with TemporaryDirectory() as tmp, Store(Path(tmp) / "db") as db:
        t0 = perf_counter()
        counts = convert.convert(db, inputs, gate=gate)
        t["convert_s"] = perf_counter() - t0
        checks, native = {}, {}
        with db.read() as r:
            checks = convert.checks(r)
            for name, query in checks.items():
                t0 = perf_counter()
                native[name] = convert.findings(r, query)
                t[f"check_{name}_s"] = perf_counter() - t0
    report = {"source": {"head": git(root, "rev-parse", "HEAD")}, "as_of": inputs["as_of"],
              "counts": counts, "expired_acknowledgements": sum(1 for x in inputs["annotations"]
                                                               if x["until"] and x["until"] < inputs["as_of"]),
              "checks": {name: compare(verdicts[name], native[name]) for name in checks},
              "queries": checks, "timings": {k: round(v, 2) for k, v in t.items()}}
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    for name, c in report["checks"].items():
        print(f"{name}: legacy {c['legacy']}, native {c['native']}, matched {c['matched']}, equal {c['equal']}")
    print(json.dumps(report["counts"]), json.dumps(report["timings"]))
    return 1 if a.enforce and not all(c["equal"] for c in report["checks"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
