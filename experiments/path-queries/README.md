# Path queries over relations: experiment design (WS-022)

Status: **all six measures run (2026-12-18).** Run 1 covers measures 1–3 and
run 2 covers measures 4–6; both are at the end. The decision rule still
cannot be applied, because the envelope it cites has no number (run 2,
"Against the decision rule").

## Question

Relations here are Assertion entities with identity, so they can:
- carry properties;
- exist in parallel;
- be retired without erasure;
- be the subject of other assertions.

For the same reason SPARQL property paths cannot follow them, and every
transitive feature of nucleation's record needs one (OBS-039). Which
representation and query engine expresses those features while keeping all
four properties? And what does it cost in checked transactions, snapshots,
digests (DEC-013, CON-004) and query time at nucleation's scale?

The original engine selection (ADR-001) compared Neo4j and Oxigraph on a
localized-validation workload (experiment-001 on `experiment/graph-validation`).
It never measured recursion over reified relations. This experiment
rebaselines on that workload only; it is not a general database ranking.

## Workload

Taken from the converted nucleation record: the `in-force-conversion` converter
over nucleation at `85ec15fd`, 14,380 entries. These are the path features
listed in OBS-039:

| ID | Feature | Shape |
| --- | --- | --- |
| F1 | Supersession closure (`superseded_by`) | transitive, one relation |
| F2 | Reliance closure and luria's `load-bearing` dependents count (`rests_on`, `grounds`, `uses`, `presupposes`) | transitive alternation over four relations, either direction, `COUNT(DISTINCT)` |
| F3 | Lines: `lineage` (with a `sibling` step), `theory` (`extends`, `corrects`), `term-revisions` (`supersedes`) | transitive walks rendered in order |
| F4 | `argument`: `rests_on` plus `argued_from`, where `argued_from` is CLAIM ←concludes– ARG –rests_on→ CLAIM and the ARG is not Rejected | transitive walk through a composed relation with a test on the intermediate node |
| F5 | Live-only semantics | each of F1–F4 must ignore retired assertions, and keep an edge while any parallel live assertion holds it |

Known facts F1 must reproduce: 148 successions; 27 point at a retired
successor, affecting 22 entries; the longest chain is 11 (CLAIM-055 to
CLAIM-220); 5 chains end only in retired entries; there are no cycles.
(Run 1 found the chain is 11 successions through 12 claims; OBS-039 said
"11 claims".)

## Arms

| Arm | Representation | Query form |
| --- | --- | --- |
| A0 baseline | Today's Assertion entities (`ss:source`, `ss:predicate`, `ss:target`) | bounded unions of hops, or Python |
| A1 derived triples | A0, plus one direct triple per edge while any live assertion holds it, in a separate derived graph that `connect` and `retire` maintain and restore rebuilds | SPARQL property paths over the derived graph |
| A2 RDF 1.2 reifiers | The asserted triple `s p o`, plus the assertion's existing URN as a reifier: `<urn:…/entity/uuid> rdf:reifies <<( s p o )>>`, with properties on the reifier. Retirement keeps the reifier and removes the asserted triple only when no live reifier remains. | SPARQL property paths over asserted triples, and reifier patterns for properties |
| A3 recursion-native | The A0 assertion table exported to an embedded engine with recursion. The candidate is DuckDB recursive CTEs, chosen because they install with pip and embed in Python. A Datalog engine (Soufflé, Cozo) is the alternative if CTEs cannot express F4 cleanly. | recursive queries with a filter at each step |

