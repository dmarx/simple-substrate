# docs/storage-requirements.md

# Storage requirements and migration exit criteria

Status: draft for owner review (2026-12-18). Nothing here is adopted. Once agreed, the requirements would be filed as REQUIREMENT entries (revising existing ones where noted), the exit criteria as a WORKSTREAM, and the engine choice as a DECISION that supersedes ADR-001.

## Why revisit now

- **Path queries are the motivating need.** Assertions are stored as entities (`?a ss:source ?s ; ss:predicate ?p ; ss:target ?t`), so they can carry identity, standing and relations about themselves (G1). Every hop of a traversal therefore goes through an assertion node. No engine's recursive operator can follow that directly. In WS-022 the stored form (arm A0) could not express a cycle check at all; recursion needed either a derived edge graph (A1) or reifiers (A2).
- **The current engine needs a forked binding** to get checked transactions (P1, #203). That is an ordinary transaction in any DBMS.
- **Byte compatibility is not a constraint (owner, 2026-12-18).** The store can be published to markdown and reingested, so the migration need not preserve canonical N-Quads or replay old digests in the new engine.

## Requirements

Each one is numbered SR-n, linked to the existing requirement it restates or revises, and given a test that decides it. *Proposed* marks values the owner has not set.

### Data model

**SR-1 — Relations are first-class and traversable.** An assertion keeps its own identity, standing (live or retired) and the ability to be the subject of other assertions (G1, unchanged). It must also be directly traversable as an edge from source to target, so that a variable-length path query is a single recursive query over relations, with no per-hop join through an assertion entity and no separately maintained derived graph.
*Test:* WS-022 features F1–F4 (supersession closure, reliance dependents, extends/corrects closure, argued-from) are each written as one recursive query. Each matches the oracle on the nucleation corpus, including the planted retirements (F5).

**SR-2 — Parallel and retired relations stay distinct.** Two assertions with the same source, predicate and target are two rows, never collapsed (G1). A retired assertion stays in the store but drops out of current traversal unless the query asks for it.
*Test:* the parallel-live and retired cases in `experiments/path-queries/test_writes.py`, on the new engine.

**SR-3 — Stable identity independent of display codes** (A1, K1, unchanged). Entity and assertion identities survive the migration unchanged. Display codes such as OBS-056 remain separate, editable data.
*Test:* every identity and code in the exported record appears unchanged after reingest.

### Transactions and checks

**SR-4 — Checked transactions on stock software** (K3 kept; P1 revised). Graph, material and history changes commit together. Checks run against the candidate state inside the transaction, and a blocking check rolls it back. An advisory check reports without blocking. This must use the engine's own transactions: no forked or patched binding.
*Test:* every case in `test_writes.py` and `scripts/test_native_checks.py` passes on the stock engine. P1's "checked-update binding" clause is retired.

**SR-5 — Checks are scoped to the write where the rule allows it** (I1). A check that only data added by the write can break is evaluated over that write's changes, and the changes are visible to checks. A rule with genuine global dependencies may run over the whole state, and is marked as such.
*Test:* the run-3 scoped cycle check (`write-path-scoped.json`) and the record's CHECK entries, each marked scoped or global.

### Query and authoring

**SR-6 — One standard, declarative query language for stored checks and views** (Q1 revised, Q3 kept). Checks and views remain data in the record. They are written in a mature standard language that has recursive queries, negation, aggregation and joins (Q2). That language is SQL if the engine is SQLite or DuckDB. "SPARQL is the current adopted execution surface" is retired. There is still no bespoke DSL, and no hand-written query translator.
*Test:* all 11 CHECK entries and 28 profile views are re-expressed. Each returns the same entries as the current version on the current record, including planted violations.

**SR-7 — Absence and negation have predictable cost.** GL-019's lesson, generalised: the engine's cost for negation must not grow per outer row in a way the author can't see.
*Test:* the `not_exists.py` cases have equivalents on the new engine, and timing is recorded for each.

### History and material

**SR-8 — Exact history of the migrated record from cutover onward** (K1 restated). Every transaction after cutover is recorded with its actor, message, additions and removals, and any past generation's state is reconstructible.
**Decision needed:** what history crosses the migration. (a) Reingest current state only: earlier history stays readable in the frozen Oxigraph archive and in Git. (b) Replay every past generation into the new engine.
*Test:* reconstructing generation N from history equals the state at N, for every generation after cutover.

**SR-9 — Material and composition provenance** (K2, M1, unchanged): attributed fragments, compositions, pinned selections and revisions.
*Test:* every material reference and fragment in the export resolves after reingest, with identical text.

### Publication

**SR-10 — Verifiable publication in a format the project controls** (A4 revised). Each publication has a deterministic, engine-independent serialisation and a digest, and replay verifies it. The format may change at the migration, and old receipts verify only against the old archive.
*Test:* publish, then reingest, then publish again gives byte-identical output (round-trip).

### Scale and envelope

**SR-11 — A numeric envelope** (S1 and S2 made concrete; WS-006 never set one). Measured on the nucleation corpus scaled up. At 10× it has 143,800 documents and 65,729 assertions, about S1's 100K-element floor. 100× is about S1's 1M collaborative-growth point. The bounds below are proposed and gated at 10×:

| operation | proposed bound (10×) | WS-022 measured at 10× |
|---|---|---|
| checked write, p95 | ≤ 50 ms | SQLite ≤ 2.7 ms and DuckDB ≤ 6.4 ms (global check); SQLite ≤ 1.9 ms scoped; Oxigraph ≤ 14.6 ms |
| any F1–F4 path query, p95 | ≤ 1 s | SQLite ≤ 355 ms, DuckDB ≤ 86 ms, Oxigraph 184 ms–1.14 s |
| full publish (serialise + digest) | ≤ 30 s | canonical dump: SQL 0.26–0.30 s, Oxigraph 1.8–2.1 s |
| reingest from publication | ≤ 5 min | not measured |

At 100× the same measures are reported, not gated, unless the owner sets bounds. For reference at 100×: SQLite's slowest path query (F2) is 3.7 s, DuckDB's 0.76 s.

**SR-12 — Embedded, single-file, standard-library-first.** No server process. The engine ships with Python, or is one pinned wheel from PyPI (Q3).

### Architecture

**SR-13 — Storage stays separable** (B1). The engine sits behind one module, and the SDK, scripts and record never import engine types. Swapping engines later changes that module and the stored queries, nothing else.
*Test:* an import check, so that no module outside the storage module imports the engine.

## Exit criteria for the migration

The migration is complete when all of the following hold, each shown in CI or in a committed result:

1. **Round-trip.** The current record is exported to markdown, then reingested into the new store and published. Every entity, assertion (parallel and retired included), identity, code, field value, material reference and fragment text is present and equal. The comparison script is committed.
2. **Checks and views.** Every Active CHECK and profile view has a new-language equivalent with the same results on the reingested record, including planted violations. The superseded Oxigraph forms are retired in the record.
3. **Path queries.** F1–F5 meet SR-1 against the WS-022 oracle at 1× and 10×.
4. **Transactions.** The `test_writes.py` cases and the native-check lifecycle tests (`test_native_checks.py`) pass on the stock engine (SR-4). Rollback is correct, and its cost is reported.
5. **Envelope.** The SR-11 bounds hold at 10× (about 100K elements), with 100× (about 1M) reported.
6. **History.** SR-8 holds under the history option the owner chooses.
7. **Publication.** Publication CI verifies the new format (SR-10), and the human-record site builds from it.
8. **No fork.** No workflow builds or downloads the patched pyoxigraph wheel. ADR-001 is superseded by a DECISION citing this evidence, and P1 is revised.
9. **One authority.** The Oxigraph record is frozen read-only at a named generation and archived. From cutover there are no dual writable stores (as in nucleation-migration M4).

## Decisions for the owner

1. **The engine, SQLite or DuckDB.** WS-022 favours SQLite for checked writes and having no dependency, and DuckDB for deep analytical reads.
2. **History across the migration:** SR-8 (a) or (b).
3. **The SR-11 numbers:** accept, change, or replace them.
4. **Revising Q1, P1 and A4:** retiring SPARQL as the adopted surface, dropping the binding clause, and allowing a format change at migration.
5. **Representation under SR-1.** Assertions as rows in one relation table (source, predicate, target, standing, plus an id that other rows can reference), against a typed table per relation. The first keeps G1 generic. The second gives tighter indexes, but makes new predicates a schema change.
