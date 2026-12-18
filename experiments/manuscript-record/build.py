# experiments/manuscript-record/build.py
"""Build the manuscript record from genesis: install, document (phase 1), strengthen (phase 2).

    python experiments/manuscript-record/build.py --db <new path> [--phase document|strengthen] [--out <dir>]

The database is disposable; data/import.json and the code here are the record's
source. With --out, the snapshot, the check results after each phase and the
configured views are written there.
"""
import json
from pathlib import Path
import sys
import time

import fire
from loguru import logger

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

from simple_substrate import Store  # noqa: E402
from luria_sdk.runtime import install  # noqa: E402
import document  # noqa: E402
import make_profile  # noqa: E402
import strengthen  # noqa: E402
from filing import ACTOR, Filer, cli  # noqa: E402

PHASES = ("document", "strengthen")


def build(db: Path, phase: str = "strengthen", data=None):
    """Build to the end of `phase`; returns the Filer and the check results after each phase."""
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}")
    data = data or json.loads((HERE / "data" / "import.json").read_text(encoding="utf-8"))
    profile = make_profile.profile()  # derived, never read from a copy that can lag the generator
    results = {}
    with Store(db) as store:
        install(store, profile, actor=ACTOR)
        f = Filer(store)
        started = time.monotonic()
        document.run(f, data)
        logger.info(f"document: {len(f.log)} filings in {time.monotonic() - started:.1f}s")
    results["document"] = cli("check", "--db", db)
    if phase == "strengthen":
        with Store(db) as store:
            f.db = store
            started, before = time.monotonic(), len(f.log)
            strengthen.run(f, data)
            results.update(getattr(f, "results", {}))
            logger.info(f"strengthen: {len(f.log) - before} filings in {time.monotonic() - started:.1f}s")
        results["strengthen"] = cli("check", "--db", db)
    return f, results


def main(db: str, phase: str = "strengthen", out: str = ""):
    path = Path(db)
    f, results = build(path, phase)
    for name, r in results.items():
        failing = [c.get("check", "profile") for c in r["checks"] if not c["satisfied"]]
        logger.info(f"after {name}: generation {r['generation']}, eligible {r['eligible']}, unsatisfied {failing}")
    if out:
        o = Path(out)
        o.mkdir(parents=True, exist_ok=True)
        for name, r in results.items():
            (o / f"checks-after-{name}.json").write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
        (o / "filings.json").write_text(json.dumps(f.log, indent=1) + "\n")
        (o / "identities.json").write_text(json.dumps({k: str(v) for k, v in f.ids.items()}, indent=1, sort_keys=True) + "\n")
        snap = o / "snapshot.nq"
        snap.unlink(missing_ok=True)
        (o / "snapshot.json").write_text(json.dumps(cli("export", "--db", path, "--snapshot", snap), indent=1) + "\n")
        strengthen.render(path, o)


if __name__ == "__main__":
    fire.Fire(main)