F4 needs a test on an intermediate node. No property path can express that in
A1 or A2, so those arms either materialize `argued_from` as a derived relation
(OBS-039's remedy 3) or list F4 as out of scope, which the WS-022 exit allows
if the reason is given. A3 should express F4 directly.

## Already established (probe, 2026-12-18)

`test_rdf12_probe.py` passes on pyoxigraph 0.5.14, both the patched build and
the stock PyPI wheel (the stock wheel skips the `checked_update` test, which
only the patched build can run):

- Turtle 1.2 reifier syntax (`s p o ~ :r {| … |}`) loads as the asserted triple plus `:r rdf:reifies <<( s p o )>>`.
- `p+` follows asserted triples. Parallel reifiers of one triple stay distinct. Reifier properties can be reached along a path. Reifiers can be the subjects of other assertions.
- Removing the asserted triple while keeping the reifier gives retirement without erasure, and the path stops following it. The "keep while any live reifier remains" rule must be maintained by us, as in A1.
- N-Quads serializes triple terms (`<<( … )>>`).
- `checked_update` (patched build) accepts triple-term updates and correctly rejects a candidate that a property-path check (a supersession cycle) refuses.
- **Gap in our code:** `luria_sdk.transport.snapshot` rejects any term other than IRIs and literals, so A2 needs a defined canonical form for triple terms in snapshots and digests.

Not yet known: Oxigraph's property-path cost at this scale (OBS-037 shows how
sensitive the engine is to query shape), and how triple-term indexing behaves
under load.

## Measures

For each arm and feature:

1. **Expressibility.** One query, yes or no, with the query text recorded. If no, record why, and the workaround (materialization, or code).
2. **Correctness.** Exact set equality against an independent oracle: a Python breadth-first search over the A0 assertion table, honouring F5. For F2, the dependents count equals luria's `load-bearing` count for every document. That is WS-022's exit criterion. Include planted cases: a retired edge with a live parallel, a retired last edge, and a cycle candidate (rejected by a check).
3. **Query cost.** Median and p95 latency over at least 20 runs. Measure at nucleation's scale, and on a synthetic graph at 10× and 100× with the same degree distribution, so the growth rate is visible.
4. **Write-path cost.** Time per `connect` and `retire`, including derived or asserted-triple maintenance. Also check whether it runs inside one `checked_update` (A1, A2), or needs a separate synchronisation step (A3: the engine is a second store, so how it stays consistent with the authoritative one is itself a finding).
5. **Snapshot, replay and digest impact.** What enters the canonical form:
   - A1's derived graph is excluded and rebuilt, or included.
   - A2's triple terms need a canonical serialization.
   - Record the interaction with DEC-013's chain digest.
6. **Migration cost.** What changes for existing records and archives. For A2, the assertion representation changes, which means a new record format and a replay path for format-1 archives.

## Decision rule

The decision rule is stated before running, so the result decides rather than
the preference:
- Prefer an arm that keeps the single authoritative Oxigraph store, which is A1 or A2, if it expresses F1–F3 and F5 with exact oracle agreement, and its query and write costs at 100× stay within the WS-006 envelope.
- Between A1 and A2, prefer A2 if its migration cost is acceptable. It puts the edge in the primary data with standard semantics instead of a derived copy, and removes the derived-graph exception from snapshot and digest rules.
- Choose A3, either beside Oxigraph or replacing it, only if neither A1 nor A2 qualifies, or if F4 must be supported and materialization is judged worse than a second engine. Replacing ADR-001's engine would then be a decision of its own.

## Deliverables

- `experiments/path-queries/`:
  - a harness that loads the converted record into each arm;
  - the oracle, the feature queries per arm, and `results/*.json`;
  - unittests for the planted cases.
- An observation with the measured results, and a decision recording the chosen representation, which WS-022's exit requires.

Out of scope: queries across records (WS-012), converting nucleation's own
relations (WS-007), and a general query language.

## Run 1 (2026-12-18): measures 1–3

How to run:
- `extract.py` reads the corpus from a nucleation checkout with luria.
- `bench.py` runs every arm against the oracle.
- `test_path_queries.py` covers a hand-built fixture whose answers were worked out by hand.
- CI (`.github/workflows/path-queries.yml`) repeats all three at 1× and 10×.

Results:
- `results/path-queries.json`: the full sweep.
- `results/path-queries-A3.json`: A3 re-run after its loader moved from row-by-row inserts to `COPY`. Only build time changed: 552 s became 2.4 s at 100×. Query times stayed within noise.

All runs: pyoxigraph 0.5.14 (stock wheel), DuckDB 2.0.1, 4 cores, 20 timed runs per query after one warm-up.

### Deviations from the design

