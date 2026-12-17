# experiments/in-force-conversion/parity.py
"""Convert a legacy checkout and compare the designed gate with the legacy gate, site by site.

    python -I experiments/in-force-conversion/parity.py --root PATH/TO/nucleation --output DIR [--plant] [--enforce]

Run with the luria version the checkout pins, and the SDK, installed. The
checkout must be clean. Writes DIR/report.json: the conversion counts, both
gates' findings on the checkout, and the volume of every legacy in-force
class not imported (DEC-012). `--plant` then appends retired citations to
one working document, compares again, and restores the file: both gates
must flag the bare ones, and only the legacy gate the history mention.
`--enforce` exits 1 unless both comparisons hold.
"""
import argparse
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


def run(root, legacy, spec, t, tag):
    t0 = perf_counter()
    inputs, (docs, result) = legacy.inventory(root)
    t[f"{tag}_legacy_scan_s"] = perf_counter() - t0
    verdict = legacy.oracle(root, docs, result, spec)
    with TemporaryDirectory() as tmp, Store(Path(tmp) / "db") as db:
        t0 = perf_counter()
        counts = convert.convert(db, inputs, gate=spec)
        t[f"{tag}_convert_s"] = perf_counter() - t0
        with db.read() as r:
            (severity, query), = convert.checks(r).values()
            t0 = perf_counter()
            native = convert.findings(r, query)
            t[f"{tag}_check_s"] = perf_counter() - t0
    return inputs, (docs, result), verdict, native, counts, query


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--root", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--plant", action="store_true")
    p.add_argument("--enforce", action="store_true")
    a = p.parse_args(argv)
    root, out = Path(a.root).resolve(), Path(a.output).resolve()  # before chdir below
    assert not git(root, "status", "--porcelain"), "source checkout must be clean"
    out.mkdir(parents=True, exist_ok=False)
    os.chdir(root)  # luria reads its configuration from the working directory
    import legacy
    spec, _ = legacy.gate_spec(root)
    assert spec, "the checkout has no working-documents gate to convert"
    t = {}
    inputs, (docs, result), verdict, native, counts, query = run(root, legacy, spec, t, "corpus")
    report = {"source": {"head": git(root, "rev-parse", "HEAD")}, "gate": spec, "counts": counts,
              "corpus": compare(verdict, native), "query": query,
              "not_imported": legacy.not_imported(root, docs, result)}
    ok = report["corpus"]["equal"]
    if a.plant:
        plan = legacy.plan(inputs, spec)
        try:
            made = legacy.apply(root, plan)
            _, _, verdict2, native2, _, _ = run(root, legacy, spec, t, "planted")
        finally:
            git(root, "checkout", "--", plan["path"])
        assert not git(root, "status", "--porcelain"), "planted file was not restored"
        planted = {"plan": plan, "bare_sites": sorted(made["bare"]), "history_site": made["history"],
                   "legacy_new": sorted(verdict2 - verdict), "native_new": sorted(native2 - native),
                   "lost": sorted((verdict | native) - (verdict2 | native2))}
        planted["holds"] = (set(map(tuple, planted["native_new"])) == made["bare"]
                            and set(map(tuple, planted["legacy_new"])) == made["bare"] | {made["history"]}
                            and not planted["lost"])
        report["planted"] = planted
        ok = ok and planted["holds"]
    report["timings"] = {k: round(v, 2) for k, v in t.items()}
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True, default=list) + "\n")
    c = report["corpus"]
    print(f"corpus: legacy {c['legacy']}, native {c['native']}, matched {c['matched']}, equal {c['equal']}")
    if a.plant:
        pl = report["planted"]
        print(f"planted: bare {len(pl['bare_sites'])}, legacy new {len(pl['legacy_new'])}, "
              f"native new {len(pl['native_new'])}, holds {pl['holds']}")
    print(json.dumps(report["counts"]), json.dumps(report["timings"]))
    print(json.dumps({k: {x: y for x, y in v.items() if x != "reason"} for k, v in report["not_imported"].items()}))
    return 1 if a.enforce and not ok else 0


if __name__ == "__main__":
    sys.exit(main())
