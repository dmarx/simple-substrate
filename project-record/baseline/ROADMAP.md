# Roadmap

Generated from native generation 531 (head 785497c5-eaed-5448-a906-9c842b881ea6). Derived projection: do not edit; the native record is authoritative.

Working priorities derived from native workstream, goal and requirement entries. Sequencing is not adoption; each entry's own standing governs.

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Open workstreams by priority (Proposed or Active; standing is not adoption)

Requirement IDs such as A3 or I1 refer to docs/requirements.md until native REQUIREMENT entries exist.

# Enforce authoritative publication on the repository host

Requirement A3. The publication adapter checks exact target Git and native heads, replays
every transition and verifies generated projections in read-only CI. Enforcement of *who* may
advance main is not established: at 2026-12-17 main has no branch protection, no rulesets and
no required checks. POL-001 is Withdrawn and direct filing no longer uses authorization
artifacts, so the earlier authenticated-approval design needs reassessment rather than
completion.

Next: with the owner, choose required checks, up-to-date or merge-queue integration, review
requirements and bypass restrictions; verify positive and negative cases on a disposable
repository first. Decide whether any approval artifact is still needed now that ordinary
repository review governs merges, and audit that a PR changing the verifier together with
record artifacts cannot weaken its own check (trusted workflow boundary).

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P0 · WS-001 · Active.* **Exit criteria:** An unauthorized, stale, duplicate, wrong-target or divergent integration cannot advance main through the supported path, demonstrated on a disposable repository; a retry distinguishes a staged candidate from a published receipt; what the host enforces versus the SDK is documented.

Reference: 49a1c64b-88f5-5d1a-8cab-6ba39410a099

# Exercise two independent collaborators end to end

Requirements A1–A4 and C4. Live reconciliation and opted-in create evidence (OBS-007,
OBS-008) came from one author with serialized integration, not independent collaborators.

Two collaborators author independent intents from the same head. One cites the other's
predicted entry identity and declares the dependency; submit in reverse dependency order.
Confirm blocked status, publish the prerequisite, refresh review, publish the dependent, and
check stable identities, distinct labels, unchanged authorship context and consistent replica
restoration. Include a stale scalar/body correction and an unrelated intervening transaction.
No SDK edit, concretization sweep or stacked knowledge PR should be needed.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P0 · WS-002 · Active.* **Exit criteria:** A real reviewed, owner-integrated exercise (not a fixture) with its evidence and limitations recorded as native observations.

Reference: 12e964c3-3308-51a1-9328-4a959d253dd2

# Reproducible developer baseline and checked-update distribution

Requirements P1–P2; DEC-005. The patched PyOxigraph binding has the same
version string as stock 0.5.14. Publication CI pins a verified Linux wheel artifact (run
49430898424, manylinux_2_38, expiring 2027-03-15); there is no supported release, no
non-Linux build and no upgrade path. The developer handoff now documents installing that
prebuilt wheel and running every regression.

Next: decide supported platforms, fork distribution or an upstream checked-update path, wheel
integrity and provenance, and artifact longevity beyond CI retention. Resolve any legacy
experiment wrapper regressions rather than adding another runtime.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P0 · WS-003 · Active.* **Exit criteria:** A new developer restores, inspects, drafts, reviews and stages from a clean checkout without hidden dependencies and reproduces the kernel and publication regressions; the checked-update binding is identifiable by more than its version string and available beyond CI artifact expiry.

Reference: fd84fe07-9d4c-50a8-b49c-7ef0fc0fa56d

# Incremental validation with differential correctness

Requirements I1–I5; DEC-004. Full native candidate checks remain the
correctness oracle. Start with measured affected-root discovery over representative
constraints; reuse the Git sensor's explicit reverse-reliance closure and conservative
evaluated-state findings as a bounded comparison case, not as proof of general invalidation.
Compare localized results to fresh evaluation at each state, including insertions, removals,
absence/negation, degree spikes, dynamic domains, schema changes, missed events and rebuild. A
full fallback is appropriate when dependency coverage is unknown; never equate unknown with
valid. Measure discovery, evaluation and update cost separately; authors write constraints,
not invalidation rules.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-005 · Proposed.* **Exit criteria:** Localized evaluation equals fresh evaluation across the listed change classes on representative constraints, with discovery/evaluation/update costs reported separately and a sound fallback when coverage is unknown.

