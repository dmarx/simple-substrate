# Experiment 002 — observed pinned-corpus results

[CI run 49392088571](https://github.com/dmarx/simple-substrate/actions/runs/49392088571), implementation commit b94f53e28523507083a82c74f8af8a68645d4672, passed.
Source pins and projection semantics are in the experiment README. Raw results: [experiment-002.json](experiment-002.json).

| Inventory | Count |
|---|---:|
| Documents | 14096 |
| Distinct raw edge facts | 26326 |
| Semantic held relationships | 45389 |
| Document + held elements | 59485 |
| Field value facts | 252378 |
| All selected source facts | 377184 |
| Encoded RDF quads | 73581 |

Semantic degree: median 3, p95 23, maximum 268; 1474 isolated documents. This is a projected query graph, not a full inventory of history, citations, authored material or independent assertions.

All thirteen selected fixed-path patterns agreed as complete node-position tuple sets, with 541 total matched tuples and zero mismatches. Nine reported constraints were empty, so agreement is not evidence of nonempty real-corpus constraint performance.

| Pattern | Matches |
|---|---:|
| answered_but_open | 0 |
| answered_but_open_reading | 0 |
| argued_for | 358 |
| argued_for_undercut | 41 |
| argued_from | 109 |
| current_account_on_superseded_account | 0 |
| current_account_on_superseded_claim | 0 |
| inverted_ground | 0 |
| inverted_premise | 0 |
| read_but_unfetched | 0 |
| read_but_unreached | 0 |
| read_but_unreviewed | 0 |
| supersedes_claim | 33 |

Source fact extraction 9.410 s; source logic solve 3.177 s. Neo4j load 5.985 s; in-memory Oxigraph load 0.658 s. Raw individual query timings are included, but the differing startup/cache/network/representation and work prevent matched engine ranking.

Both engines consumed Luria's semantic held relation projection, not a fresh implementation of converse interpretation. The result does not establish chain closure, nested dialectic, updates, historical representation or end-to-end replacement. Follow-up nonempty mutations and recursive path comparisons are required.