- **Corpus source.** The corpus is luria's own `held/4` reading of nucleation at 85ec15fd, not the in-force converter's output, because the converter carries only `superseded-by` and `cites`. It has 14,380 entries and 6,444 forward relations in the eight fields F1–F4 use. A relation stated only on its converse side counts once.
- **F3 scope.** F3 is the `extends | corrects` closure, which covers `lineage` and `theory`. It omits `lineage`'s `sibling` step (`compared_against`), and `term-revisions`, which is F1 restricted to TERM.
- **F2 output.** F2 is the dependents count per premise. luria's `load-bearing` is that count compared with a threshold.
- **Scaling.** 10× and 100× are disjoint copies, so size grows but chain depth does not.
- **F5 plant.** Every 25th assertion is retired, and every other retired one has a parallel live assertion. That is 258 retired at 1×. A cycle is planted only in the fixture, since nucleation has none.
- **Stores.** The A0–A2 stores are plain pyoxigraph stores in the SDK's vocabulary, with no history graphs. Absolute times therefore exclude the history quads a native record carries.

### Correctness

- Every arm equals the oracle exactly, on every feature, at every scale, on the planted corpus.
- The oracle reproduces OBS-039's supersession figures (148; 27 pairs and 22 entries; 5; no cycles). The exception is the longest chain: it is 11 successions through **12** claims, where OBS-039 says 11 claims.
- The oracle's F2 equals luria's clingo `dependents` for all 2,303 premises. That is WS-022's exit criterion, met by an oracle that shares no code with luria.

### Expressibility

| Arm | F1–F3 | F4 (`argued_from` tests the ARG between steps) |
| --- | --- | --- |
| A0 | no single query: one SPARQL edge fetch plus a closure in Python | same, with the composed join in SPARQL |
| A1, A2 | one property path | only after materialising `argued_from` with an in-store rule (`INSERT … WHERE`), which must be re-run when an ARG's status or edges change |
| A3 | one recursive CTE | one recursive CTE, with the composed join in its base case |

### Latency at 100× (1.44 M entries, 657 k assertions; median ms)

| Arm | build s | F1 | F2 | F3 | F4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 assertion entities + Python | 40.4 | 115 | 6,966 | 423 | 2,405 |
| A1 derived graph, anchored | 46.0 | 114 | 11,710 | 2,143 | 4,122 |
| A1 derived graph, unanchored | 48.3 | 1,631 | 10,553 | 2,518 | 3,043 |
| A2 RDF 1.2, anchored | 45.0 | 132 | 10,811 | 2,156 | 3,813 |
| A2 RDF 1.2, unanchored | 43.5 | 1,583 | 6,601 | 2,176 | 2,769 |
| A3 DuckDB recursive CTE | 2.4 | 21 | 736 | 71 | 580 |

- Growth is roughly linear in the number of copies for every arm. At 1× every arm answers every feature in a median under 80 ms.
- **A3 is fastest on every feature at every scale.** At 100× it is 5–30× faster than the best Oxigraph property-path shape, and 4–10× faster than A0.
- **Property paths do not beat A0's fetch-and-close in Python.** At best they roughly tie on F1 and F2 (A2 unanchored: 6.6 s against 7.0 s), and they are 5× slower on F3 and 1.2× slower on F4.
- **Oxigraph is sensitive to query shape, and no single shape wins** (OBS-037 again):
  - An unbound `?x p+ ?y` over a sparse relation is about 14× slower than starting from the distinct nodes that have an edge (`{ SELECT DISTINCT ?x { ?x p ?a } } ?x p+ ?y`).
  - That anchor is slower for the dense reliance walk: 10.8 s against 6.6 s on A2.
  - A plain one-hop anchor (`?x p ?a . ?x p+ ?y`) was about 3× slower than either for reliance at 10×. It was measured in a side test only, not in the sweep.

### Against the decision rule

- A1 and A2 express F1–F3 and F5 with exact agreement, which meets the first condition.
- The second condition, cost "within the WS-006 envelope", **cannot be applied as written**: WS-006 (REQ S2) states no numeric envelope.
- Measures 4–6 (write path, snapshot and digest, migration) have not run.
- So run 1 decides nothing. It does change the question:
  - On this workload, the representations that keep one Oxigraph store answer slower than both today's code and the recursion-native engine.
  - Checked transactions are native in A3 (`BEGIN`, write, check queries, `COMMIT` or `ROLLBACK`). On Oxigraph they need the forked binding's `checked_update` (dmarx/simple-substrate#82).