Reference: 0fdeb11e-6b5b-5f0b-978f-a3027383c56a

# Scale and contention envelope

Requirements S1–S2. Baseline: a 100K synthetic logical-element single-writer run and the
real-corpus storage evidence (913,602 quads, verified rebuild, flush cadence). Neither
substitutes for the 1M arm, representative skew, concurrent readers/writer behaviour or mixed
checked workloads.

Next: run the existing 1M arm first, recording timeout or OOM as results; then skewed graphs,
import/update/validation, history depth, material size and contention. Separate storage and
peak memory from logical counts, cold/warm queries, candidate/committed checks and
snapshot/rebase/publication costs. Evaluate the single-owner embedded model before choosing a
service or multi-process write contract.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-006 · Proposed.* **Exit criteria:** Measured 1M logical-element results (including failures) and a characterized contention envelope for representative mixed checked workloads; 10M only with measured budgets.

Reference: eb793309-c6ad-506e-ae4a-62adfd9bc8f6

# Nucleation migration: semantic, changed-state and workflow parity

Requirements M0–M4, Q1–Q2, U3. Use Nucleation as the primary integration workload. Exact
held/support and pattern parity and storage evidence exist for the pinned corpus; do not
repeat them. Extend to effective semantics and changed-state parity, then actual workflow
parity, shadow operation and a controlled cutover plan. This does not authorize switching
authority or dropping incremental and scale requirements.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-007 · Active.* **Exit criteria:** Effective-semantics and changed-state parity on the pinned corpus. The checks legacy configuration drives are not translated finding for finding: the converted record carries designed native checks, at least nucleation's working-documents gate with findings equal to the legacy gate's, and every legacy in-force finding class is either imported as a designed check or listed as not imported with its measured volume and the reason. The converted record is published so another record can cite it as a native remote (WS-020). Then a shadow-operation period on real workflows with recorded discrepancies, before any cutover decision.

Reference: 92ef8867-fc5e-5b91-91b5-5de654262c39

# Intrinsic record verification and receipt-chain audit

Requirement A4. Reconcile the useful receipt-chain design from closed, unmerged #25 with the
current direct-filing archives, historical authorization archives and configured projections
(now including generated documents). Verify trusted checkpoints, continuity, absence of forks
and gaps, archive-to-history correspondence and exact head/projections, without replaying every
generation for every normal read. Keep target-transition validation independent.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-008 · Proposed.* **Exit criteria:** An audit that detects a fork, gap, altered archive or projection mismatch on a disposable record and verifies the live record from a trusted checkpoint at bounded cost.

Reference: 5c234d5a-a4c9-5d99-a01b-183392ed3ec9

# Atomic multi-operation intents and broader reconciliation

Requirements A2 and C3. An explicit atomic batch contract: permanent per-operation
identities, ordered internal references, full candidate checks and one receipt. Test
intra-batch references, partial-failure rollback and deterministic re-evaluation. Extend
semantic rebase beyond additive amendments and opted-in create only where safe: preserve
authored versus actual base, compare candidate effects, test incompatible edits, negative facts
and changed governance. No general scripting engine.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-009 · Proposed.* **Exit criteria:** A batch of dependent operations publishes atomically with stable identities and one receipt, and refuses or reconciles each tested incompatible-change case deterministically.

Reference: 1c979ac0-8f42-53d7-88c1-ff5635459251

# Schema lifecycle and reusable profile authoring

