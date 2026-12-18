# Path queries over relations: experiment design (WS-022)

Status: **design, not yet run.** Only the RDF 1.2 feasibility probe below has
been executed.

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