- Measure 4 should compare exactly that.

## Run 2 (2026-12-18): measures 4–6

How to run:
- `test_writes.py`: checked writes on the fixture; the A1 and A2 cases need the forked binding.
- `write_bench.py`: five write workloads per arm, plus the canonical form, against the oracle.
- `migration.py`: inventory of this repository's record.
- CI's `writes` job runs all three with the verified patched wheel, at 1× and 10×.

Results:
- `results/write-path.json`
- `results/migration.json`
- `results/path-queries-A3-sqlite-recursive-cte.json`: the read features on SQLite.

### New arm: SQLite

A3 now has two engines running the same SQL. DuckDB is columnar, with a single writer. SQLite, from Python's standard library, is a row store with indexes on `(f, s)` and `s`.

SQLite reads at 100× (median ms):

| F1 | F2 | F3 | F4 |
| ---: | ---: | ---: | ---: |
| 37 | 3,614 | 179 | 1,666 |

That is 2–5× slower than DuckDB, and still faster than the best Oxigraph arm on every feature (best Oxigraph F1: 114 ms on A1).

### Measure 4: checked writes

Each write is its own transaction, and the transaction carries one blocking check: no supersession cycle.
- On Oxigraph, the write is one SPARQL update through the forked `checked_update`. In A1 and A2 that update also maintains the derived or asserted triples and the `argued_from` rule.
- In SQL, the write is `BEGIN`, the write, a recursive-CTE cycle query, then `COMMIT` or `ROLLBACK`.

Every write's acceptance matched the oracle at every scale, including all 20 cycle-closing writes refused per arm. Every feature matched the oracle afterwards.

Median ms per write at 100× (20 writes per workload):

| Arm | W1 connect | W2 retire | W3 ARG premise | W4 reject ARG | W5 refused cycle |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 (unchecked) | 0.8 | 1.0 | 0.8 | 1.1 | not run |
| A1 | 172 | 173 | 175 | 173 | 1.4 |
| A2 | 172 | 173 | 179 | 176 | 1.3 |
| A3 DuckDB | 16 | 18 | 16 | 16 | 14 |
| A3 SQLite | 31 | 30 | 30 | 32 | 32 |

- **A0 cannot carry the check.** No SPARQL query over assertion entities finds a cycle of unbounded length, so today's representation can't express this native check at all.
- **On Oxigraph, the check is the cost.**
  - A native check is a fixed query over the final state, not scoped to what the write changed. So every accepted write walks all supersession edges: about 170 ms at 100×, 11 ms at 10×.
  - A refused write is cheap, because the `ASK` stops at the first cycle it finds.
  - The SQL arms run the same global check in 15–32 ms.
- **Maintaining derived triples is correct but full of shape traps.** Each of these was found, then fixed, during this run; each would have been a silent slowdown:
  - A conditional delete written with `FILTER NOT EXISTS` took about 57 ms per retire at 10× even with every term constant. `OPTIONAL` plus `!BOUND` takes under 1 ms. `MINUS` is as fast but wrong here, because with no shared variable it removes nothing.
  - A delete whose `VALUES` binding follows the graph pattern scanned every derived triple: 70 ms against under 1 ms.
  - A2: a variable inside a triple term (`?k rdf:reifies <<( g p ?c )>>`) is unindexed, 191 ms against 0.26 ms for the asserted triple. Before the fix, A2's `argued_from` maintenance took 2.6 s per write at 100×.
- **The SQL arms maintain nothing.** A retire is `UPDATE … SET live = false`, and `argued_from` is a join at query time. The checked transaction is the engine's own; no fork is needed.

### Measure 5: canonical form and digests

Time to produce the sorted canonical text and hash it, at 100×:

| Arm | seconds | bytes |
| --- | ---: | ---: |
| A0 | 21.9 | 929 M |
| A1 (all) | 24.2 | 1,070 M |
| A1 (without the derived graph) | 26.9 | 929 M |
| A2 | 21.4 | 927 M |
| A3 DuckDB | 2.4 | 66 M |
| A3 SQLite | 3.5 | 66 M |