Requirements C1–C3 and U1. Build on bounded term rename, label reallocation, typed edge
insertion and optional mediation through explicit reviewed migrations with affected
population and historical profile resolution. Test data conversion, relation semantics,
cardinality and dependent queries/templates; reject ambiguity and never silently reinterpret
history. Make profiles easier to author, discover and validate across real Nucleation, Luria
and Anthology schemes.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-010 · Proposed.* **Exit criteria:** A reviewed nonadditive migration publishes with affected population, historical interpretation and dependent views verified; profile authoring is exercised on at least two real external schemes.

Reference: 72680f85-f339-5e37-90d6-127eda03a42f

# Material correction, provenance and knowledge lifecycle

Requirements K2–K4 and M1. Exercise composition-level provenance in actual correction
workflows; richer evidence and challenge actions; preserve pinned references and retired
assertions. Reuse metadata-only Git pins and conservative correspondence; keep historical
attribution separate from current reliance and object identity separate from text and
standing.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-011 · Proposed.* **Exit criteria:** A real correction workflow preserves earlier material, pinned references and retired assertions, with exact composition provenance inspectable afterwards.

Reference: d0d50ac6-3bb3-5ff3-afaa-bfe7ea9f4238

# Sensor and perspectival inquiry across records

Requirements U2–U3; HYP-001 (Proposed). Reuse bounded telemetry partitioning, offline
remote pins and explicit-reliance findings, and the now-separate SDK journal (sdk-record/) as
a second independently governed record. Test real inquiry across records, stale or missing
observations and restoration; generalize interfaces only as workloads require. No automatic
sensor authority or generic cross-record query engine.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-012 · Proposed.* **Exit criteria:** A real inquiry spanning two independently governed records with explicit pinned citations, handling a stale and a missing observation, recorded as native evidence for or against HYP-001.

Reference: e97ba08b-28e4-58b8-8ebb-2aa4e6601361

# Bounded publication cost and inbox retirement

In flight under #120 after POL-001 was withdrawn. Direct filing replaced mandatory
authorization; make the remaining persistent inbox, speculative advisory review and
arbitrary staging ceilings opt-in or remove them, and keep per-filing CI cost proportional to
the change without weakening exact replay. Generated orientation documents (STATE.md,
ROADMAP.md) remove the hand-maintained state that previously drifted.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P1 · WS-013 · Active.* **Exit criteria:** Ordinary filing needs one PR with no inbox step, routine CI cost is measured and bounded, and no check is weakened; legacy paths remain only for historical replay.

Reference: e7ae395b-b8b6-59cf-996a-57caf130096d

Labels are optional data. When an entry has none, its display label resolves according to logic configured for the record or scheme, defaulting to the identity, with an easy switch to resolve empty, warn (softly encouraging a label) or error (requiring one). The missing-label check is already advisory.

*P1 · WS-016 · Proposed.* **Exit criteria:** A record or scheme configures how a null label resolves: identity (default), empty, warn or error; views and publications use the resolved label; the configured warn/error behaviour is enforced through native checks; a resolved identity is never treated as a meaningful label (the counterfeit DP-4 warns about). Body prose cites entries by identity token (for example `[[<uuid>]]`), rendered as the current resolved label in views and publications, so a relabel needs no text edit; drafting through the CLI converts a typed label into a token. Relabelling keeps the old label in a `formerly` field, and one advisory native check reports any current body that still mentions a former label (current body references only, not superseded fragments); the PROP-001/PROP-002 mentions in existing workstream bodies are resolved.

Reference: 35d79b9d-06e9-5aea-b5c5-7b6e85e0b3a8

Onboarding fails quietly: stale prose is read and trusted. Move each kind of onboarding fact up the ladder from prose to a guard or generation, so drift fails a check instead of a newcomer.

*P1 · WS-019 · Proposed.* **Exit criteria:** Nothing in onboarding material is authored twice. The contributing procedure is rendered from the native procedure, protocol and guideline entries rather than restated; the module map is generated from module docstrings; entry standing is linked to generated documents, never restated; cited labels become identity tokens (WS-016). What cannot be generated is guarded (tests/test_handoff.py; CLI commands named in the runbook checked against the parser). A short generated agent briefing, mirrored to a root AGENTS.md through publication.json, lists Active guidelines and policies and current priorities with links into the generated documents. Experiment READMEs that describe superseded interfaces are marked historical.

