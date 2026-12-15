# Nucleation storage footprint

Question: what contributes to the 819,982,166 apparent disk bytes reported
by [migration run 49487617531](https://github.com/dmarx/simple-substrate/actions/runs/49487617531)?
93,954,778 source UTF-8 bytes, 456,469 current triples, 111 generations,
26,327 authored assertion occurrences. Ratio 8.73x raw source is not a
compression ratio or like-for-like legacy Git repository size. Includes
material, graph, native history and RocksDB internals.

## Hypotheses, not measured attribution

- Oxigraph 0.5.14 stores long string values through a hash-keyed id2str
  dictionary, so two RDF occurrences do not imply two physical text copies.
- Default triples have three index permutations; named quads have six.
  First import records all net additions in named graphs as well as the
  current graph. History can dominate index keys without duplicating
  the entire string dictionary.
- Exact full source text includes frontmatter, and migration additionally
  stores canonical raw-frontmatter JSON plus projected fields. This is
  deliberately redundant migration metadata. Some may be safely represented
  as a reconstructible view later, only after provenance/byte fidelity tests.
- Transaction-built LSM state may include WAL, old tables, compression
  differences and repeated string writes. Measure before assuming
  compaction or bulk bootstrap is sufficient.

Source: [Oxigraph 0.5.14 storage implementation](https://github.com/dmarx/oxigraph/blob/7b54ff749c51baa729f7a733a2f02917823ff4a9/lib/oxigraph/src/storage/rocksdb.rs)
and [substrate native commit implementation](../../simple_substrate/store.py).

## Controlled experiment

Run the existing pinned corpus rehearsal, close its store, and use:

    python experiments/nucleation-storage/footprint.py --replica results/replica --output results/storage.json

Report apparent and allocated file bytes by class (SST, WAL, diagnostics,
metadata, other), logical current/history quad counts, estimated index
key count and per-payload lexical bytes (occurrences and distinct).
Then compare an independently copied/optimized original against fresh
native bulk-loaded/optimized datasets: full, current-only, current-only
without redundant raw frontmatter JSON, and current-only without that
JSON or fragment text. Each control is checked for exact membership and
count against the original. All reduced datasets are diagnostic only:
they may violate substrate history/material invariants and must never
be published or restored as a record. The original is read-only. Report
separate load/optimization/verification times. Byte deltas are conditional
marginals, not additive per-component allocation; layout and compression
interact. This does not yet attribute individual SSTs to column families.

Only if the numbers warrant it, consider in order: supported offline
optimization, verified bulk bootstrap retaining history and exact state,
removal of redundant migration projections with exact reconstructibility,
and finally an explicit checkpoint/history format investigation. Don't
discard history, independent assertions or exact source material to win a
benchmark. No storage-format change in this experiment.