The SQL arms identify entries by code and the RDF arms by 70-character UUID IRIs, so the byte counts are not like for like. The times show what a whole-dataset digest costs at this size, which is the cost DEC-013 removes.

- **A1:** the derived graph is rebuildable, so it can be left out of the digest, which then equals A0's. It must also stay out of history, or a commit-chain digest (DEC-013) covers derived triples.
- **A2:** the digest input changes, since triple terms replace three triples per assertion. `luria_sdk.transport.snapshot` rejects triple terms today, so A2 needs a defined canonical serialization first.
- **A3:** history and the digest would be designed afresh for tables. A commit-chain digest fits well: a per-commit list of row changes is a natural delta.

### Measure 6: migration (this repository's record, G460)

| Item | Count |
| --- | ---: |
| quads (current / history) | 5,763 / 9,242 |
| assertions (live / retired) | 383 / 0 |
| A1: derived triples to add | 383 |
| A2: current-state quads removed / added | 1,149 / 766 |
| A2: history quads in the assertion shape, to rewrite or convert on replay | 1,149 |
| checks: profile / native CHECK entries (Active) | 9 / 11 (10) |
| checks using property paths | 0 |
| profile checks naming the assertion shape | 2 |
| checks to rewrite for an SQL engine | 20 |
| published contributions any format change must keep replaying | 446 |

- **A1** is additive: existing archives replay unchanged, and the derived graph is rebuilt.
- **A2** changes the data format: a format-2 record, and a converter on the replay path for format-1 archives.
- **A3** changes the engine (ADR-001):
  - checks go from SPARQL to SQL (20 queries, none path-shaped today);
  - the material store, history and canonical form are redesigned;
  - the published N-Quads archives replay through a converter.

### Against the decision rule

- **First condition:** A1 and A2 express F1–F3 and F5 with exact agreement, for reads and checked writes.
- **Second condition:** it still cannot be applied. WS-006 states no numeric envelope, and the same numbers read differently under different envelopes:
  - At 10×, about ten times nucleation today, every Oxigraph arm answers F1, F3 and F4 in under 0.5 s and F2 in 0.5–1.0 s, and checks a write in about 11 ms. DuckDB takes about 5 ms per checked write and SQLite 2.5 ms.
  - At 100×, F2 takes 6.6–11 s, and every checked write about 170 ms.
  - DuckDB is 5–30× faster on reads and 10× faster on checked writes, and needs neither a fork nor derived data. Choosing it is ADR-001's decision, not this rule's.
- **What run 2 needs from the owner:** a numeric envelope, or a restated rule. The SQL candidates now include SQLite, which is slower than DuckDB but supports concurrent readers and is a row store.

## Run 3 (2026-12-18): rollback, and checks scoped to the write

Prompted by the owner after run 2: is rollback costly, and can a check look only at what the transaction changed?

How to run:
- `rollback.py` → `results/rollback.json`.
- `write_bench.py --arms <scoped arms> --label scoped` → `results/write-path-scoped.json`.
- `test_writes.py` covers the scoped variants; a scoped check that never fires fails 44 subtests.
- CI's `writes` job runs `rollback.py` at 1×.

### W6: rollback against commit

The same transaction of N new `uses` assertions runs twice, ending once in commit and once in rollback, with identical check work on both paths:
- `trivial` mode checks `ASK {}` (`SELECT 1`), so only the apply-then-publish-or-discard cost remains.
- `global` mode runs the full supersession-cycle check.

Every run checks that a commit added exactly N live assertions and a rollback none. The SQL inserts use multi-row `VALUES` in chunks of 1,000: DuckDB's `executemany` inserts row by row and took 1.75 s for 10,000 rows at 1×.

Median ms at 100× (commit / rollback):

