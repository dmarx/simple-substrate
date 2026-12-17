# Acceptance and implementation gaps

This ledger answers **how do we know the system is getting closer to
the intended end state?** Read [product vision and requirements](requirements.md)
first. The [roadmap](roadmap.md) orders work; this ledger is not the
roadmap and does not confuse priority with completeness.

Inspected main (2026-12-15): [fcd5bf9009445db2158e9ce19912f915729b8d57](https://github.com/dmarx/simple-substrate/tree/fcd5bf9009445db2158e9ce19912f915729b8d57).
The [native published record](../project-record/baseline/index.json) is generation 28,
with 19 entries and four submitted envelopes at that Git head. PROP-003 and
PROP-004 remain Proposed; OBS-007 and OBS-008 are published observations.
This is an engineering assessment for review, not native approval or a new
execution of the test suite. The earlier handoff's G17 status is historical;
inspect the actual baseline and inbox before acting.

## Evaluation method

Use scoped evidence, not a percentage of completed code or a count of
merged PRs.

| State | Meaning |
| --- | --- |
| Met (scoped) | The requirement's stated bounded test passed; report scope. Never extrapolate a kernel or fixture test to the full user outcome. |
| Partial | Relevant mechanism and evidence exist but a material acceptance case is missing. |
| Open | No convincing implementation or acceptance evidence for the requirement. |

Record evidence type as well: unit/fixture, pinned real corpus, actual
collaborative use, scale measurement, deployment test. A test that
merely executes a command or returns green CI is not an independent
correctness oracle. A reviewed proposal in the inbox is not published.
No score averages away a missing safety or soundness requirement.
A requirement with multiple conditions stays Partial if a required
condition is unverified. "Met (scoped)" here is not a production claim.
All broader behavior must be evaluated at the proposed milestone.

## Requirements ledger

| ID | Assessment | Evidence and remaining gap |
| --- | --- | --- |
| Q1 | Partial | Native SPARQL and profile-authored queries/checks; real-corpus assertion-first formulation [E11], project-local telemetry inquiry [E15]. Broader authoring burden and SHACL choice remain untested. |
| Q2 | Partial | [E3, E11] <!-- cite Q2-witnesses: evidence ci:49498331526/152382048328 — Pinned full-corpus comparison establishes these witness counts, not full legacy parity (CI markers: MIGRATION_REHEARSAL_OK). -->all 45,389 held relations, 46,887 occurrence/orientation supports and 13 pattern witness sets matched on pinned Nucleation<!-- /cite Q2-witnesses -->; held-query bottleneck substantially addressed. Remaining chains, lint classes, broader aggregation, remote/effective semantics and changed-state parity. |
| Q3 | Met (scoped) | <!-- cite Q3-engine: governed-by ADR-001 #d97371c9c699, evidence ci:49498331526/152382048328 — Adopted native engine choice; Native assertion-first SPARQL inquiry demonstrates the chosen engine in use (CI markers: MIGRATION_REHEARSAL_OK). -->Native Oxigraph storage/query, no custom query evaluator<!-- /cite Q3-engine --> [E1, E3, E11]; <!-- cite Q3-query: evidence ci:49498331526/152382048328 — Exact native query results at the new timing; comparison across runs, not a universal benchmark (CI markers: MIGRATION_REHEARSAL_OK). -->assertion-first join achieved substantial speedup without a persisted derived graph<!-- /cite Q3-query -->. Retain as architecture evolves. |
| I1 | Partial | [E2] bounded query and affected-root discovery benchmark; [E11] optimized full query; [E16] <!-- cite I1-reliance: evidence ci:49664236418/152970820812, specified-by experiments/git-file-sensor/test_sensor.py #6e5e8b0b3013 — Bounded transitive live-reliance closure, not general automatic invalidation; the regression asserts closure over declared reliance edges, cycles and retired edges included. -->reverse-reliance closure scoped to changed external source<!-- /cite I1-reliance -->. No measured end-to-end locality for arbitrary configured checks/views; publication/rebase still full scans/evaluation. |
| I2 | Partial | [E3, E11] independent corpus witness comparisons and scoped mutation checks; [E16] changed/ambiguous/missing source, cycles and retired edges tested for explicit reliance findings. No general differential maintained-result suite including negative facts, aggregates and changing domains. |
| I3 | Open | [E16] <!-- cite I3-boundary: evidence ci:49664236418/152970820812, specified-by experiments/git-file-sensor/test_sensor.py #6e5e8b0b3013 — Exact explicit reliance and conservative uncertainty handling; the regression asserts that missing, mismatched or ambiguous observations are unknown, never fresh. -->working invalidation over explicitly declared live reliance, with conservative refusal on unknown/ambiguous source coverage<!-- /cite I3-boundary -->. This is a bounded dependency mechanism, not automatic discovery for arbitrary queries. Full native evaluation remains fallback; <!-- cite I3-target: governed-by PROP-003 #73a837892f70 — The proposed requirements demand automatic handling, beyond the explicit sensor mechanism. PROP-003 was adopted after this pin; re-pinned as governing. -->author-independent dependency handling not established<!-- /cite I3-target -->. |
| I4 | Partial | [E1, E3] <!-- cite I4-advisory: evidence OBS-003 #06971dd2ed78 — Native checked-update verification and candidate witness behavior. -->native advisory/veto/repair and coherent candidate witnesses<!-- /cite I4-advisory -->; [E16] persisted source observations and advisory findings tied to ref/head and evaluated generation, unknown when mismatched. General maintained findings freshness across arbitrary changes remains open. |
| I5 | Partial | [E12] <!-- cite I5-rebuild: evidence ci:49498724018/152383394036 — Verified full native reconstruction and replay, not generic derived-state maintenance (CI markers: STORAGE_MAINTENANCE_OK, IMPORT_FLUSH_CADENCE_OK). -->exact native rebuild/readback and replay<!-- /cite I5-rebuild -->; [E15] <!-- cite I5-cadence: evidence ci:49646762823/152908242690 — 98 events with identical inquiry result in separate records (CI markers: WORKFLOW_OBSERVABILITY_OK, TELEMETRY_PARTITION_OK). -->cadence inquiry reconstructed from separate migrated and independently ingested records<!-- /cite I5-cadence -->; [E16] missing or mismatched observations fail closed. Bounded reconstruction/freshness evidence, not general derived-state rebuilding or skipped-event/crash recovery. |
| S1 | Partial | [E2] <!-- cite S1-floor: evidence OBS-002 #a55e1e42cc68 — Native substrate benchmark at the synthetic scale floor. -->100K synthetic logical graph elements passed<!-- /cite S1-floor -->; [E11, E12] real corpus with 456,469 current triples and 913,602 total quads. RDF counts are not logical graph-element counts. 1M/10M mixed workloads unverified; no manual scale dispatch found at inspection. |
| S2 | Partial | [E11, E12] <!-- cite S2-storage: evidence ci:49498724018/152383394036, evidence ci:49498331526/152382048328 — Actual maintenance and cadence run (CI markers: STORAGE_MAINTENANCE_OK, IMPORT_FLUSH_CADENCE_OK); Pinned real-corpus import and held-query run (CI markers: MIGRATION_REHEARSAL_OK). -->measured real corpus query, import, exact storage rebuild and flush cadence, including 200 revisions<!-- /cite S2-storage -->; footprint amplification characterized. Representative skew, contention, concurrent access, strict candidate workload and long-running history remain unmeasured. |
| M1 | Met (scoped) | Kernel material/selection/composition/occurrence provenance [E1, E4]; [E16] external pinned slices and conservative correspondence demonstrated without copying source bytes. SDK whole-body correction still lacks character-level unchanged provenance; external addresses are adapter-specific. |
| G1 | Met (scoped) | Independent/parallel/meta assertions and retirement tests [E1, E4]. |
| B1 | Met (scoped) | <!-- cite B1-boundary: governed-by ADR-001 #d97371c9c699, governed-by ADR-002 #5a59efc7403d, governed-by ADR-003 #ecdb6a1add88 — Oxigraph decision; Native material authority; Pilot SDK here without inheriting the old experimental implementation. -->Kernel only PyOxigraph, optional SDK, separate Git adapter; no inherited custom journal or separate material authority.<!-- /cite B1-boundary --> Preserve during future work. |
| K1 | Met (scoped) | Kernel stable identity, committed SPARQL, exact net deltas and subject-local history [E1, E4]. Historical arbitrary SPARQL not supported. |
| K2 | Partial | [E4, E5] kernel provenance and context captures; [E15] migrated fragment-backed selections; [E16] external pins and exact code-to-rationale selections. Real project correction using composition-level provenance remains needed. |
| K3 | Partial | Native candidate checks and fail-closed capability verified [E1, E3]; broader crash/ambiguous native acknowledgement recovery evidence needed. |
| K4 | Partial | Configured retire/replace/body/field transitions tested [E4]; integrated real correction/challenge lifecycle exercise incomplete. |
| C1 | Partial | [E5, E6, E13, E14] real config projections, native additive amendments, scheme/standing and view evolution; [E15, E16] separate telemetry, sensor and attribution profiles exercised with existing runtime. Broader legacy validation, usable profile authoring and work coordination remain open. |
| C2 | Partial | [E5, E6, E13, E14] briefs, source capture, discoverable CLI and actual project contribution cycles. [E16] exact external source/rationale inspection through adapter. Unfamiliar independent collaborator exercise outstanding. |
| C3 | Partial | [E6, E7, E13, E14] <!-- cite C3-reconciliation: evidence OBS-007 #dda112c67080, evidence OBS-008 #8fbe273706c2, executed-by contribution:5ba28774-cdb0-4cf9-b6bd-f88d7a84df41 #b0d3f5b7d6df, executed-by contribution:e93f52bc-7dc1-4e6d-a58b-9ae6f43c2d17 #bfe7594c0ebf — Live additive reconciliation; Live opt-in create across an additive view extension; Published additive profile amendment; Actual define-concept action preserving the authored Standing intent. -->live additive amendments/use, disjoint reconciliation and opt-in create across additive profile<!-- /cite C3-reconciliation -->; [E17] deterministic label migration tested. General nonadditive migration, dependent checks/views and real migration acceptance remain open. |
| C4 | Partial | [E6, E8, E13, E14] actual serialized publications and independently authored intents surviving intervening changes; local retry/dependency fixtures. Actual two-independent-collaborator protected workflow with correction/conflict and third replica still needed. |
| P1 | Partial | Identified pinned fork and verified installed Linux wheel [E1, E9]; supported distribution/upgrade/recovery and selected platform matrix not settled. |
| P2 | Partial | One installed SDK without legacy runtime [E9]; older experiment wrappers/docs and complete migration scope need review. |
| U1 | Partial | [E5, E6, E13, E14] live grammar and scheme/standing evolution; [E15, E16] project-local temporal/federated and sensor inquiry without kernel changes. Broader role/work coordination and cross-project maintainer use remain open. |
| U2 | Partial | [E5, E6] exact captured output/sources and historical profile; current capture comparison exists. [E16] immutable external selections and conservative freshness, [E15] reproducible telemetry view. General maintained view freshness and task selection remain open. |
| U3 | Partial | [E3, E5, E11, E12] pinned authored migration, exact source digests and held/pattern/support parity, storage reconstruction; [E15] bounded selective interchange and pinned remotes. Full effective semantics, remote/alias/history migration, legacy workflows and controlled cutover remain open. Do not replace source repos. |
| A1 | Partial | [E8, E13, E14] stable predicted IDs, live publication of observe-auto/propose-auto and stable Standing intent identity; [E17] bounded relabeling tested. Full two-author code-free exercise including future-identity references remains open. |
| A2 | Partial | [E8, E13, E14] dependency/guard and stale review fixtures, <!-- cite A2-authored: evidence OBS-007 #dda112c67080, evidence OBS-008 #8fbe273706c2, executed-by contribution:5ba28774-cdb0-4cf9-b6bd-f88d7a84df41 #b0d3f5b7d6df, executed-by contribution:e93f52bc-7dc1-4e6d-a58b-9ae6f43c2d17 #bfe7594c0ebf — Original additive contribution preserved; Original create contribution preserved; Actual G19 amendment publication; Actual G26 create receipt. -->live additive reconciliation and opt-in unchanged create across additive profile preserving original bytes and authored/integration descriptors<!-- /cite A2-authored -->. Broader semantic compatibility, multi-operation intents and independent collaborator conflict exercise remain open. |
| A3 | Partial | [E8, E10, E13, E14] exact target/review, fresh content-bound attestation and live replay. Main unprotected and no repository rulesets at inspection; authenticated authorization and bypass/remote serialization enforcement not established. |
| A4 | Partial | [E8, E13, E14] local retry/receipt recovery, live exact transition replay; [E12] trusted full native rebuild, not intrinsic archive continuity. Independent checkpoint/history auditing (#25 unmerged), crash/remote retry and competing fork tests needed. |

The principal gaps are now narrower than absence of mechanisms. Native query
performance, exact storage reconstruction, bounded profile reconciliation,
external material and explicit dependency invalidation, and pinned cross-record
interchange have positive evidence. General declarative incrementality (I1–I5),
representative collaborative scale (S1–S2), and enforceable authority plus
an independent small-team workflow (C4/A1–A4) are still acceptance gaps.
Do not conflate a demonstrated adapter capability with an installed SDK contract,
or turn a missing generalized interface into a claim that the mechanism does
not exist. I3 remains Open for automatic author-independent dependency handling;
I5 is Partial because bounded reconstruction and freshness now have evidence.

## Evidence index

Links are to particular prior runs/PRs, not a claim that the full suite
was rerun at the inspected documentation commit. Repeat the affected
tests when implementation changes.

| Ref | Evidence | Scope |
| --- | --- | --- |
| E1 | [Native checked-update build](https://github.com/dmarx/oxigraph/actions/runs/49411438785), [#9](https://github.com/dmarx/simple-substrate/pull/9), [architecture](architecture.md), kernel tests | Actual native candidate checking, atomic veto, stock capability guard; trusted local API, no general incrementality. |
| E2 | [100K benchmark](https://github.com/dmarx/simple-substrate/actions/runs/49415210707), [report](../reports/implementation-scale.md) | 50K objects + 50K assertions, 100 composed docs; 11.226s graph load, 461.332ms full vs 0.449ms bounded query, 91.073ms discovery, 0.943ms mutation, 172072876 disk bytes. Synthetic stock one-writer, not localized strict-validation cost. |
| E3 | [Corpus pilot](https://github.com/dmarx/simple-substrate/actions/runs/49416443519), [scope](../experiments/luria_sdk/README.md) | Pinned 14,096 documents, 45,389 semantic held edges, 13 clingo witness comparisons, retained text hashes and strict/advisory/repair mutation. Scoped projection, not lossless import or full semantic equivalence. |
| E4 | [Lifecycle CI](https://github.com/dmarx/simple-substrate/actions/runs/49428234946), [#15](https://github.com/dmarx/simple-substrate/pull/15), kernel tests | Generic relation/body retirement and correction, historical references and profile operations, fixture tests. |
| E5 | [Configurable surface CI](https://github.com/dmarx/simple-substrate/actions/runs/49421404834), [portable CI](https://github.com/dmarx/simple-substrate/actions/runs/49422596445), [scope](../experiments/luria_sdk/surface/README.md) | Three real schema projections, small synthetic interactions, views/captures and exact-base replay. |
| E6 | [#23](https://github.com/dmarx/simple-substrate/pull/23), [#24](https://github.com/dmarx/simple-substrate/pull/24), [#20](https://github.com/dmarx/simple-substrate/pull/20), [#21](https://github.com/dmarx/simple-substrate/pull/21) | Actual accepted project generations 14–17; PROP-003, OBS-005 and evaluation-evidence relation. Earlier stacked merge-order failure required reconciliation; not proof of robust parallel collaboration. |
| E7 | [#22](https://github.com/dmarx/simple-substrate/pull/22), [schema revision](schema-revision.md) | Tested bounded vocabulary rename and actual evaluation view; not general schema migration. |
| E8 | [#28 CI](https://github.com/dmarx/simple-substrate/actions/runs/49474876935), [#29 CI](https://github.com/dmarx/simple-substrate/actions/runs/49476582984) | Concurrent-intent fixture, stable ID/labels, explicit dependency, stale guard and actual local Git ref transactions/recovery on disposable repos. |
| E9 | [Installed SDK CI](https://github.com/dmarx/simple-substrate/actions/runs/49430898424), [SDK](sdk.md) | Fresh installed CLI, stock and patched Linux arms, no legacy runtime required. |
| E10 | [#30 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477321378), [#31 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477485318), [main inbox](https://github.com/dmarx/simple-substrate/actions/runs/49478292373) | Actual submitted/reviewed label allocation amendment, candidate G18 only at that historical run, main authoritative review artifacts and exact Git target checking. Later publication at G19 is E13. |
| E11 | [Nucleation migration plan](nucleation-migration.md), [full parity run 49493243310](https://github.com/dmarx/simple-substrate/actions/runs/49493243310), [assertion-first run 49498331526](https://github.com/dmarx/simple-substrate/actions/runs/49498331526) | Pinned real corpus: 14,096 entries, 93,954,778 exact source bytes, 18,210 aliases, 26,327 authored occurrences. Job 152382048328 reports 45,389 held relationships, 46,887 supports and 13/13 pattern sets with zero missing/extra held or support results. Held-query time 1,149.55s to 1.974s (~582x across two CI runs); patterns 36.29s in later run. No persisted derived graph. Not full lint/chain/effective-field parity, a controlled performance distribution, or incremental validation. |
| E12 | [Storage report](../experiments/nucleation-storage/README.md), [49496897916](https://github.com/dmarx/simple-substrate/actions/runs/49496897916), [maintenance and import cadence 49498724018](https://github.com/dmarx/simple-substrate/actions/runs/49498724018) | Full 913,602 quads preserved; ~820 MB original (89.6% WAL), ~344 MB optimized copy, ~207 MB verified full bulk rebuild (~74.7% reduction). Native G111, commit descriptors/deltas, sampled material, exact membership, 200 deterministic revisions and reopen verified. Replaying 111 original updates with flush every five commits reduced sampled pre-terminal peak from ~820 MB to ~471 MB, 19.84s vs 20.41s arm elapsed in job 152383394036 (not end-to-end import or crash recovery). No record/history format change, automatic maintenance policy or authority transfer. |
| E13 | [#40](https://github.com/dmarx/simple-substrate/pull/40), [#41](https://github.com/dmarx/simple-substrate/pull/41), [#42](https://github.com/dmarx/simple-substrate/pull/42), [OBS-007](../project-record/baseline/CONTEXT.md), [reconciliation contract](profile-reconciliation.md) | Live G17-authored independent profile amendments published G18 and G19; original label amendment bytes preserved, intervening CONCEPT scheme retained, nine checks and +2/-2 reviewed triples for G19; fresh authorization and [post-merge CI](https://github.com/dmarx/simple-substrate/actions/runs/49592124599). Not arbitrary semantic merge or authenticated parallel authorship. |
| E14 | [#52](https://github.com/dmarx/simple-substrate/pull/52), [#53](https://github.com/dmarx/simple-substrate/pull/53), [#54](https://github.com/dmarx/simple-substrate/pull/54), [G25 review](https://github.com/dmarx/simple-substrate/actions/runs/49620487158), [G26 verification](https://github.com/dmarx/simple-substrate/actions/runs/49622893026), [#64](https://github.com/dmarx/simple-substrate/pull/64) | Live G24–G26 opted-in create across unrelated additive view/template; Standing UUID and label retained, original blob unchanged, nine native checks, +20/-0, changed exact delta freshly authorized. <!-- cite E14-link: evidence OBS-008 #8fbe273706c2, executed-by contribution:464db9e1-aac6-4dda-a1b5-2767cfc43f87 #f3e95b74297d — Published observation of the live reconciliation; The archived record-evaluation-evidence action relates PROP-004 and OBS-008. -->OBS-008 published G27 and evaluation-evidence linked G28.<!-- /cite E14-link --> <!-- cite E14-standing: standing-of PROP-004 #bdb5cab2bbf9, interpreted-by CON-003 #466fa06303bb — Publication and evidence do not confer adoption. Historical: the standing at E14 (G28); PROP-004 was adopted later, and the evidence row is not rewritten; The published Standing concept distinguishes publication, adoption, evidence and scheme-dependent standing. -->PROP-004 remains Proposed.<!-- /cite E14-standing --> One author with serialized owner authorization; refusal fixtures distinct from live evidence. |
| E15 | [Temporal observability](../experiments/workflow-observability/README.md), [federation](../experiments/workflow-observability/FEDERATION.md), [#57](https://github.com/dmarx/simple-substrate/pull/57), [#58](https://github.com/dmarx/simple-substrate/pull/58), [run 49646762823](https://github.com/dmarx/simple-substrate/actions/runs/49646762823) | Job 152908242690 reports WORKFLOW_OBSERVABILITY_OK and TELEMETRY_PARTITION_OK: 98 events, 1,610s cadence reproduced through selective export/import and independent ingestion. Exact selected triples/identity/fragment material, source provenance, idempotent retry and offline pinned remote with wrong record/content/snapshot refusal. Crossing assertions and unsupported material fail rather than silently truncate; no general cross-record queries, authority transfer, live collector or automatic admission. |
| E16 | [Git sensor](../experiments/git-file-sensor/README.md), [attribution](../experiments/git-file-sensor/ATTRIBUTION.md), [#61](https://github.com/dmarx/simple-substrate/pull/61)–[#63](https://github.com/dmarx/simple-substrate/pull/63), [run 49664236418](https://github.com/dmarx/simple-substrate/actions/runs/49664236418) | Job 152970820812 reports GIT_FILE_SENSOR_OK, GIT_SELECTION_CORRESPONDENCE_OK and <!-- cite E16-attribution: evidence ci:49664236418/152970820812 — Actual CI marker; disposable attribution is not native publication (CI markers: CODE_RATIONALE_ATTRIBUTION_OK). -->CODE_RATIONALE_ATTRIBUTION_OK (six selections, two rationale links, nine checks on disposable record)<!-- /cite E16-attribution -->. Metadata-only exact historical Git pin, scoped endpoint correspondence, reverse transitive live reliance witnesses, conservative changed/missing/divergent/ambiguous/stale findings, cycle and retired-edge handling. Historical motivation distinct from current reliance. No automatic collector, intermediate-event coverage, arbitrary query dependency inference, generic material datatype or primary-record write authority. Attribution rehearsal is not publication; rationale submissions still pending at G28. |
| E17 | [#56](https://github.com/dmarx/simple-substrate/pull/56), [scheme and standing](scheme-standing.md), [schema revision](schema-revision.md), [label regression](../scripts/test_label_reallocation.py) | Bounded deterministic reallocation of display labels using native creation generation and UUID; explicit retirement of legacy actions supported, historical labels recoverable. Implementation and disposable tests, not a published relabel migration at G28. |

## Next acceptance exercises (not feature checklists)

Build on the demonstrated slices rather than repeat them as if absent.
Keep the requirement IDs and end-state acceptance conditions unchanged.

### E2E-1: actual small-team workflow (K/C/U/A/P)

Use two independent collaborators and the current project plus a second
different profile. Start from documented install and discoverable
briefs. Inspect material; create observations, cite a future identity,
challenge and correct existing knowledge, propose a new grammar
distinction and use it. Submit independent intents in reverse dependency
order. Authorize current reviews and integrate on protected main.
Exercise a safe rebase, conflicting correction, failed policy, stale
authorization and retry. Restore a third replica and compare exact
snapshot, history and prior captured sources/output. Preserve
authorship state and prior labels; no raw RDF repair or SDK edit for
ordinary project-specific work. Record what required maintainer
intervention. The G17–G19 and G24–G26 live reconciliations [E13, E14] are positive
partial evidence; extend them to independent collaborators and remaining
failure and recovery cases rather than repeat only the successful serial path.

### E2E-2: sound, declarative incremental inquiry (Q/I)

Use the existing Git sensor's explicit-reliance witnesses and native full
candidate evaluation as bounded starting points; distinguish recomputation
of a closure from general incremental maintenance. Select representative
project-defined queries/constraints: positive
and negative dependencies, reachability, joins, aggregates, multiple
witnesses, domain membership, view material and profile changes.
Specify independently evaluated expected results and mutation sequences.
Compare full candidate/reference evaluation with maintained results
at every state. Include insertion, deletion/retirement, invalidation
caused by absence, dynamic root set, high-degree hub, skipped event,
restore and rebuild. Record stale/unknown vs fresh results separately.
Demonstrate author doesn't supply invalidation code. Measure how often
fallback occurs and why. No unexplained result differences; unsafe
dependency coverage must never appear valid. Performance improvement
does not excuse an incorrect witness.

### E2E-3: growth and deployment (S/I/P)

Build on real-corpus query and storage measurements [E11, E12], preserving
logical-element versus RDF-count distinctions. Run existing 1M benchmark
arm, then matched workloads at 100K and 1M
with real/skewed degrees, material, history, representative constraint
sets, concurrent readers/writer and publication/rebase cost. 10M is
an exploratory run after resource measurements. Specify hardware,
version, data counts (logical vs RDF), cold/warm, batch sizes, repeated
samples, throughput, latency distributions, peak RSS, disk, failures
and correctness comparisons. Separate discovery/invalidation cost from
query evaluation; report whole operation totals. Establish explicit
budgets/SLOs and supported writer/access model with owner review.
A bounded fast query is not a localized transaction result; an
unbounded global dependency need not meet a local-edit budget.

### E2E-4: record integrity and authority (K/A)

Extend existing exact transition and local retry checks [E8, E13, E14];
verified storage reconstruction [E12] is not an intrinsic history audit.
Verify intrinsic native/archive/checkpoint continuity independently of
Git transport and verify each authorized successor from actual
authoritative head. Tamper with archive, change review or submission,
omit an earlier accepted contribution, use competing valid state, target
wrong branch, attempt bypass and interrupt publication. Confirm failure
or idempotent receipt recovery with no lost authorized changes.
Repository protection and trusted verification boundary are prerequisites
for an enforced Git deployment, not guarantees supplied by a local
Git ref operation. Test on a disposable remote before asserting support.

## PR and release evaluation checklist

For each nontrivial implementation PR, include:

1. Requirement IDs and the user-visible gap being addressed.
2. Before/after behavior, scope and acceptance experiment, including
   failure cases and independent correctness oracle where applicable.
3. Evidence links, pinned inputs and observed results; identify
   implementation, fixture, corpus, actual-use and deployment evidence.
4. Status change in this ledger if justified, and remaining missing
   evidence. Unchanged status is fine when a prerequisite lands.
5. Compatibility, authority, history, resource and boundary implications.
   Do not silently weaken a requirement. Changes to the end-state spec
   need explicit review; priorities can evolve in the roadmap.

A release/major milestone needs a scoped requirements assessment, not
merely green CI. Clearly label any waivers, unsupported capabilities
and deferred work. The full-check pilot fallback requires explicit
scope and measured cost; it does not close I1–I3/I5. Keep the native
record's requirements proposal and its standing distinct from this
engineering ledger.
