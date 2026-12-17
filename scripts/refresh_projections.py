# scripts/refresh_projections.py
"""Regenerate a record's derived baseline files over its unchanged native snapshot.

Use after changing publication.json or projection code, and after copying a
filed candidate into the checkout: configured document mirrors (such as the
repository README) are rewritten from the baseline. The native snapshot,
descriptor and archives are never modified; CI verifies the result as a
projection refresh against the actual target.

    python -I scripts/refresh_projections.py --record project-record
"""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_record import mirrors, projected_files, read


def refresh(record):
    baseline = record / "baseline"
    config = read(record / "publication.json")
    expected = projected_files(baseline, config, read(baseline / "index.json"))
    for name, data in sorted(expected.items()):
        path = baseline / name
        if name not in ("base.nq", "base.json") and (not path.exists() or path.read_bytes() != data):
            path.write_bytes(data)
            print("REFRESHED " + name, flush=True)
    for mirror, name in sorted(mirrors(config).items()):
        path = record.parent / mirror
        if not path.exists() or path.read_bytes() != expected[name]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected[name])
            print("MIRRORED " + name + " -> " + mirror, flush=True)
    return expected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path, required=True)
    refresh(p.parse_args().record)


if __name__ == "__main__":
    main()
