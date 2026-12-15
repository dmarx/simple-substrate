# Public API scale baseline

This experiment uses the actual merged v3 substrate API, not the direct-edge
projections used in earlier engine comparisons. No runtime changes and no
native candidate checks yet (the binding and host PRs are separately reviewed).

40,000 claim objects, 10,000 evidence objects and 50,000 independently
identified support assertions (100K logical graph elements). Optional 1M
mode. Status and scheme are application properties; there is no ontology.
Use deterministic UUIDs, public transactions in bounded batches, retained
history, and persistent disk storage. A separate material workload introduces
1,000 attributed fragments, composes 100 documents from ten fragments each,
and attaches both historical selections and full revised compositions to
graph assertions. At 1M the graph grows, while material sample size stays
fixed. These material sizes are synthetic, not a claim about real corpora.

Measure graph/object/assertion load, transaction count and latency, material
load and read/render, native full SPARQL MINUS and bounded local MINUS over
the assertion-node encoding, native affected-root lookup, small committed
status changes, history lookup before and after an edit, commit deltas,
flush and reopening, physical directory size and current/history quad counts.
Twenty graph edits at 100K; six at 1M. Reference expected finding sets are
computed from the deterministic fixture, not cached query results. Full
queries and local queries are checked after every edit; historical values
and material pins are checked independently. Query results fully consumed.
All measured writes through the public API; private storage not accessed.

Single worker, no enforcement, no matched cross-engine timing claim.
Includes actual Python staging, history serialization and native commits.
A timeout is an explicit outcome, not a successful benchmark. 1M is an
optional manual dispatch, as it may be expensive; 100K runs on PRs.
Measure first, then optimize specific bottlenecks rather than introduce a
bulk loader or general incremental system in advance.