Reference: e8f44030-da97-52fd-8281-fb426cb9fc44

Luria keeps external authority external: a remote's identity is distinct from its content pin, and the latest observation from endorsement. This record has pinned remotes only in the workflow-observability experiment, and cites nucleation as text. Build the remote declaration, foreign citation, lock and refresh on the existing runtime, starting with nucleation as the first remote. Not a cross-record query engine, and no authority over the remote (WS-012 keeps inquiry across records; WS-016 supplies local identity tokens).

*P1 · WS-020 · Active.* **Exit criteria:** A record registers each remote as a native entry with standing: where it lives, the pin (commit, and generation and digest for a native record) and how its entries are addressed. Material and fields cite a foreign entry by remote and identity, rendered with the foreign label at the pin. A committed lock records each pin and resolution, so CI and offline checkouts resolve the same way without network access. Moving a pin is an ordinary, reviewed filing that reports which cited targets changed, were relabelled, changed standing or disappeared. Unresolved or stale foreign citations are advisory native findings. It works for a published native record. Nucleation is cited as a native remote once converted (WS-007); the file-layout resolver is interim migration machinery, and OBSERVATION's upstream tag and relay record cite nucleation through whichever is current.

Reference: 145ec352-5087-543b-bff4-7ae5dcc2677b

Luria scans prose for citation status and records acknowledgements; here citations are opaque strings. Depends on identity tokens (WS-016) and remotes for anything to resolve.

*P1 · WS-021 · Proposed.* **Exit criteria:** Every citation in current material, local identity token (WS-016) or foreign citation (remotes), is resolved by the runtime. Native findings report dangling citations and citations of entries not in force. An acknowledgement recorded natively with a reason excuses one citation, and is itself reported when it no longer excuses anything.

Reference: 66aa8dda-2b7c-5160-b6b8-91123bf14bcd

Replace Oxigraph with SQLite as the record's storage. The goal is to meet the requirements Oxigraph fails, above all directly traversable relations, checked transactions without a forked binding, and atomic batches. This workstream is not driven by a performance bound.

Decisions (owner, 2026-12-18):
- SQLite through Python's standard library;
- only current state crosses the migration;
- no numeric envelope: performance is judged against the requirements and the Oxigraph baseline;
- Q1 and P1 revised; A4 retired, since this is an embedded store alongside a Git repository, not a distributed database;
- one generic relations table;
- every row has an id and timestamps;
- retirement is removal plus history;
- batch updates required.

Full requirement text: https://github.com/dmarx/simple-substrate/blob/main/docs/storage-requirements.md.

Process note: the DECISION scheme has no action to supersede an Active decision, so superseding ADR-001 at cutover (exit 8) needs an additive profile amendment first.

Further owner decisions, 2026-12-18:
- the committed `.db` is the source of truth; projections and exports are for reading and comparison (ADR-005);
- at merge, a workflow applies a pull request's contributions as one checked batch; pull requests carry no `.db` changes (ADR-005);
- A2 restated: row-version guards and foreign keys replace the concurrent-authorship machinery (REQ-011, OBS-058);
- Luria allocates every id from per-worktree randomness; the store never allocates (REQ-030, ADR-006).
- retirement is a semantic status, separate from removal, which is garbage collection refused while anything references the row; every row with an id can be referenced (REQ-033);
- text: spans first, compositions deferred; citable text is a value type, stored as segments of strings and references; display codes are display only and Luria resolves mentions on ingestion; scope is text stored in the database (REQ-026, OBS-059).