| Arm | trivial, 1 | trivial, 10,000 | global, 1 | global, 100 | global, 10,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 0.7 / 0.7 | 673 / 666 | not expressible | | |
| A1 | 0.7 / 0.8 | 993 / 941 | 176 / 179 | 188 / 203 | 1,174 / 1,214 |
| A2 | 0.7 / 0.7 | 755 / 713 | 177 / 184 | 197 / 211 | 891 / 970 |
| A3 DuckDB | 1.8 / 1.7 | 462 / 400 | 17 / 16 | 20 / 21 | 429 / 372 |
| A3 SQLite | 0.06 / 0.09 | 48 / 56 | 34 / 36 | 39 / 41 | 106 / 114 |

- **Rollback costs about what commit costs,** within about ±10% on every engine at every size. Neither path is a hidden cost, and Oxigraph's discard on a failed expectation is no dearer than its publish.
- **The check runs once per transaction,** so batching spreads it out: on Oxigraph, 100 writes plus the check cost about 190–200 ms against 176 ms for one.
- **Per write inside a large transaction:** Oxigraph about 70–100 µs, DuckDB about 40 µs, SQLite about 5 µs. On Oxigraph that includes parsing the update text.

### Checks scoped to the write

The check text stays fixed, as native CHECK entries require (DEC-003). Each transaction records the supersession edges it adds in a `pending` set (a named graph on Oxigraph, a table in SQL), and the check walks only from those edges: can the new edge's target reach its source? A native record has the same information in the provisional delta graphs that checks already see. Retires and status changes add no supersession edge, so their scoped check is empty.

Median ms per checked write at 100×, global check against scoped check:

| Arm | global (run 2) | scoped |
| --- | ---: | ---: |
| A1 | 172–175 | 1.7–2.9 |
| A2 | 172–179 | 1.3–2.3 |
| A3 DuckDB | 14–18 | 11–13 |
| A3 SQLite | 30–32 | 0.1 (no new supersession) to 7.6–15 (walking one) |

- Every scoped write's acceptance matched the oracle at every scale, all cycles were refused, and every feature matched afterwards.
- **On Oxigraph, scoping removes about 99% of the checked-write cost:** 172 ms becomes 1.3–2.9 ms at 100× (0.6–1.8 ms at 1×). For writes that add a supersession, A1 and A2 are now faster than both SQL engines; for writes that add none, SQLite's empty scoped check (0.1 ms) is faster still.
- **DuckDB barely improves.** The likely reason is that it has no index for the recursive join and scans the assertion table at each step. That is an inference, not measured.
- **The finding is about check design, not engine:** a check written against the whole final state costs what the whole graph costs. The pending-set form needs:
  - the transaction's changes to be queryable, which the SDK's delta graphs already are;
  - checks written against them.

  A check that must hold globally, but can only be broken by what a write adds, can be written this way. Not every check has that property.

## Follow-up (2026-12-18): FILTER NOT EXISTS in the record's checks

`not_exists.py` times every check this record runs whose query uses `FILTER NOT EXISTS`, both as written and rewritten to `OPTIONAL { … } FILTER(!BOUND(?v))`. "Checks this record runs" means the installed profile's checks plus every CHECK entry. It then plants violations and fails if the two forms ever return different rows. Results are in `results/not-exists.json`. Filed as OBS-056; the owner adopted GL-019 on that basis.

- The slowest checks were CHK-003 (missing body) and CHK-008 (Active decisions cite an observation). With the patched binding they took about 94–98 ms and about 16 ms, out of roughly 125 ms for all 10 Active checks. Rewritten, they take about 4 ms each.
- CHK-012 and CHK-013 replace them in the rewritten form (G471–G477, #202). All Active checks together now take about 21 ms per transaction.
- Every other check took 0.5–1.5 ms either way.
- Reordering the inner pattern did not help, so the cost is in `NOT EXISTS` itself. It appears to grow with the rows that reach it.
- Both forms returned the same rows on every planted violation. Most checks had no planted violations, though, so for them this only shows agreement on an empty result.
- One query, CHK-009, nests a `FILTER` inside the `NOT EXISTS` and is not rewritten by the script.
- `project-record/profile.json` is a genesis file. It still lists the nine profile checks that the nativize-checks migration moved to CHK-001 to CHK-009, and the installed profile holds none. The first version of this probe read that file and double-counted them; OBS-056 was corrected at G471.
- The stock 0.5.14 wheel runs these queries 4–7× faster than the patched one in both forms (#203).
