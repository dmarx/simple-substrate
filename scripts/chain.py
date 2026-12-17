# scripts/chain.py
"""Generate an ordered chain of contributions in one native replica.

Equivalent, byte for byte, to calling publish_record.generate() once per
step on the previous step's written baseline (scripts/test_direct_publication.py
checks this), without the per-step work that adds no witness:

- The trusted base is restored, roundtrip-checked and its projections
  compared with its index once, not once per step. Each later step would
  restore bytes this replica itself just serialized.
- Projections are rendered once, for the final state. They depend only on
  the native state and the base index's captures, which every step carries
  forward unchanged; intermediate documents were never kept.
- The written final baseline is still restored into a separate replica and
  its projections re-verified (verify_baseline), as generate() does for each
  step; intermediate snapshots are never published, only their digests.

Every step is still reviewed natively, re-evaluated by apply() against its
exact base, checked against the committed checks, and serialized so its
receipt records the exact successor descriptor and digest. A review that
committed anything would advance the generation and fail the successor check.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from simple_substrate import Store
from luria_sdk import snapshot, restore, review, apply

from publish_record import CandidateChecksFailed, committed_checks, projections, read, require, verify_baseline, write


class Chain:
    """with Chain(baseline, config) as chain: chain.step(...); chain.write_baseline(dest)"""

    def __init__(self, base, config):
        self.base, self.config = Path(base), config

    def __enter__(self):
        self._tmp = TemporaryDirectory()
        db = Path(self._tmp.name) / "db"
        self.desc = read(self.base / "base.json")
        self.index = read(self.base / "index.json")
        require(self.index["base"] == self.desc, "base index descriptor differs")
        self.data = (self.base / "base.nq").read_bytes()
        restore(db, self.desc, self.data, trusted_sha256=self.desc["sha256"])
        self.store = Store(db).__enter__()
        with self.store.read() as r:
            committed_checks(r)
            original, _, _ = projections(r, self.desc, self.config, self.index)
            require(original["identities"] == self.index["identities"], "base identities differ")
        return self

    def __exit__(self, *exc):
        try:
            self.store.__exit__(*exc)
        finally:
            self._tmp.cleanup()

    def step(self, contribution, archive_root, review_file=None):
        """Review and apply one contribution; archive its three artifacts; return the successor descriptor."""
        c = read(contribution)
        id = str(UUID(c["id"]))
        require(id == c["id"], "noncanonical contribution id")
        # Historically anchored additive v1 amendments have a bounded reconciliation
        # path in native review; ordinary v1 actions and migrations stay exact-base.
        if c.get("format") != 3 and not (c.get("format") == 1 and c.get("profile") is not None):
            require(c["base"] == self.desc, "contribution is not based on the current baseline")
        archive = Path(archive_root) / id
        archive.mkdir(parents=True)
        reviewed = review(self.store, c)
        if review_file is not None and Path(review_file).exists():
            require(read(review_file) == reviewed, "supplied review differs")
        if not reviewed["eligible"]:
            raise CandidateChecksFailed(reviewed)
        receipt = apply(self.store, c, reviewed)
        with self.store.read() as r:
            committed_checks(r)
            new, data = snapshot(r)
        require(new["generation"] == self.desc["generation"] + 1 and new["head"] == id, "wrong successor")
        # Preserve the exact submitted draft. Review and receipt use our
        # stable JSON serialization; review equality is semantic.
        (archive / "contribution.json").write_bytes(Path(contribution).read_bytes())
        write(archive / "review.json", reviewed)
        write(archive / "receipt.json", {"base": self.desc, "result": new, "native_receipt": receipt})
        self.desc, self.data = new, data
        return new

    def write_baseline(self, dest):
        """Write the current state's snapshot and its projections."""
        dest = Path(dest)
        dest.mkdir(parents=True)
        with self.store.read() as r:
            index, context, docs = projections(r, self.desc, self.config, self.index)
        (dest / "base.nq").write_bytes(self.data)
        write(dest / "base.json", self.desc)
        write(dest / "index.json", index)
        (dest / "CONTEXT.md").write_text(context, encoding="utf-8")
        for name, text in docs.items():
            (dest / name).write_text(text, encoding="utf-8")
        require(verify_baseline(dest, self.config) == self.desc, "successor descriptor differs")