*P1 · WS-023 · Active.* **Exit criteria:** 1. Round-trip: the current record is exported to markdown, reingested into the new store as one batch, and published. Every entity, assertion (including assertions about assertions), identity, code, field value, material reference and fragment text is present and equal. The comparison script is committed.
2. Checks and views: every Active CHECK and profile view has an equivalent in the new language with the same results on the reingested record, including planted violations. The Oxigraph forms are retired.
3. Path queries: WS-022 F1–F5 as single recursive queries, matching the oracle at 1× and 10×.
4. Transactions: the WS-022 checked-write cases and the native-check lifecycle tests pass on stock SQLite, with rollback correct and its cost reported.
5. Performance report: WS-022 measures and the record's own operations are compared against the Oxigraph baseline, and the owner has reviewed any regressions.
6. History and batches: exact history from cutover; atomic, once-checked batches.
7. Publication: the `.db` is committed and changed only by the merge workflow (ADR-005); pull requests carry contributions and get a CI preview. The human-record site and projections build from the committed database. Replay verification of publications is retired.
8. No fork: no workflow builds or downloads the patched pyoxigraph wheel. ADR-001 is superseded (after the DECISION supersede action exists), and P1 is revised.
9. One authority: the Oxigraph record is frozen read-only at a named generation and archived, with no dual writable stores.
10. Identity and concurrency: Luria allocates every id and the store refuses inserts without one (REQ-030); A2's acceptance passes with row-version guards (REQ-011); contribution format 3, concurrent.py and reconciliation.py are removed.
11. Text: every live text is stored as segments, with UUID and code mentions resolved by Luria at reingest (REQ-026). A resolution report listing every mention left literal or resolved by code is reviewed by the owner before cutover. REQ-033's retire and remove tests pass.

Reference: 19c3d6e0-9161-5b05-b272-a23d556b1aee

# Deferred expansions: only after evidence

Consider automated authorized publication, checkpoint/incremental transport, broader SHACL
tooling, reusable external material/federation interfaces, multi-process deployment and larger
schema migration only after earlier workstreams reveal demand. Do not reintroduce the
experimental custom Git journal, a bespoke query DSL, an independent FancyDoc authority,
generic CRDT convergence, a branching authoritative history or speculative service
architecture merely because they are possible.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

*P2 · WS-014 · Proposed.* **Exit criteria:** A specific expansion is proposed as its own workstream with the workload evidence that motivates it.

Reference: f5f11468-5efe-575f-8f6b-87db9da391bd

Mediate agent access to the record through a toolkit built on the CLI/SDK, so agents dogfood the tooling and cannot bypass it.

*P2 · WS-017 · Proposed.* **Exit criteria:** An MCP server or toolkit exposes read, draft, review and publication-preparation operations over the CLI/SDK; agents file without hand-written payloads or temporary files; the gaps in OBS-024 are closed or recorded as declined.

Reference: a88d23de-3fe3-5444-9268-84322b705faf

A first mechanism exists: OBSERVATION's `upstream` tag, `relayed` record, and an advisory check listing tagged but unrelayed observations. This workstream makes the relay reciprocal and less manual: agreeing the intake on each side, generating drafts from tagged entries, and relaying in both directions. Tags are not relays: the debt stays visible until the receiving inquiry has the finding.

