# Acceptance and implementation gaps

This ledger answers **how do we know the system is getting closer to
the intended end state?** Read [product vision and requirements](requirements.md)
first. The [roadmap](roadmap.md) orders work; this ledger is not the
roadmap and does not confuse priority with completeness.

Inspected main: [fd735307f97eb8f7189342b8505c1af4c365ab0c](https://github.com/dmarx/simple-substrate/tree/fd735307f97eb8f7189342b8505c1af4c365ab0c).
The native published record is generation 17, with 11 entries; PROP-003
remains Proposed. This is an engineering assessment for review, not
a native approval or automated validation result.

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
| Q1 | Partial | Native SPARQL, profile-authored queries and checks; user authoring experience and SHACL choice still untested against broader representative constraints. |
| Q2 | Partial | [E3] 13 exact witness patterns on real Nucleation; full traversal/negation/aggregation, multi-witness and evolving-schema inquiry suite still needed. |
| Q3 | Met (scoped) | Native Oxigraph storage/query, no custom query evaluator; [E1, E3]. Retain as architecture evolves. |
| I1 | Partial | [E2] bounded lookup and discovery benchmark; candidate checks, publication and rebase currently full evaluation/scans. Need end-to-end localized validation/realization with measured locality. |
| I2 | Partial | [E3] scoped mutation/fresh clingo comparison and earlier probes; no general maintained incremental results or adversarial differential suite. |
| I3 | Open | No generic automatic sound dependency/invalidation mechanism. Full native checks are safe fallback, not evidence for locality without author-maintained invalidation. |
| I4 | Partial | [E1, E3] native advisory/veto/repair and coherent candidate witnesses. No maintained advisory finding store with explicit freshness through subsequent changes. |
| I5 | Open | History and captures exist; no general reconstructible derived-state contract, skipped-event detection or rebuild parity. |
| S1 | Partial | [E2] 100K synthetic one-writer arm passed; 1M and 10M not established, mixed candidate workload unmeasured. |
| S2 | Partial | [E2, E3] history/storage, material and imports measured in bounded runs; skewed degree, concurrent access, contention and comparative overhead missing. |
| M1 | Met (scoped) | Kernel material/selection/composition/occurrence provenance tests [E1, E4]; SDK real whole-body correction does not preserve character-level unchanged provenance. |
| G1 | Met (scoped) | Independent/parallel/meta assertions and retirement tests [E1, E4]. |
| B1 | Met (scoped) | Kernel only PyOxigraph, optional SDK, separate Git adapter; no inherited custom journal or separate material authority. Preserve during future work. |
| K1 | Met (scoped) | Kernel stable identity, committed SPARQL, exact net deltas and subject-local history [E1, E4]. Historical arbitrary SPARQL not supported. |
| K2 | Partial | Kernel provenance and native context captures tested [E4, E5]; real project correction using composition-level provenance still needed. |
| K3 | Partial | Native candidate checks and fail-closed capability verified [E1, E3]; broader crash/ambiguous native acknowledgement recovery evidence needed. |
| K4 | Partial | Configured retire/replace/body/field transitions tested [E4]; integrated real correction/challenge lifecycle exercise incomplete. |
| C1 | Partial | Three real config projections and synthetic actions/views [E5], actual additive change [E6]; action-local subset, not full configurable legacy validation, policy evolution or coordination. |
| C2 | Partial | Briefs, source capture, discoverable CLI and actual native project record [E5, E6]; unfamiliar collaborator end-to-end usability exercise outstanding. |
| C3 | Partial | Actual additive evaluation-evidence distinction and use integrated, bounded term rename tested [E6, E7]; broader migration and dependent view/check handling remain open. |
| C4 | Partial | Actual serial Git publications [E6], parallel/dependency/retry fixture tests [E8]; independent real concurrent-authoring lifecycle with guarded publication not completed. |
| P1 | Partial | Identified pinned fork and verified installed Linux wheel [E1, E9]; supported distribution/upgrade/recovery and selected platform matrix not settled. |
| P2 | Partial | One installed SDK without legacy runtime [E9]; older experiment wrappers/docs and complete migration scope need review. |
| U1 | Partial | [E5, E6] local profiles and actual grammar amendment; work-coordination/role/policy evolution exercised only in limited forms. |
| U2 | Partial | [E5, E6] exact captured output/sources and historical profile; current capture comparison exists, general derived view freshness and task selection not established. |
| U3 | Partial | [E3, E5] scoped read-only corpus import/config normalization; lossless semantics, external references, aliases/history, migration strategy not established. Do not replace source repos. |
| A1 | Partial | Stable predicted IDs and label allocation tested [E8]. Real project amendment submitted and reviewed [E10], not published; real concurrent code-free collaboration pending. |
| A2 | Partial | [E8] single-action same-profile opt-in rebase, explicit guards/dependencies and review differences; broader semantic compatibility, batch intents and actual collaboration missing. |
| A3 | Partial | [E8, E10] exact target/review and guarded staging, caller attestation. Main unprotected; authenticated authorization and bypass/remote serialization enforcement not verified. |
| A4 | Partial | [E8] local Git retry and receipt recovery, transition replay. Intrinsic continuity/checkpoint validation (#25 unmerged), crash/remote retry and competing fork tests needed. |

The largest missing pieces are not missing convenience commands.
They are the intended sound incremental computation model (I1–I5),
proof of collaborative scale (S1–S2), and enforceable authority plus
a real concurrent workflow (C4/A1–A4). We should not infer readiness
from the large number of merged implementation PRs.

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
| E10 | [#30 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477321378), [#31 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477485318), [main inbox](https://github.com/dmarx/simple-substrate/actions/runs/49478292373) | Actual submitted/reviewed label allocation amendment, candidate G18 only, main authoritative review artifacts and exact Git target checking. |

## Next acceptance exercises (not feature checklists)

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
intervention. A fixture is preparation, not this acceptance run.

### E2E-2: sound, declarative incremental inquiry (Q/I)

Select representative project-defined queries/constraints: positive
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

Run existing 1M benchmark arm, then matched workloads at 100K and 1M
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
