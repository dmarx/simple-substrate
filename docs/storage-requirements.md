# docs/storage-requirements.md

# Storage requirements and migration exit criteria

Status: filed in the record at G478–G496 and amended at G497–G531 (dmarx/simple-substrate#206), with the owner's decisions of 2026-12-18 applied: SQLite, current state only, no numeric envelope, Q1/P1 revised, A4 retired, one generic relations table, every row with an id and timestamps, retirement as removal plus history, and batch updates required.

| Here | In the record |
|---|---|
| SR-1 | REQ-032 (new) |
| SR-2 | REQ-033 (new), with evidence OBS-057 (relation usage counts) |
| SR-14 | REQ-034 (new) |
| SR-6, SR-4 | revisions appended to Q1 (REQ-008), P1 (REQ-027) |
| SR-10 | restates C4 (REQ-016); A4 (REQ-012) is superseded |
| other SR-n | the existing requirements they restate, unchanged |
| SR-3 | revision appended to A1 (REQ-030) |
| SR-15 | revision appended to A2 (REQ-011), with evidence OBS-058 |
| Integration at merge; `.db` as the record | ADR-005 (Active) |
| Luria allocates identity | ADR-006 (Active) |
| SR-2 (retire, remove) | REQ-033 body and acceptance corrected (G519–G520, corrected again G526–G527) |
| SR-2, SR-8 (no generation counter) | REQ-033 body corrected (G532) |
| SR-9 | revision appended to M1 (REQ-026) and acceptance replaced, with evidence OBS-059 |
| Exit criteria | WS-023 (Active, P1) |
| Engine choice | ADR-004 (Active) |

At G500 an additive profile amendment added `set-requirement-acceptance`, used to correct REQ-033's acceptance.

ADR-001 stays Active. The DECISION scheme has no action to supersede an Active decision, so superseding it at cutover (exit criterion 8) needs an additive profile amendment first.

Diagrams of the prospective implementation, with the questions still open: [storage-design.html](storage-design.html) (open the file in a browser; GitHub shows its source).

## Why revisit now

- **Path queries are the motivating need.** Assertions are stored as entities (`?a ss:source ?s ; ss:predicate ?p ; ss:target ?t`), so they can carry identity, standing and relations about themselves (G1). Every hop of a traversal therefore goes through an assertion node. No engine's recursive operator can follow that directly. In WS-022 the stored form (arm A0) could not express a cycle check at all; recursion needed either a derived edge graph (A1) or reifiers (A2).
- **The current engine needs a forked binding** to get checked transactions (P1, #203). That is an ordinary transaction in any DBMS.
- **Byte compatibility is not a constraint (owner, 2026-12-18).** The store can be published to markdown and reingested, so the migration need not preserve canonical N-Quads or replay old digests in the new engine.

## Requirements

Each one is numbered SR-n, linked to the existing requirement it restates or revises, and given a test that decides it.

### Data model

**SR-1 — Relations are first-class and traversable.** An assertion is a row with its own identity (SR-2). Like any other row, it can be the source or target of another assertion (G1). It must also be directly traversable as an edge from source to target, so that a variable-length path query is a single recursive query over relations, with no per-hop join through an assertion entity and no separately maintained derived graph.
*Representation (owner, 2026-12-18):* one generic relations table, `relation(id, source, predicate, target, position, profile_digest, created_at, updated_at)`, indexed for traversal by predicate and source. `source` and `target` hold any row's `id`, an entity's or another relation's, so assertions about assertions need nothing special. `position` and `profile_digest` carry today's per-assertion `index` and `digest`. This is the shape WS-022's SQL arms used (`experiments/path-queries/sql_arms.py`), and it met every path feature and checked-write workload there. The pilots didn't try typed per-relation tables, so this choice is "sufficient, as measured", not "best of two".
*Test:* WS-022 features F1–F4 (supersession closure, reliance dependents, extends/corrects closure, argued-from) are each written as one recursive query. Each matches the oracle on the nucleation corpus, including the planted removals (F5).

**SR-2 — Every row has its own identity and timestamps** (owner, 2026-12-18). Every row in every table, whether entity, relation, field value, material, fragment or commit, has a unique `id`, `created_at` and `updated_at`. Nothing is keyed by its content: no natural keys, and no uniqueness constraint on (source, predicate, target).
- **Parallel relations** follow from this: two assertions of the same (source, predicate, target) are two rows. Neither the record nor the nucleation corpus has one today, so the design allows them rather than any use case demanding them.
- **Timestamps are metadata.** `created_at` and `updated_at` record when a transaction wrote the row. Export and reingest preserve them (SR-10).
- **Retirement and removal are separate decisions** (owner, 2026-12-18; this replaces "retirement is removal").
  - *Retired* is a semantic status the profile defines, stored as an ordinary value on the row. Relations have ids, so a relation carries a status like any entity. A retired row stays present. Prior bodies, for example, are retired body relations and stay visible.
  - Every row with an id can be referenced, retired or not. ("Citable" names the free-text type of SR-9, not a property of rows; an earlier draft misread it.)
  - *Removal* is garbage collection, decided separately. It is refused while anything still references the row (foreign keys). History records that it existed (SR-8).
*Test:* a schema check that every table has `id`, `created_at` and `updated_at`. Timestamps survive the round-trip unchanged. Parallel relations are stored and traversed as distinct rows. A retired row can still be referenced. Removing a row that is still referenced is refused. A removed row is absent from current state and present in history.

**SR-3 — Luria allocates identity; the store never does** (A1 revised; owner, 2026-12-18). Every row a contribution creates (entity, relation, material reference, fragment, value) gets its id from Luria before the database sees it: `uuid5(contribution, operation, index)`, where the contribution id comes from a per-worktree random seed and a local counter. The seed is generated when a worktree is first used and kept outside Git. The store requires an id on every insert and only enforces uniqueness (primary key) and existence (foreign key). So an author can cite anything it has drafted before it merges, the CI preview and the merge produce the same ids, a retried apply is idempotent, and insert-only contributions from different worktrees never collide. Identities survive the migration unchanged, and display codes such as OBS-056 remain separate, editable data assigned at merge.
*Test:* every identity and code in the old record appears unchanged after reingest. The store refuses an insert without an id. Two worktrees drafting in parallel produce disjoint ids; a copied worktree's colliding insert is refused by the primary key, not applied.

### Transactions and checks

**SR-4 — Checked transactions on stock software** (K3 kept; P1 revised). Graph, material and history changes commit together. Checks run against the candidate state inside the transaction, and a blocking check rolls it back. An advisory check reports without blocking. This must use the engine's own transactions: no forked or patched binding.
*Test:* every case in `test_writes.py` and `scripts/test_native_checks.py` passes on the stock engine. P1's "checked-update binding" clause is retired.

**SR-5 — Checks are scoped to the write where the rule allows it** (I1). A check that only data added by the write can break is evaluated over that write's changes, and the changes are visible to checks. A rule with genuine global dependencies may run over the whole state, and is marked as such.
*Test:* the run-3 scoped cycle check (`write-path-scoped.json`) and the record's CHECK entries, each marked scoped or global.

### Query and authoring

**SR-6 — One standard, declarative query language for stored checks and views** (Q1 revised, Q3 kept). Checks and views remain data in the record. They are written in a mature standard language that has recursive queries, negation, aggregation and joins (Q2). With SQLite (SR-12) that language is SQL, using recursive CTEs for paths. "SPARQL is the current adopted execution surface" is retired. There is still no bespoke DSL, and no hand-written query translator.
*Test:* all 11 CHECK entries and 28 profile views are re-expressed. Each returns the same entries as the current version on the current record, including planted violations.

**SR-7 — Absence and negation have predictable cost.** GL-019's lesson, generalised: the engine's cost for negation must not grow per outer row in a way the author can't see.
*Test:* the `not_exists.py` cases have equivalents on the new engine, and timing is recorded for each.

### History and material

**SR-8 — Exact history from cutover onward** (K1 restated). Every transaction after cutover is recorded with its actor, message, additions and removals, and the state after any later commit is reconstructible. There is no generation counter, and the store imposes no order on commits (owner, 2026-12-18). Only current state crosses the migration (owner, 2026-12-18). Earlier history stays readable in the frozen Oxigraph archive and in Git, and is not replayed into the new store.
*Test:* reconstructing the state after commit C from history equals the state recorded at C, for every commit after cutover. The state at cutover equals the reingested state.

**SR-9 — Text with embedded references, and spans** (M1 revised, K2 kept; owner, 2026-12-18). Scope is text stored in the database. Text adjacent to it, such as code and tests, and text in other records are out of scope for now.
- **Citable text is a value type:** free text that may contain identifiers. The store keeps it decomposed into an immutable, ordered list of segments, each a literal string or a reference to a row, and recomposes it into the logical text on read. Editing writes a new text and retires the old body relation (SR-2). A reference segment's target is a foreign key, so a mention is a traversable edge ("where is X mentioned" is one query), and it keeps its identity when the text around it changes. Diffing two versions aligns on reference segments.
- **A span is a text, a start and an end, with its own id.** Offsets count Unicode code points within literal segments, and each reference segment counts as one unit, as spaCy counts tokens. So a span does not move when a cited row's display changes.
- **Bodies and selections are relations.** `relation(entry, 'body', text)` and `relation(entry, role, span)` replace material references and their interval encoding.
- **Luria resolves mentions on ingestion.** Display codes such as `OBS-056` are display only. Luria resolves each code or UUID it finds to the row it identifies: one that exists, or one created in the same contribution. Anything that resolves to neither stays literal text. An entry created in the same contribution has no code yet; the author cites it by a handle Luria resolves to its allocated id (SR-3). Rendering shows a reference's current code.
- **Compositions are deferred.** Templating covers most of the need. The one existing composition is flattened into a text at reingest.

Evidence (OBS-059): the 237 live texts at G517 mention 197 UUIDs, of which 15 are rows in this record, 10 contribution ids and 172 rows of other records, and 603 display codes, of which 510 match a local code. Some of those matches are other records' codes that happen to coincide (dmarx/simple-substrate#207), so resolution at reingest needs review (exit criterion 11). References into other records wait until remotes are designed.
*Test:* a text round-trips through segments to identical rendered text. Every reference segment's target exists. A span's rendered substring is unchanged after a cited entry's code changes. Editing a text produces a new text whose reference segments align with the old one's.

### Publication

**SR-10 — The database file is the record** (C4 restated; A4 retired; owner, 2026-12-18). Simple Substrate is an embedded store that lives alongside a Git repository, not a distributed database. The SQLite `.db` file is committed to the repository and is the source of truth. Burn previews, projections, the human-record site and any exports are derived from it for people to read; none is reingested. Git provides history, transport and content integrity; publication is not verified independently of Git.
Pull requests carry contributions, not changes to the `.db` (Git cannot merge two edits of a binary file). At merge, a workflow applies the pull request's contributions to the default branch's database as one checked batch (SR-14, SR-15) and commits the result. CI previews a pull request's effects for review.
*Test:* a pull request that edits the `.db` directly is refused. Two pull requests drafted from the same head both merge, each applied by the workflow, and the committed database passes every Active check. The site builds from the committed database.

### Performance and engine

**SR-11 — Performance serves the requirements; there is no fixed envelope** (S1 and S2). The owner sets no numeric bounds (2026-12-18). The migration is motivated by the old store failing the requirements, above all SR-1, SR-4 and SR-14, not by an exceeded bound. Performance is therefore judged against what the other requirements need, and against the Oxigraph baseline on the same workloads:
- the WS-022 measures (path features, checked writes, rollback, publish) are reported at 1×, 10× and 100× of the nucleation corpus. 10× is about S1's 100K-element floor and 100× about its 1M point;
- the record's own operations (filing a contribution, publishing, building the human record) are timed before and after;
- a regression against the baseline is flagged for the owner's judgement. It is not an automatic failure.
*Test:* a committed comparison report covering both lists.

**SR-12 — SQLite, embedded, standard library** (Q3; owner, 2026-12-18). Python's `sqlite3` module, one database file, no server process and no extra wheel. If a feature the requirements need is missing from the SQLite version Python bundles, that is recorded as a finding, not worked around with a fork.

### Architecture

**SR-13 — Storage stays separable** (B1). The engine sits behind one module, and the SDK, scripts and record never import engine types. Swapping engines later changes that module and the stored queries, nothing else. This division of labour should let a distributed database replace the engine if one is ever needed; we don't build one here (owner, 2026-12-18).
*Test:* an import check, so that no module outside the storage module imports the engine.

### Batch updates

**SR-14 — Batch updates are atomic and checked once** (new; owner, 2026-12-18). Many changes are applied in one transaction: a batch of contributions, a bulk import, or a whole reingest. The batch commits or rolls back as a whole. Checks run once, against the batch's final candidate state, scoped to the batch's changes where the rule allows (SR-5), not once per change. A refused batch leaves the store unchanged and reports every failing check. The cost of a batch grows with the batch's size, not with the size of the store times the number of changes.
*Test:* `rollback.py`-style runs at 1, 100 and 10,000 changes per transaction, committed and rolled back, with assertion counts checked. A batch with one violating change is refused whole. The full reingest (exit criterion 1) runs as one batch.

### Concurrent authorship

**SR-15 — Contributions apply at the current head and guard what they read** (A2 restated; owner, 2026-12-18). Contributions are drafted against whatever head the author saw and applied to whatever head the default branch has at merge. A contribution records the `updated_at` of every row it read or edits. Apply refuses it if any of those rows has changed since; each field value is its own row, so the guard is per field and needs no declaration. A contribution citing a row that does not exist yet (one from an unmerged pull request) fails its foreign key and waits; within one pull request, contributions apply in order. A contribution also records the definition of the action it uses, and is refused if that definition changed. A refused contribution is redrafted, never rewritten.
This replaces the A2 machinery: whole-snapshot base digests, ancestor-snapshot reconstruction from historical deltas, declared `depends_on` and `requires`, and profile-extension reconciliation (`luria_sdk/concurrent.py`, `luria_sdk/reconciliation.py`, contribution format 3). That machinery existed because a base was a whole-snapshot hash and RDF values had no row identity. It was used by 117 of 490 contributions, all applied between G20 and G173, and none since (OBS-058). A row-version guard detects change, not changed meaning; the old guards made the same disclaimer. Two parallel inserts of the same finding are both valid; checks catch semantic duplicates.
*Test:* A2's acceptance: a contribution whose prerequisite has not merged waits, then applies; an unrelated intervening change does not force a redraft; an intervening edit to a row the contribution read refuses it; a changed action definition refuses it.

Context: WS-022 run 3 showed a check runs once per transaction and that rollback costs about the same as commit on every engine, but batching was never stated as a requirement. Today `scripts/batch_publication.py` chains contributions as separate checked transactions.

## Exit criteria for the migration

The migration is complete when all of the following hold, each shown in CI or in a committed result:

1. **Round-trip.** The current record is exported (markdown, JSONL or whatever suits the comparison; this is how the criterion is evaluated, not an architectural requirement), then reingested into the new store and published. Every entity, assertion (including assertions about assertions), identity, code, field value, material reference and fragment text is present and equal. The comparison script is committed.
2. **Checks and views.** Every Active CHECK and profile view has a new-language equivalent with the same results on the reingested record, including planted violations. The superseded Oxigraph forms are retired in the record.
3. **Path queries.** F1–F5 meet SR-1 against the WS-022 oracle at 1× and 10×.
4. **Transactions.** The `test_writes.py` cases and the native-check lifecycle tests (`test_native_checks.py`) pass on the stock engine (SR-4). Rollback is correct, and its cost is reported.
5. **Performance report.** The SR-11 comparison against the Oxigraph baseline is committed, and the owner has reviewed any regressions.
6. **History and batches.** SR-8 holds from cutover. SR-14 holds, including the whole reingest as one batch.
7. **Publication.** The `.db` is committed and changed only by the merge workflow; pull requests carry contributions and get a CI preview (SR-10). The human-record site and projections build from the committed database. Replay verification of publications is retired.
8. **No fork.** No workflow builds or downloads the patched pyoxigraph wheel. ADR-001 is superseded by a DECISION citing this evidence, and P1 is revised.
9. **One authority.** The Oxigraph record is frozen read-only at a named generation and archived. From cutover there are no dual writable stores (as in nucleation-migration M4).
10. **Identity and concurrency.** Luria allocates every id and the store refuses inserts without one (SR-3). SR-15's tests pass, and contribution format 3, `concurrent.py` and `reconciliation.py` are removed.
11. **Text.** Every live text is stored as segments, with UUID and code mentions resolved by Luria at reingest (SR-9). A resolution report listing every mention left literal or resolved by code is reviewed by the owner before cutover. SR-2's retire and remove tests pass.

## Decisions (owner, 2026-12-18)

1. **Engine:** SQLite (SR-12).
2. **History:** only current state crosses the migration (SR-8).
3. **Performance:** no numeric envelope. It is judged relative to the requirements and the old baseline (SR-11).
4. **Requirement revisions:** accepted. Q1 retires SPARQL as the adopted surface (SR-6), and P1 drops the binding clause (SR-4).
5. **Representation:** one generic relations table (SR-1), as measured in WS-022.
6. **Added:** batch updates (SR-14).
7. **Row identity:** every row in every table has a unique id plus `created_at` and `updated_at`. There are no natural keys, and assertions can be the subject of assertions (SR-1, SR-2).
8. **Retirement:** a semantic status, separate from removal. Removal is garbage collection, decided separately and refused while anything references the row. Every row with an id can be referenced (SR-2). This replaces the earlier "retirement is removal".
9. **A4 retired:** this is an embedded solution that lives alongside a Git repository, not a distributed database. Verifiable publication independent of Git is not needed (SR-10). Storage stays separable so a distributed database could replace the engine (SR-13).
10. **Source of truth:** the committed `.db` file. Projections and exports are for reading and comparison (SR-10).
11. **Integration:** at merge, a workflow applies a pull request's contributions to the default branch's database as one checked batch. Pull requests carry no `.db` changes (SR-10, ADR-005).
12. **A2 restated:** the needs stay; the machinery is replaced by row-version guards and foreign keys (SR-15).
13. **Identity:** Luria allocates every id deterministically from per-worktree randomness; the store never allocates (SR-3, ADR-006).
14. **Text:** spans first; compositions are secondary, mostly covered by templating. Citable text is stored as segments of strings and references, and Luria resolves mentions on ingestion (SR-9).
15. **Codes** such as `OBS-056` are display only; Luria resolves them to UUIDs on ingestion (SR-9).
16. **Scope:** text stored in the database only. References into other records wait for remotes; text adjacent to the database, such as code and tests, is out of scope for now (SR-9).