*P2 · WS-018 · Proposed.* **Exit criteria:** Tagging covers every scheme that can carry consequential findings, not only observations; a relay step drafts the upstream entry (nucleation's own intake: a note or lead citing this record by identity) and records where it landed; nucleation can tag its entries for this record the same way, so the relay runs both directions; the advisory pending-relay check reports zero for relays older than an agreed window, or each exception carries an expiry (DEC-008).

Reference: cc6daded-9a59-51d2-bec7-1c9b7b6f5bd0

Relations are Assertion entities with identity, so they can carry properties, exist in parallel, be retired without erasure and be talked about (K1). That makes them unreachable by SPARQL property paths, and every transitive feature of nucleation's record (supersession, reliance and load-bearing counts, lines of work, argument chains) needs one (OBS-039). This workstream finds a representation and query form that gives path queries over relations without giving up what assertions provide, and measures it at nucleation's scale.

In scope: transitive and alternation paths over one or several predicates, either direction, over live assertions only; how the choice affects snapshots, replay and digests; cost at scale (WS-006). Out of scope: a general graph query language, queries across records (WS-012), and converting nucleation's relations themselves (WS-007), which this unblocks.

## Comparison, including the engine (added 2026-12-18)

At the owner's request this workstream also rebaselines the engine on this workload. The original selection (ADR-001) compared Neo4j and Oxigraph on localized validation and never measured recursion over reified relations. Four arms run on the same converted nucleation record and the same independent oracle:
- **A0:** today's representation, as the baseline.
- **A1:** a derived direct-triple graph.
- **A2:** RDF 1.2 reifiers, which make the asserted triple and the assertion's existing URN the reifier.
- **A3:** a recursion-native embedded engine, with DuckDB recursive CTEs as the first candidate.

Each arm is measured on expressibility, oracle agreement, query and write cost at 1×, 10× and 100×, and its effect on checked transactions, snapshots, digests (DEC-013) and migration. The decision rule is stated before the run: keep one authoritative Oxigraph store (A1 or A2) if it qualifies; choose A3 only if neither does. Replacing the engine would be a decision of its own.

The design is in experiments/path-queries/README.md. The RDF 1.2 feasibility probe has run: see the linked observation. It found pyoxigraph 0.5.14 supports what A2 needs, and our snapshot code does not yet accept triple terms.

*P2 · WS-022 · Proposed.* **Exit criteria:** A check or query can follow relations transitively over one or several predicates, in either direction, over live assertions only, while assertions keep their identity, properties, parallel assertions and retirement. A decision records the representation chosen, including its effect on snapshots, replay and digests. On the converted nucleation record, the supersession closure and the reliance closure are computed this way, the reliance dependents count equals luria's `load-bearing` count for every document, and the cost is measured and recorded against the scale envelope (WS-006). Composed relations that test an intermediate node (nucleation's `argued_from`) are either supported or listed as out of scope with the reason.

Reference: e7c9bab9-fde1-5661-a501-3f5907bdf90e

## Goals

| Label | Scheme | Standing | Title | Identity |
| --- | --- | --- | --- | --- |
| GOAL-001 | GOAL | Active | Make consequential knowledge progressively more justifiable | f795e183-69c2-5c8a-842d-921f72e14166 |

## Requirements

