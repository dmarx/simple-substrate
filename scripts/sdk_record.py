# scripts/sdk_record.py
"""Bootstrap and independently verify the SDK journal; never modify the primary record."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent_record
from independent_record import Spec

RECORD = "urn:luria:sdk-record:v1:identity"
# These values are part of the SDK journal's replayable genesis; do not change them.
SPEC = Spec(identity_predicate=RECORD, genesis_message="Install independently scoped SDK record",
            seed_reason="Reviewed SDK journal bootstrap: ", marker="SDK_RECORD", actor="ChatGPT")


def bootstrap(record, out):
    independent_record.bootstrap(record, out, SPEC)


def verify(base, head, out, base_sha):
    independent_record.verify(base, head, out, base_sha, SPEC)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--base", type=Path, required=True)
    a.add_argument("--record", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a.add_argument("--base-sha", required=True)
    args = a.parse_args()
    verify(args.base, args.record, args.output, args.base_sha)
