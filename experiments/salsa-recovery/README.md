# Recover the earlier Salsa experiments (003–005)

Addresses #73 and #87; not a production dependency or backend decision.
Original PR #3 was closed unmerged. Source commit
`1ca7c1e2df7b772828ab3ff5e994c8e5918bc361` (experiments/tracked-query.md,
experiments/reverse-index.md and rust/quad-tracking). The Cargo manifest and
reverse.rs are recovered verbatim, lib.rs adds only the inbox module.
Original five semantic tests and later reverse-index tests passed in runs
49391443965 and 49394393387; scale steps were cancelled. The new workflow
runs the original tests and both 100K scale arms independently, with 900 s
per-arm execution budgets after build and always-uploaded logs/status.
Generated lockfiles and toolchain versions are retained; transitive
dependencies may differ from the historical build.

## Real inbox workload, bounded first slice

Pin main b333d44c2be6e63884d3432c3d4ff61d42446e84, G68, snapshot SHA-256
a118df456495d7fa52da9193dac794225665e9f2bd7f5115ed9a6103ece53560,
54 submitted envelopes. The exporter checks the exact clean Git checkout,
snapshot restoration and descriptor, original submission hashes and actual
committed dependency membership using the SDK. It projects only explicit
depends_on and pending/committed membership into a disposable RDF graph.
No modification to the native snapshot or production publication path.

Compare three ways to compute the set with all explicit dependencies met:
fresh graph scan, direct dependency reverse index, and Salsa-tracked
SPARQL ASK per pending intent using recovered TrackedDataset. Compare each
state with independent fresh native SPARQL SELECT as well. Test withdrawal,
re-entry, a counterfactual prerequisite change, and hypothetical ordered
commits; retain root visits, actual query executions and diagnostic timings.
The hypothetical commits are NOT accepted candidate transitions. No label
allocation, schema compatibility, authored-base checks, failed constraints,
review or authorization are performed here. In particular, the known
OBS-013 collision is outside this projection and must not be declared
resolved. A faster readiness predicate is not an end-to-end review speedup.

Reproduction (after installing the pinned source SDK):
    python -I experiments/salsa-recovery/export_inbox.py /path/to/pinned/checkout results/inbox.tsv
    SALSA_INBOX_TSV="$PWD/results/inbox.tsv" cargo test --release --manifest-path rust/quad-tracking/Cargo.toml inbox_actual -- --ignored --nocapture

## Next gates

- Reconcile assertion/history reads and exact native commit deltas with
  tracked pattern invalidation, including empty results and catalog changes.
- Compare native constraint findings against fresh candidate evaluation,
  including label collisions, competing branches, grammar changes and
  recovery. Preserve checked-update as the final veto; isolate snapshots.
- Measure memory and update overhead and compare the simpler direct
  scheduler. A negative result or timeout is evidence, not a passing scale
  claim. No cached authorization, persistence or concurrency claim.