| Label | Scheme | Standing | Title | Identity |
| --- | --- | --- | --- | --- |
| REQ-001 | REQUIREMENT | Active | C3 — Reviewed grammar extension and historical interpretation | 067f82b1-0d5a-5bb7-9875-11f53c3d2288 |
| REQ-002 | REQUIREMENT | Active | Expose consequential grounds and justification gaps | c8507dcf-8160-50c0-ab14-5f1b2f1d1d40 |
| REQ-003 | REQUIREMENT | Active | I2 — Equivalence of incremental and fresh evaluation | 4968a93c-d8e9-58f4-8e37-9972439d7c0f |
| REQ-004 | REQUIREMENT | Active | C2 — Discoverable contributor interface and context | 235772d4-e8bd-58d3-91f6-5f3ac805cc75 |
| REQ-005 | REQUIREMENT | Active | I3 — Automatic dependency handling and conservative fallback | 6ed9ed58-bc3e-53ee-8b4c-53b9b178828b |
| REQ-006 | REQUIREMENT | Active | Q3 — Reuse mature execution infrastructure | b00bf180-1467-5ce3-8d88-650da4a342d4 |
| REQ-007 | REQUIREMENT | Active | U2 — Inspectable reproducible scoped context | 8444cfc2-5645-5ac3-b55f-af7a7c928eb8 |
| REQ-008 | REQUIREMENT | Active | Q1 — Standard expressive inquiry and constraint authoring | 61a1b2d8-b0b0-539a-a010-38f85350bcf0 |
| REQ-009 | REQUIREMENT | Active | S1 — Representative scale investigation targets | 76b64a5d-5444-5c00-af22-a7a0d2e0adaa |
| REQ-010 | REQUIREMENT | Active | K1 — Stable identity, coherent native inquiry and history | f1334080-7a1c-5379-8167-78c60c0b7bc9 |
| REQ-011 | REQUIREMENT | Active | A2 — Immutable intents, dependencies and semantic preconditions | a26e60ff-6b01-52db-92cb-6fcd3b30b7c1 |
| REQ-012 | REQUIREMENT | Superseded | A4 — Recoverable verifiable publication and continuity | 9d426ad4-66da-55e7-a7c3-13091ae66868 |
| REQ-013 | REQUIREMENT | Active | K3 — Coherent checked transactions and fail-closed capabilities | d4682df3-c59e-58f9-bc47-b08390f87f3b |
| REQ-014 | REQUIREMENT | Active | I1 — Localized validation and realization | 568ece81-f91a-5ff8-a11d-e09ace5ae9ba |
| REQ-015 | REQUIREMENT | Active | Q2 — Representative graph inquiry patterns and witnesses | 2a00c981-6021-5967-956b-8c29f6b08d32 |
| REQ-016 | REQUIREMENT | Active | C4 — Independent checkout collaboration and recovery | feea7f5e-e51d-58b6-98b7-7338313fc2ec |
| REQ-017 | REQUIREMENT | Active | P2 — Maintained API and explicit migration scope | ae29fb3a-4e85-5a99-af34-6fec2d237106 |
| REQ-018 | REQUIREMENT | Active | C1 — Project-configurable knowledge grammar | fd420dea-968b-5e3e-ad94-7d4a0fc3c148 |
| REQ-019 | REQUIREMENT | Active | G1 — Independent identity of assertions | 839abb48-bdb7-589c-8fca-8eb459f76226 |
| REQ-020 | REQUIREMENT | Active | I5 — Reconstructible derived computation and explicit freshness | 3aba757a-2852-5a2c-9a19-5373909e80ff |
| REQ-021 | REQUIREMENT | Active | B1 — Separable reusable architecture | e82cb268-e4f2-5b5a-a23b-ca9611a28a09 |
| REQ-022 | REQUIREMENT | Active | U3 — Deliberate evaluation and migration of existing workflows | d7138255-040a-5e31-abcc-bf55544ced16 |
| REQ-023 | REQUIREMENT | Active | K4 — Correction, withdrawal and standing evolution | 01a52eb7-eef4-5cb6-9a1b-9b2b33a183b6 |
| REQ-024 | REQUIREMENT | Active | A3 — Explicit authority and current-state publication review | 740bccc2-562b-5e03-b4d6-da6807b56b91 |
| REQ-025 | REQUIREMENT | Active | S2 — Contention, topology and resource envelope | e91d7dd0-19d5-56fb-a481-af2cca632555 |
| REQ-026 | REQUIREMENT | Active | M1 — Attributed material and exact composition provenance | b1661177-2b51-5c5a-8b29-2c2f5b6f3cb7 |
| REQ-027 | REQUIREMENT | Active | P1 — Identified installable checked-update binding and SDK | 2ffebe25-6c97-586a-9f32-8dfc0d35ee67 |
| REQ-028 | REQUIREMENT | Active | K2 — Attributed material, revisions and retained context | 1b5b4453-ed98-562a-b3e7-1d490891e528 |
| REQ-029 | REQUIREMENT | Active | U1 — Project-evolvable representation and collaboration | 989165cf-2c37-53fe-9f7d-00de0ef22510 |
| REQ-030 | REQUIREMENT | Active | A1 — Permanent identities independent of display codes | 9f108c74-ffa4-5527-a7db-6966aa2844e1 |
| REQ-031 | REQUIREMENT | Active | I4 — Coherent advisory findings and transactional enforcement | c98704d6-0474-579f-8658-1c04c341b47f |
| REQ-032 | REQUIREMENT | Active | Relations are first-class and directly traversable | b7ee3b30-7e78-57a3-8e18-506283de4d95 |
| REQ-033 | REQUIREMENT | Active | Every row has its own identity and timestamps | 65b6ce74-a184-59de-8a67-d28cfde8093a |
| REQ-034 | REQUIREMENT | Active | Batch updates are atomic and checked once | dc244ba3-19a1-53b6-9e1c-71cdd72b1398 |
