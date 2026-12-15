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

## Measured results

[Full corpus CI 49496897916](https://github.com/dmarx/simple-substrate/actions/runs/49496897916)
passed the fixture and all exact-membership rebuild checks. The
[report artifact](https://github.com/dmarx/simple-substrate/actions/runs/49496897916/artifacts/16858537495)
contains storage.json and the reproduction report. All quantities below
are decimal MB (1 MB = 1,000,000 bytes).

| Arm | Quads | Apparent bytes | Allocated bytes |
| --- | ---: | ---: | ---: |
| Original transaction-built | 913,602 | 819,982,175 | 820,015,104 |
| Copied original, optimized | 913,602 | 343,672,831 | 343,732,224 |
| Fresh full bulk load, optimized | 913,602 | 207,159,240 | 207,200,256 |
| Current only | 456,469 | 124,251,250 | 124,276,736 |
| Current without raw-frontmatter JSON | 442,373 | 102,742,362 | 102,772,736 |
| Current without raw-frontmatter JSON or text | 428,277 | 42,051,854 | 42,082,304 |

Original files: 734,764,184 WAL bytes (89.6%), 85,012,724 SST bytes,
205,267 other bytes. WAL is required recovery data until safely flushed;
never remove it manually. Optimization eliminated WAL on the copied
replica. The full rebuild reduced apparent size by 74.7% relative to the
original, without removing a single quad. The extra difference between
optimized copy and full rebuild is layout-dependent; individual column
families and compression were not isolated.

The full bulk load took 9.42s, optimization 0.018s and membership check
4.82s, excluding original extraction/import, source verification, disk
copy and other experiment work. These are not end-to-end bootstrap times.
Optimizing the copied original took 10.57s. Do not run maintenance on
an active native handle or substitute this experiment for a crash-safe
restore procedure.

Logical accounting: 456,469 current triples, 456,466 addition quads,
667 commit metadata quads, no removal graphs, 4,112,205 estimated index
keys (not measured physical key count). Material text is 93,954,778
unique lexical bytes; raw-frontmatter JSON is 27,760,747 unique lexical
bytes; other literals 6,273,953 unique lexical bytes (distinct within
each group, not dictionary-wide allocation). Each material and JSON
value occurs in both current and history, but physical storage must not
be estimated by simply doubling its lexical size.

Conditional marginals in the fresh bulk rebuild controls:
- Full minus current-only: 82,907,990 bytes (history and associated
  layout overhead, not an argument to drop history).
- Current-only minus current without raw JSON: 21,508,888 bytes.
- Current without raw JSON minus current without raw JSON or text:
  60,690,508 bytes.

The reduced arms are deliberately invalid as native records. The raw
JSON may eventually be replaced by a verified reconstructible projection,
but it is not the dominant cost of the original footprint. Preserve exact
material and historical semantics; no external material store or history
format redesign is justified by this result alone.

## Recommended follow-up

1. Measure flush alone and controlled periodic flush versus optimize,
   recording peak/on-disk bytes, write throughput and query latency;
   validate durability/reopen recovery. Do not flush every transaction
   without measuring the cost.
2. Investigate a supported verified bulk-bootstrap or offline rebuild of
   the full native dataset, with a new output path, exact descriptors,
   historical readback, independent restore and explicit authority guard.
   Retain all native history and immutable identities. No automatic
   replacement of authoritative data by a diagnostic tool.
3. Benchmark steady-state revisions and history depth; the initial import
   is append-only and is not a long-running workload. Measure physical
   storage separately from portable snapshot/export/artifact size.
4. Independently investigate the reported 1,149.55s held-relation query in
   #36 (exact 45,389 held relationships and all 13 patterns matched). The
   slow query is not established to be caused by WAL or disk footprint.
   Test a bounded typed-join plan or edge-first query with exact support
   and pattern witness equality, including candidate state and removals.

## Follow-up: flush cadence and verified offline rebuild

The follow-up separates flush-only from optimize on copies of the original.
`maintenance.py` also rebuilds the entire trusted closed native dataset to
a new path, requiring its expected native generation/commit UUID. It
verifies exact quad membership, opens the rebuilt native store and reads
all commit descriptors/deltas, resolves sampled material and rechecks raw
membership. This is a trusted local recovery/inspection utility, not a
validator of arbitrary RDF, automatic authority transfer, or crash-atomic
publication. Never run against an active source or substitute its output
for an authoritative record without independent verification.

    python experiments/nucleation-storage/maintenance.py --replica results/replica experiment --output results/maintenance.json
    python experiments/nucleation-storage/maintenance.py --replica results/replica rebuild --output new-replica --expected-generation N --expected-head UUID

On identical full rebuilt copies, perform 200 deterministic material
revisions through the public native API, with no explicit flush, flush
per 10 revisions or per 50. Compare all resulting quads, preserve old
material and verify history after reopen. Measure sampled disk peak,
close footprint, write/flush/reopen timings. This is a controlled
revision workload, not peak memory, initial-import cadence or crash
recovery testing. No automatic flush policy is adopted before evidence.

### Initial-import flush cadence

Keep all 111 original atomic commit boundaries (including profile
installation), exact commit UUIDs and native deltas. Reconstruct the
same SPARQL updates from the trusted closed source, and replay them
against fresh independent stores with no periodic flush, or an explicit
flush every 1, 5 or 10 commits. All arms then perform a final flush and
reopen, comparing exact quad membership with the source. Record sampled
peak disk/WAL, pre-final and post-final footprint, native update and
periodic/final flush time separately. Update reconstruction and file
reads are timed separately; the experiment isolates native storage and
does not claim end-to-end importer timings. It does not change logical
transaction batch sizes or history. A crash/recovery workload and
adaptive WAL-budget policy remain separate future tests.
