# scripts/telemetry_record.py
"""Bootstrap and independently verify the telemetry record (DEC-010); never modify the primary record."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent_record
from independent_record import Spec

# These values are part of the telemetry record's replayable genesis; do not change them.
SPEC = Spec(identity_predicate="urn:luria:telemetry-record:v1:identity",
            genesis_message="Install independently scoped telemetry record",
            seed_reason="Telemetry record bootstrap: ", marker="TELEMETRY_RECORD",
            actor="Telemetry collector (manual run, DEC-010)")


def bootstrap(record, out):
    independent_record.bootstrap(record, out, SPEC)


def verify(base, head, out, base_sha):
    independent_record.verify(base, head, out, base_sha, SPEC)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--base", type=Path, required=True, help="The record directory at the target (may be absent)")
    a.add_argument("--record", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--base-sha", required=True)
    args = a.parse_args()
    verify(args.base, args.record, args.output, args.base_sha)
