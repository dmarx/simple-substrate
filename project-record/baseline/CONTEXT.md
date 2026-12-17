# Project context

Generation 117. Derived views, not an independent authority. Historical captures are listed separately in index.json.

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Governing decisions, policies and adopted commitments (not assessments of fulfillment)

Use Oxigraph as the authoritative embedded graph store. The owner selected Oxigraph after the standalone comparison. This records the owner's direction, not a claim that all performance or concurrency requirements are already met.

Reference: 49dc4aa6-4fe1-4cd7-b4f2-16b178010369

Set aside the standalone FancyDoc experiment. Implement immediate attributed material needs inside Simple Substrate; consider extraction later when useful. Do not depend on the experimental FancyDoc package.

Reference: e95e30e1-9e6b-4bb3-b6e4-493f7b37cc8e

Develop the initial opt-in Luria SDK pilot in Simple Substrate, informed by how the earlier native record was used. Do not change the shipping Markdown record or bring the old experimental engine back as a dependency.

Reference: 44f82a12-747c-458a-b47f-8f424c622937

# Publish the repository README from grounded native sections

## Context

The README drifted from the code and the record (see the linked observations), as other
hand-maintained orientation documents had. The owner asked for the README to live on the
substrate and be published by the Luria SDK, decomposed into units tied to the knowledge that
justifies them. DEC-001 (Proposed) already generates STATE.md and ROADMAP.md as publication
projections.

## Proposed decision

1. A project-local SECTION scheme holds published text as units with a document name, a
   four-digit position, a source address, an optional verification note and typed `grounds`
   links to the decisions, concepts, requirements, observations and other entries the text
   relies on. Sections are Current or Retired; lifecycle actions add, revise, move, retire,
   restore, ground and unground them.
2. The `readme` view renders Current README sections in position order. Each section ends with
   its label and its grounds with their current standing; a ground that is Withdrawn or
   Superseded is flagged in the rendered page itself.
3. Publication configuration renders README.md from that view and mirrors it to the repository
   root. Publication verification refuses any pull request whose root README.md differs from the
   verified projection, so the README changes only through a native filing (or a projection
   refresh), and `scripts/refresh_projections.py` writes the mirror.
4. tests/test_readme.py runs the README's Python examples in order and resolves its relative
   links, so text that is correctly published but no longer true of the code fails CI.

## Alternatives considered

- A CI check that compares a hand-written README with fragments: keeps two copies of the text.
- Generating only a "current state" README block: leaves most claims unexamined.
- One native entry for the whole README: one ground list for every claim, and any edit
  revises everything.
- A blocking native check on stale grounds: profile checks cannot be added by an additive
  amendment, and blocking a withdrawal on documentation is a separate policy question; the
  rendered flag and review make the dependency visible instead.

## Consequences and limits

The README states its native generation and changes on every publication. Relative links are
written for the repository root, so they do not resolve in the baseline copy. Grounding is a
claim of reliance, not of verification: a section can cite an Active decision and still be
wrong, which is why concrete claims also have an automated check. Standing of this decision is
Proposed.
Reference: fde6422b-0372-5f9a-be2f-06a72cba2991

# MVP acceptance and requirements

Standing: proposed scope and acceptance criteria, for owner review. Direction
to consolidate and dogfood was given by the owner; the detailed gates below
are proposed, not a claim of completed validation.

## Immediate MVP gates

- K1: Stable object and independently addressable assertion identity; parallel
  and meta-assertions; coherent current native SPARQL and exact history.
- K2: Attributed fragments, native composition and exact pinned selections;
  revision/correction retains earlier material and captures.
- K3: Coherent graph/material/history commits, candidate SPARQL, advisory
  findings and explicit veto; missing capability fails closed.
- K4: Correct/withdraw existing relations, revise current body, and change
  project-defined standing without destroying earlier assertions.
- C1: A project defines schemes, fields, vocabularies, actions, views and
  checks; no hardcoded knowledge ontology in the shared runtime.
- C2: An agent can discover actions, orient using a role/task brief, inspect
  sources and contribute without raw RDF writes.
- C3: A reviewed portable contribution can amend the grammar and use the new
  distinction atomically; stale or invalid candidates cannot publish.
- C4: Two independent checkouts can exchange a contribution via Git, review,
  integrate and recover prior material and profile. Actual human/agent Git
  exercise still outstanding.
- P1: A reproducibly identified, installable checked-update binding and
  supported SDK entry point. Linux CI build verified; cross-platform
  packaging and installation still open.
- P2: Consolidate pilots into one supported API/CLI, with source migration
  scope explicit. Current profiles are experiments, not production defaults.

## Retained technical requirements

Q1–Q3: Standard query/constraint authoring, actual inquiry patterns,
reuse established execution infrastructure. SPARQL is adopted; SHACL
remains an investigation. No bespoke query DSL.

I1–I5: Localized validation, equivalence to fresh evaluation including
negative/deleted/domain-changing facts, no manual invalidation contract
for authors, coherent advisory/enforced findings, reconstructible and
explicitly fresh derived state. Full native candidate checks are a
proposed small-team MVP fallback, not satisfaction of I1–I3 or I5.

S1–S2: 100K floor, 1M collaborative and 10M exploratory workload,
degree distribution, concurrent contention, history and memory/storage
costs. 100K synthetic single-writer benchmark completed; larger scale and
multi-process evidence remain open.

B1: Separate storage, query, material, computation and domain semantics.
No resurrected custom journal, general query engine or standalone
FancyDoc dependency.

## End-to-end acceptance

Two collaborators orient using a project brief, investigate, contribute,
correct existing knowledge, introduce and review a needed schema
distinction, integrate through Git, then restore a consistent replica
and recover old captured context. Repeat without editing SDK code for
ordinary project-specific operations. Explicitly review nonadditive
schema change, packaging and missing lifecycle operations before calling
the SDK a general MVP.

Evidence: https://github.com/dmarx/simple-substrate/blob/experiment/graph-validation/docs/direction.md
https://github.com/dmarx/simple-substrate/actions/runs/49415210707
https://github.com/dmarx/simple-substrate/actions/runs/49416443519
https://github.com/dmarx/simple-substrate/actions/runs/49421404834
https://github.com/dmarx/simple-substrate/actions/runs/49422596445


Reference: 4852c4d5-15e7-505f-9022-9d5a7094b48e

# Next bounded reconciliation slice

Real G17–G19 reconciliation establishes additive amendment composition but format-3 action intents still reject every changed profile digest. A harmless unrelated schema addition can stale an otherwise independent authored create. Extend the contract for explicitly opted-in creates only: verify the exact historical descriptor and profile, ensure the intervening profile is additive, ensure the authored action and complete source and referenced target schemes are identical, retain dependency and guard checks, and re-evaluate against the current integration base. Preserve the immutable authored envelope and stable allocation namespace. Record the grammar compatibility account and bind fresh authorization.

Keep original opt-in same-profile semantics unchanged for older intents. Do not infer compatibility for nonadditive migrations, changed checks, existing-entry edits or arbitrary semantic equivalence. Use a disposable real-input fixture to exercise both success and refusal, and an actual reviewed contribution sequence before claiming collaborative acceptance.

This is a Proposed scope and acceptance gate, not endorsement of PROP-003 or permission to bypass policy.
Reference: dd4f813c-311c-5a37-837d-3c50d94dbd03

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Observations (not instructions)

The standalone Oxigraph experiment completed the 100K graph workload with zero mismatches. The set-oriented SPARQL MINUS formulation avoided the correlated negation timeout. These are synthetic workload results, not a general database ranking.

Reference: a0d96c40-5079-4010-8933-09720c662459

The public API benchmark loaded 100,000 graph elements in 11.23 seconds, with zero mismatches. Median full query 461.33 ms, bounded local query 0.45 ms, affected-subject discovery 91.07 ms, committed mutation 0.94 ms. Physical size 172 MB including history. Single writer, synthetic topology, stock wheel.

Reference: 984da414-d3f9-476f-9521-4368748ef93e

The patched Oxigraph wheel passed 3 new tests, 41 existing store tests and 17 substrate tests on Linux Python 3.13. One stock-only test was skipped. Native persistent and memory transaction probes agreed with the nine reference query results. This does not establish cross-platform distribution or production concurrency.

Reference: d59c6c20-fd93-4ad2-92bf-6253a4a986bf

The earlier experimental native record was used to file proposals, inspect evidence and reliance, select governing context, capture material and explicitly review changes. Treat this as usage evidence, not an inherited architecture or governing commitment.

Reference: d203babe-980c-4575-923d-7da3bce8adc4

The generation-14 project publication was independently restored and checked in CI 49434246064. PR #18 submitted PROP-003, obtained 9/9 native policy checks with 32 added and zero removed statements, and generated generation 15 from the actual inspected Git base. CI 49435071704 independently reproduced the committed candidate publication, including its receipt, and verified the earlier governing context and historical capture. PRs #17 and #18 were merged into their respective stacked bases. The accepted record is generation 15 on implementation/project-publication, with 10 entries (3 Active decisions, 4 observations, 3 Proposed decisions). PROP-003 remains Proposed. This demonstrates one real Git-mediated contribution cycle; it does not demonstrate concurrent merging, general schema migration, production deployment or all MVP requirements. Main had not yet incorporated the full stacked implementation at the time of observation.
Reference: 37530ed8-cc96-53af-b6ba-eea1993757a4

# Fixture declaration collision during G19 publication

The initial [PR #42 publication check](https://github.com/dmarx/simple-substrate/actions/runs/49591079915) successfully replayed the native transition and passed reusable publication tests. The concurrent-intent regression then failed in scripts/test_concurrent_intents.py:31 when review_amendment rejected `ValueError: existing actions changed`.

The fixture had copied the actual checked-out profile and unconditionally installed a test action named observe-auto. G19 legitimately introduced a production action under that name; the fixture's declaration differed (including its missing label). The fixture accidentally attempted to replace an existing declaration. Native rejection was correct; the failure was not evidence of a bad reconciliation.

[Repair 8126117](https://github.com/dmarx/simple-substrate/commit/812611783326b6ec10e40ce00592a4a997d256d4) modified only the test: start with test-fixture-observe-auto, append -fixture while occupied, use the allocated name in intents, and assert every pre-existing action is unchanged. The exact reviewed native snapshot, archive, receipt and authorization were unaffected. [Rerun 49591755108](https://github.com/dmarx/simple-substrate/actions/runs/49591755108) passed all publication regressions and #42 merged.

The evidence distinguishes the failure mechanism (a fixture assumed a free name in a changing grammar) from the resulting convention (separately documented and linked). No random suffix was used in this actual fix. Tests against the live profile are useful but incidental fixture declarations must not overwrite it.
Reference: 984495ab-e801-5e31-8c65-d6f6941ebb3b

# Live additive profile reconciliation

The label amendment and CONCEPT/Material amendment were authored independently against native G17. [PR #40](https://github.com/dmarx/simple-substrate/pull/40) added bounded additive reconciliation; [CI 49504372596](https://github.com/dmarx/simple-substrate/actions/runs/49504372596) passed the two-order real-input rehearsal. [PR #41](https://github.com/dmarx/simple-substrate/pull/41) published Material at G18. The [authoritative inbox review](https://github.com/dmarx/simple-substrate/actions/runs/49590138271) recovered the original profile, retained the intervening CONCEPT scheme, actions, view and template, and added only observe-auto and propose-auto. All nine policy checks passed; reviewed net delta +2/-2 triples. [PR #42](https://github.com/dmarx/simple-substrate/pull/42) archived the exact original label submission blob b6f3288729eadfc1892c55ffe6b9aff47de7f8b0 and published G19 after fresh authorization and replay.

The authoritative G19 descriptor at [79bf5f0](https://github.com/dmarx/simple-substrate/commit/79bf5f05bccd83af9dcd2175290ae2f1aa99415e) has profile digest 2cc679bbf8a9075d7e36c661b5d82f46292a7d4f00621f67f1d911109b7e029e and snapshot SHA-256 bb0ddb409a54eb5c9b7d7709b7c6dda1146e69c27e33a8a9ae8717b777d4eeb2. Material remains 082cd110-4d74-5107-9e9b-27243c9dbc90 (CON-001), 12 indexed entries, empty inbox at that head. [Receipt](https://github.com/dmarx/simple-substrate/blob/79bf5f05bccd83af9dcd2175290ae2f1aa99415e/project-record/contributions/5ba28774-cdb0-4cf9-b6bd-f88d7a84df41/receipt.json) retains authored G17, integration G18, result G19 and reconciliation-account digest. [Final PR CI](https://github.com/dmarx/simple-substrate/actions/runs/49591755108) and [post-merge CI](https://github.com/dmarx/simple-substrate/actions/runs/49592124599) passed.

No manual authored-base rewrite, label renaming, or lost intervening knowledge was needed. A fixture regression in the first G19 PR check was repaired separately before merge. This is evidence for bounded additive reconciliation and the owner-mediated Git publication path, not general semantic merge, independently authenticated authority, branch protection, multi-user adoption, or incremental computation.
Reference: eaf950b7-de4b-584f-beae-05d5f188da04

# Live explicitly opted-in create reconciliation across additive profiles

Two independent contributions authored against native G24 entered the inbox in [PR #52](https://github.com/dmarx/simple-substrate/pull/52): a format-1 additive adopted-guidelines view/template and a format-3 Standing concept with explicit rebase and allow_profile_extension opt-in. The concept references ADR-003, declares dependency on the G24 ontology commit, and guards ADR-003 status Active. It does not declare the intervening view as a semantic dependency. [G24 review 49618409800](https://github.com/dmarx/simple-substrate/actions/runs/49618409800) found both eligible; the concept had identity b164c7c3-3bdf-54c9-a72d-a4b50432f5f9, candidate label CON-003, +20/-0 statements and nine satisfied native checks.

[PR #53](https://github.com/dmarx/simple-substrate/pull/53) published only the view/template at G25 after separate exact-head authorization and replay. The profile digest changed from fa401df1da19e676d03c57d7b4dc44484d6363e400826e951ac972fa37311645 to e7112ceaf761d5a4605ed05ca9d0d9a6dc7addf51c1b98cbf02de3707d2df2c0; all 17 existing entries and their standings were preserved.

The [G25 authoritative review 49620487158](https://github.com/dmarx/simple-substrate/actions/runs/49620487158) recovered the historical G24 descriptor, accepted the same original concept bytes, and recorded unchanged define-concept action and CONCEPT/DECISION schemes; intervening paths were templates/adopted-guidelines and views/adopted-guidelines. Dependency and field guard checks succeeded, all nine native checks remained satisfied, identity and label were unchanged, and the delta remained +20/-0. The exact delta SHA-256 changed from ee8576efec270816692eaa0b9dd34fbe0878187df5ef54f16ec9bfa2e55ce241 to c077a5370fa5761f5effcda0068135c24dc82bccb66bbbd875fad66802f628f4. Fresh authorization was obtained for that actual Git head and reviewed delta, rather than carrying forward authority from the earlier review.

[PR #54](https://github.com/dmarx/simple-substrate/pull/54) replayed and published G26. [PR verification 49622028788](https://github.com/dmarx/simple-substrate/actions/runs/49622028788), [post-merge verification 49622893026](https://github.com/dmarx/simple-substrate/actions/runs/49622893026), and [post-merge Pages 49622893159](https://github.com/dmarx/simple-substrate/actions/runs/49622893159) succeeded. At [authoritative main db5485a](https://github.com/dmarx/simple-substrate/commit/db5485a04f33acfc808e6f9509e387fc8b27c5a0) the original [contribution](https://github.com/dmarx/simple-substrate/blob/db5485a04f33acfc808e6f9509e387fc8b27c5a0/project-record/contributions/e93f52bc-7dc1-4e6d-a58b-9ae6f43c2d17/contribution.json) retains Git blob 40488b16cb329142e70ce3a0906138b42e4fd50d, identical to its submission at G24 and G25. The [review](https://github.com/dmarx/simple-substrate/blob/db5485a04f33acfc808e6f9509e387fc8b27c5a0/project-record/contributions/e93f52bc-7dc1-4e6d-a58b-9ae6f43c2d17/review.json) and [receipt](https://github.com/dmarx/simple-substrate/blob/db5485a04f33acfc808e6f9509e387fc8b27c5a0/project-record/contributions/e93f52bc-7dc1-4e6d-a58b-9ae6f43c2d17/receipt.json) retain authored G24, integration G25, result G26, and profile reconciliation SHA-256 df7305af9dc01eba5a598ce88e538d20ed77aa984026603e54274cd1f9f5d59b. CON-003 is Defined; 18 indexed entries and empty inbox at this head. No earlier entry was replaced.

This is live positive evidence for PROP-004's bounded opted-in create contract in the owner-mediated Git publication path. Separate disposable-replica tests in [scripts/test_profile_extension_intents.py](https://github.com/dmarx/simple-substrate/blob/db5485a04f33acfc808e6f9509e387fc8b27c5a0/scripts/test_profile_extension_intents.py) cover refusal cases including absent opt-in, noncreate actions, forged snapshot hash, changed source/target/guard scheme, and stale review. Those refusal cases were not separately exercised against live main. The live sequence uses one author and serialized owner authorization; it does not demonstrate independently authenticated contributors, enforced branch protection, general semantic merge, nonadditive migration, sound incrementality, scale, or full MVP acceptance. Recording evaluation evidence is not adoption of PROP-004.
Reference: d258173c-d965-58b2-a19c-53334014d571

# Workflow cadence reconstruction and the need for temporal observability

## Motivating problem (owner, 2026-12-15 collaboration)

The owner identified the two-PR publication protocol as an attention and latency bottleneck: submit a change, wait for pre-merge CI, merge, wait for authoritative review, authorize a candidate, open the integration PR, wait for CI again, merge and wait for post-merge review. Even uninterrupted refresh polling incurs minutes of elapsed latency; attention can move to other tasks during waits. The owner proposed persistent timestamps to make bottlenecks observable and assess improvement. Distinguish native substrate mechanisms (probably not a mandatory timestamp), reusable SDK mechanisms (if warranted), project-specific temporal semantics (definitely), and adapter capture.

## Historical measurement

Retained source [fixture](https://github.com/dmarx/simple-substrate/blob/24cb154c7836341c55a206e764be2f6a3a892f50/experiments/workflow-observability/github-sample.json) contains three PRs, six publication jobs and 86 executed steps, from PRs [#52](https://github.com/dmarx/simple-substrate/pull/52), [#53](https://github.com/dmarx/simple-substrate/pull/53), [#54](https://github.com/dmarx/simple-substrate/pull/54). The following timestamps are GitHub provider-reported UTC seconds on 2026-12-15, not chat time. Completed jobs, not aggregate merge eligibility, define the measured verification endpoints.

| PR | Opened | PR publication job completed | Merged | Authoritative publication job completed |
| --- | --- | --- | --- | --- |
| 52 | 18:38:55Z | 18:41:00Z | 18:43:35Z | 18:43:56Z |
| 53 | 18:47:59Z | 18:51:24Z | 18:53:45Z | 18:54:15Z |
| 54 | 19:01:14Z | 19:04:42Z | 19:05:26Z | 19:05:45Z |

Total 1610 seconds (26m50s): PR open to pre-merge publication job completion 538s; verification to merge 340s; merge to authoritative job completion 70s; authoritative review completion to next PR 662s. The CI-related endpoint intervals total 608s (37.8%); remaining handoff intervals total 1002s (62.2%). These are not attributions to either collaborator. The candidate verification/generation steps consumed 15s total; the other identified regression groups consumed 431s (including standing/revision steps). The same regression groups ran at noticeably different speeds on different runners. This motivates measuring queue/start/finish, not assuming fixed execution cost.

Broader exploratory sample PRs 48–54: median PR-open to publication verification completion 198s, median verification-to-merge 66s, median merge-to-authoritative-review 29s. PR #50 had a 971s (16m11s) gap between publication verification and merge. The convenience API omitted some job/step timestamps; reconstruction required many separate PR/run/job queries and joins. Exact chat authorization, notification and observation times are unavailable. No inference of actual idle behavior, blame, or aggregate merge eligibility. Pages workflows are not part of the critical-path endpoint arithmetic.

## Verified ontology-first rehearsal

[PR #57](https://github.com/dmarx/simple-substrate/pull/57), [CI 49640569730](https://github.com/dmarx/simple-substrate/actions/runs/49640569730): WORKFLOW_OBSERVABILITY_OK with totals 1610/538/340/70/662 seconds. The disposable native record used an additive WORKFLOW_EVENT scheme, 98 independently identified events, existing scalar text and integer fields (UTC source text plus validated epoch seconds), a configured chronological material view, and project-local structured queries. It retained provider occurrence, completion, record-creation and optional observation timestamps distinctly, with source URL, content digest, exact Git context and correlation. Attempts retain their own identities. No core SDK or substrate changes. Unknown historical observation time was left absent. This is not a live telemetry collector.

## Interpretation and opportunities (proposals, not adopted decisions)

Native generation is deterministic logical publication order; it suffices for label allocation, with UUID tie-breaks within a generation. Wall-clock time is useful for observability but must not silently be substituted for logical time. Preserve original timestamp values and provenance on replay. Distinguish event time, observation time, execution boundaries and ingestion/publication order. Where knowledge objects need time (observed phenomenon, policy effective period, decision applicability, material publication), define the semantics separately. Optional reusable SDK temporal types or structured view projections may emerge from workload; no universal wall-clock primitive is required by this experiment.

Candidate interventions: exact-candidate fast path for record-only changes; cache regressions by relevant implementation/input digests or parallelize independent suites; notifications rather than polling; reduce required human handoffs and avoid unnecessary Pages redeployment; collect automatic event provenance and actual authorization/observation timestamps without requiring one knowledge-publication PR per event. Maintain exact-delta authorization and native checks; measure correctness, latency distributions, attention cost and changes in the inquiry's measurement regime. Distinguish successful workflow run from adoption or correctness of an interpretation.
Reference: d27af87d-ea80-54ce-8f5d-886d09b4b072

# Separate telemetry record, selective migration and remote references

## Owner's design insight (2026-12-15 collaboration)

The owner proposed a second journal/record to persist and reference telemetry without bloating or weakening the protected project knowledge store. The owner identified three related capabilities: records should reference other records as remotes (already first-class in dmarx/luria); migration/export/import should support initializing another record, including extraction of telemetry already persisted locally; combining those capabilities enables partitioning a disproportionately large scheme into its own independently governed journal.

The existing Luria model keeps external authority external, distinguishes identity from content pin and latest observation from endorsement, and resolves committed remote information offline: [legacy remote concepts](https://github.com/dmarx/luria/blob/a17bb9f9a5326259af617ea097cd259a18680b48/docs/concepts/remotes.md). For the native SDK, record UUID is a routing/authority context; permanent entity UUID survives display label changes and, within demonstrated scope, selective migration. Record alias, storage locator, identity, ownership, provenance and the version being relied upon are distinct.

## Verified experiment

[PR #58](https://github.com/dmarx/simple-substrate/pull/58), [CI 49646762823](https://github.com/dmarx/simple-substrate/actions/runs/49646762823), job 152908242690 recorded WORKFLOW_OBSERVABILITY_OK at 2026-12-15T21:03:46.1160144Z and TELEMETRY_PARTITION_OK entries=98 cadence_s=1610 at 2026-12-15T21:04:18.3421127Z. The merged [contract](https://github.com/dmarx/simple-substrate/blob/24cb154c7836341c55a206e764be2f6a3a892f50/experiments/workflow-observability/FEDERATION.md) and [runner](https://github.com/dmarx/simple-substrate/blob/24cb154c7836341c55a206e764be2f6a3a892f50/experiments/workflow-observability/federation.py) establish a bounded rehearsal using separate stores, independent profiles, record UUIDs and histories. Its checked acceptance compares all selected native triples and identity/material data, reproduces cadence from migrated and independently initialized direct-ingestion telemetry, preserves original authoring-profile digest in the import, and records the source record/snapshot/profile and export digest in native import provenance. Synthetic fixtures additionally cover direct internal assertion UUIDs, retired occurrences, fragment selections, authorship and source locators. Source commits are not fabricated in the destination history. Import retry checks stable event identity and payload rather than assuming source creation commit is present.

The project-side observation has a local assertion to a remote-address object with foreign record UUID, entry UUID, exact snapshot and content digest, not a locally owned copy of the foreign entry. Offline resolution checks wrong record, target, content digest and changed snapshot. An independent remote can therefore be cited without merging its data or implicitly endorsing later changes.

## Boundaries and design consequences

Replication reproduces a whole record/history; export selects material and dependency closure; import integrates it under destination checks; initialization establishes a new history; transfer explicitly relocates authority. These operations are not synonyms. Crossing assertions are inventoried and block the current import. Compositions, meta-assertions, nested material, named-node properties, arbitrary history migration, generic schema slicing, cross-record query execution and authority transfer remain outside the demonstrated scope. No hidden remote fetch or distributed transaction. Actual telemetry persistence and automatic admission authority are not established yet. The smaller project simulation restores the pre-telemetry baseline; no physical compaction or deletion of old source history was demonstrated. Serialized snapshot sizes and timings are available as experiment artifacts; no performance acceptance claim is made here.

Separate records may distinguish storage placement, authority, historical boundary, configuration, inquiry participation and retention. These boundaries need not coincide. A high-volume telemetry record can have its own ontology, append policy and cadence, with reviewed knowledge findings pinned as evidence from the protected project record. A record can participate in more than one inquiry. General partitioning requires explicit boundary-reference dispositions, dependency closure, controlled cutover and rollback, and archival history. Physical footprint reduction in an append-only system may require a smaller successor record, not just retiring exported current objects. Ingest telemetry automatically into its own attributed record under a separately reviewed source-admission/correction/retention policy; this observation grants no such authority.

The experiment used project-adapter code and public native/SDK operations, without adding a federation primitive to the substrate. It provides a workload for first-class remote references and selective interchange, rather than a proof that all federation requires no SDK work.
Reference: 6a83b304-b9e4-53b4-bba9-c701fa010103

# Git file sensor and externally retained material

Owner's suggestion, verbatim:

> let's also add a sensor that monitors git for file changes. we  could  then reference slices of external files without having to  ingest them, and let the sensor be responsible for  detecting changes that cause invalidations of upstream knowledge.

The owner proposes a second specialized sensor inquiry alongside CI telemetry. The observation is of the design request, not evidence that its new implementation has passed CI.

Assistant synthesis: distinguish an immutable historical source selection from a current reliance on it. A Git source slice may be described by stable repository identity, exact commit and path, blob identity, ordered half-open Unicode codepoint intervals and selected-content digests. Resolve transiently from a trusted retained mirror instead of ingesting source bytes as native fragments. Keep source observation (which head/blob was observed and when), endorsement, and historical citation separate. The sensor is a source of findings about changed, missing, divergent or unobserved sources, not an authority that withdraws or revises the primary perspective's knowledge.

Default to file-context dependence; even unchanged selected bytes can be stale in changed context. Explicit slice-only reliance is narrower and verifies only equal content at the original offsets. Shifted or ambiguous correspondence needs reconciliation; never silently re-pin. Preserve exact old source and distinguish semantic reliance from a historical citation. Propagate advisory review requirements through explicit live dependence edges with witnesses and evaluated head/generation; uncertainty cannot establish freshness. The initial adapter does not infer arbitrary query dependencies, monitor every intermediate Git commit, or grant write authority to the sensor.

The experiment in experiments/git-file-sensor implements local, read-only Git resolution, a distinct native SOURCE_OBSERVATION sensor record, metadata-only source pins, and advisory reverse transitive reliance findings. It uses existing substrate and SDK operations. Acceptance includes context/slice changes, shifted selections, deletion, divergence, missing observations, cycles, retired edges and no persisted external source text. A runnable one-shot scanner is not yet an automatic collector; source admission, archival retention, reliable head coverage, general external material addresses, observation transport, notification and sound general incremental invalidation remain further work. No test pass asserted here; record actual verification evidence separately.

This is an application of the proposed perspective/sensor coupling hypothesis and of requirements I1–I5: external events may affect the knowledge whose interpretation depends on them without the sensor changing the authority, standing or identity of that knowledge.
Reference: 99c7dc25-10e7-5c24-b3f7-76c9275d93f1

# Approval scope was conflated with a physical transaction budget

The owner explained that the original batching suggestion was to limit the size of a write-ahead log by controlling changes per physical database commit, not to restrict staging or approval to eight prospective changes. The owner does not recall a justification for the specific number eight. This records the owner's clarification, not a newly adopted WAL budget or a verbatim transcript.

Inspection of scripts/authorization.py, scripts/batch_publication.py and scripts/publish_record.py at 98d5af6f3e239c1e9956562a62f8b6a8b06bb094 shows MAX_BATCH=8 restricts authorization, suggested/explicit review and dependent submission closure. Each generate/apply step is already a separate native generation/transaction on a disposable record. PR #70 introduced the number without a recorded measurement or correctness argument; no rationale found in the inspected PR, code or documentation. The two G35–G43 and G43–G50 batches show real extra coordination, not a measured WAL improvement. See https://github.com/dmarx/simple-substrate/issues/101 and https://github.com/dmarx/simple-substrate/pull/102. #102 is a candidate correction, not verified adoption or proof of unbounded execution capacity. Measure transaction resource costs independently, and keep exact authorization and replay.
Reference: 910958d6-3153-5980-ade6-9bb839d7a939

# Observed implementation at G71

Pinned repository commit 53984c1f699479d2c6fc7f54feac7e56350d1f11. Source file scripts/direct_publication.py, blob 4ba634cd6e76e2ff91a6e6feaf08ce3b084fc69c, lines 91–97. This selection is the evidence for the problem, not code written to remedy it.

```python
            dest=root/("step-"+str(n))
            generate(baseline,config,source,dest)
            shutil.copytree(dest/"contributions",head/"contributions",dirs_exist_ok=True)
            baseline=dest/"baseline"
        shutil.copytree(baseline,head/"baseline",dirs_exist_ok=True)
        validate_pr(record,head,root/"replay")
        shutil.copytree(head,out)
```

https://github.com/dmarx/simple-substrate/blob/53984c1f699479d2c6fc7f54feac7e56350d1f11/scripts/direct_publication.py#L91-L97

The loop calls generate for each authored intent, using the preceding successor as the next base. Immediately after the final baseline is copied, line 96 calls validate_pr on that same prepared chain. In the direct path, validate_pr dispatches to replay_direct (https://github.com/dmarx/simple-substrate/blob/53984c1f699479d2c6fc7f54feac7e56350d1f11/scripts/publish_record.py#L278-L284), which calls generate again for every receipt-chain member and compares the complete re-created archives and final baseline (https://github.com/dmarx/simple-substrate/blob/53984c1f699479d2c6fc7f54feac7e56350d1f11/scripts/direct_publication.py#L52-L68). generate itself performs native review, checked application, committed checks, serialization, and a separate restore/verification of the successor (https://github.com/dmarx/simple-substrate/blob/53984c1f699479d2c6fc7f54feac7e56350d1f11/scripts/publish_record.py#L155-L202; source blob eb9ac9e9ef4b0883a1fdc9a23bf634dd163c368d). The actual-target publication PR uses validate_pr again when a contributor supplies the prepared snapshot and archives. Thus for a chain of N successful transitions following this specific prepare-and-publish route, the source control flow contains N initial generate calls, N additional preparation replay generate calls, and N final actual-target replay generate calls. This is a static call-path count, not measured kernel operations or a timing estimate. It does not say every contribution route invokes all three.

# Observed operational consequence

In #121, ordinary candidate CI did not export a complete composed dependent-chain artifact; a temporary change to project-publication.yml was made to invoke the ordered direct preparation command and emit its exact files. The normal selector treated the workflow edit as an implementation change:

```python
    result = dict.fromkeys(ALL, False)
    for p in paths:
        if p == SCHEME_FIXTURE:
            result["live"] = True
        elif SUBMISSION.fullmatch(p):
            # Candidate review handles these authored bytes, including
            # profile amendments. The installed module has not changed.
            continue
        elif p.startswith(("project-record/baseline/", "project-record/contributions/")) or p == "project-record/publication.json":
            result["live"] = result["pages"] = True
        elif p == "project-record/README.md" or (p.startswith(("docs/", "reports/")) and p.endswith(".md")):
            continue
        else:
            # Includes kernel, SDK, wrappers, tests, fixtures, workflow,
            # dependency/package inputs, and any unclassified new path.
            # Fail safe rather than maintain a fragile code extension list.
            return ALL.copy()
```

https://github.com/dmarx/simple-substrate/blob/53984c1f699479d2c6fc7f54feac7e56350d1f11/scripts/ci_regression_scope.py#L20-L36 (blob 202c0d038f20c6e2b3be2b1dafea2dffe5f48730). Its conservative fallback is intentional; the problem is the need for a temporary workflow edit to prepare ordinary knowledge, not the fallback itself.

In successful run 49927776872 job 153883025633, the exact-tree CI_REGRESSION_SCOPE marker at 23:05:48.812 UTC named the workflow and four intent paths and selected mechanism=true, live=true, pages=true. The direct preparation command began at 23:05:48.825 and reported PUBLICATION_DIRECT_REPLAY_VERIFIED for all four members at 23:06:51.861 (~63.04 seconds including preparation and its replay). Candidate artifact 17059848119 was uploaded at 23:13:45.323 (224,795 compressed bytes; ~6m53s after replay success). The ordered batch regression alone began 23:10:08.994; the subsequent schema regression began 23:13:27.046 (~198s interval). These are UTC log-marker wall times, not instrumented component timings; intervening work and artifact serialization may contribute. This establishes an actual extra mechanism-regression/handoff cost on #121, not a causal estimate of the benefit of deleting line 96.

# Scope and questions

Two separable problems: repeated generation of freshly prepared artifacts, and the need to alter a workflow for dependent knowledge filing. The initial review/application, successor restoration, and actual-target replay have distinguishable assurance purposes. Whether the preparation replay catches a distinct counterexample, whether final replay can be replaced by trusted generation, and whether source-only transport can eliminate the snapshot handoff remain questions, not established findings. No verification requirement is withdrawn, no new policy adopted, and no remedy is deemed correct by filing this observation. Measure each phase and test independent counterfeit/stale/altered-input witnesses before changing it. Relates #80/#87/#120 and #121; separate later explanation and design rationale from this pinned observation.
Reference: 93bddbc4-d235-5272-9330-728736482edd

# Owner's direction (verbatim)

"hey while we're filing stuff: you should propose to yourself what to file. It's better to ask forgiveness than permission. The validity of that statement is a measure of how aligned we are as collaborators. If I see something I don't like, I'll interject. You don't need to wait for me before documenting things on the substrate, you can file as you go."

# Context and assistant retrospective

The owner asked why knowledge-only PRs need native replay, then asked the assistant to consider Luria/Nucleation's earlier workflow. During the exchange, the assistant proposed branch-only preparation (#126), despite the owner's valuing the navigability of PRs; the proposal was withdrawn. The owner then clarified that PR readiness concerns endorsement of content, not technical mergeability. The resulting protocol was filed in #121 (G75, PROT-002). In preparing it, a temporary workflow edit selected implementation regressions even for knowledge-only work; #128 records the pinned code and measurements. #127 is a proposed implementation remedy, not yet authoritative at the time of this observation.

The assistant initially said it would keep the eventual journal entry grounded in what the fix actually changes. Asked what it would add absent that constraint, it identified three conjectures and a self-critique: a verification step can outlive the grounds for requiring it; distribution of work between contributor and substrate is an architectural decision; collaboration friction can provide evidence about inadequately chosen abstractions. It reported a tendency in this exchange to add infrastructure before examining the necessity of existing machinery. This is an attributed self-assessment of specific actions, not a general diagnosis or a validated causal theory.

# Working interpretation of delegation

During active collaboration, proactively select and file relevant observations, questions, conjectures, corrections, and lessons with suitable standing and attribution. Do not require a separate request or pre-filing permission for each item. Keep the owner informed of what was filed and its grounds, allow interjection and revision, and preserve uncertainty, original material and meaningful alternatives. Filing a conjecture is not adopting it. The owner's statement about alignment is a proposed practical test of the relationship, not an assertion that every future choice will be correct.

This is a report of explicit collaboration direction, not a new mandatory authorization mechanism or carte blanche to change governing standing, merge on the owner's behalf, or perform unrelated operations. It bears on PROT-002 and PROC-002; retain the distinction between ordinary authoring delegation and authoritative acceptance. No requirement that filing wait on implementation completion, and no implication that the owner endorses every assistant-authored conjecture.
Reference: 35d777c3-a2a7-5335-865c-fb70940b2847

# Journal — implemented change

#127 merged at 23:40:48 UTC on 2026-12-16, merge commit 3784bb14591167f4db2f0791825ae8f8dd99ed42, implementation head 22057cf113c0890e3aad02488c398624e1927aec. The motivating pre-change observation is #128, candidate OBS-013, UUID aca05702-d0d6-58a4-876d-dd8722c69151 (not yet published at this note's authorship); it pins the earlier unconditional prepare/replay call and measures #121's workflow-edit overhead.

The merged direct_publication.py (blob e0d34aeadad8d9281e569c5a8455716f77283674, lines 72–115) changes the function signature to prepare(record,sources,out,*,replay=False) and the final replay call to:

```python
        if replay:
            validate_pr(record,head,root/"replay")
```

CLI --replay remains a diagnostic. Each generate retains its native checked application, review and separate successor restore. Final actual-target replay is not changed.

The merged publish_record.py (blob 343de8d7428206e084ecae87df91216d8e5b057e, lines 245–277) identifies a newly authored composition whose single terminal covers all newly added intents by declared dependency closure. It prepares the closure once and exports the complete successor baseline and all exact native archives under the terminal UUID. It retains optional advisory review, and falls back to legacy individual diagnostics for cases outside that bounded shape. No privileged CI writer or temporary workflow change is required for this supported case.

# Evidence and limits

All three workflows for the final implementation revision passed. Publication job 153892679783, run 49930539136, logged DIRECT_PUBLICATION_TIMING at 23:22:32.795 UTC: G71, 1,463,283 snapshot bytes, direct preparation 4.010 s, final replay 4.997 s, total 9.007 s, legacy 10.530 s, identical_native_result true. The two paths are measured once on one runner, not a controlled old-vs-new speedup. The same job passed the direct mechanisms suite (including a mock that rejects redundant prepare replay, byte equality against --replay diagnostics and adverse actual-target witnesses), DEPENDENT_AMENDMENT_BATCH_OK and UNBOUNDED_BATCH_REVIEW_OK, including explicit advisory review. These are exercised checks, not a proof of every possible workload.

The change addresses the observed duplicate preparation generation and missing composition artifact, not all snapshot transport or redundant verification. The first actual ordinary composition filing after this merge is still to be observed; #129 itself can supply that evidence. Record its actual behavior separately, even if it refutes the expected improvement. Historical Nucleation ADR-054@2 (pinned 85ec15fd678b23957ecc08ab5fdcf3549ea52a7c) motivates avoiding duplicated work, not weakening independent correctness checks. DP-008, POL-002 and HYP-002 motivate retaining falsifying cases and recovering the reasons for verification. No claim of adoption of the hypothesis or satisfaction of the scale requirements.
Reference: 4640d78c-fcd1-5ab3-912f-5606b69be071

# Comparative observation

The owner asked how Nucleation uses constraints and questioned whether comparable constraints had been integrated into the Simple Substrate knowledge record. This is a comparison of actual project declarations, not a proposal to import Nucleation's ontology.

Nucleation's pinned luria.yaml declares conditional field requirements and prohibitions (e.g. LIT.superseded_by is required when Superseded and forbidden when Active), field groups (at least one unique source identifier for LIT), typed relation endpoints and derived converses. Its patterns encode local epistemic conventions: inverted_premise matches an Active CLAIM resting on a Proposed CLAIM; inverted_ground distinguishes dependence on Proposed THEORY from corroboration; answered_but_open matches an Open QUESTION with an Active CLAIM answer; current_account_on_superseded_claim detects a current synthesis integrating a superseded claim. The read_but_unreached family detects inconsistent reading/work standing. The nine reported patterns are selected in lint.fail_on; comments describe reasoned pattern acknowledgements and the earlier warning-to-failure progression. The configured argument chain also reports crossings of its line invariant. These are source declarations, not independently executed lint results.

At G80 the installed native Simple Substrate profile, read from the sole default-graph sf:definition in base.nq (profile descriptor aa4b7e93051238c5622ba949022dee0ef20ab58849ee13b4f971bf19e4021265), has nine checks, all expect empty: missing-code, duplicate-code, missing-body, ambiguous-body, observation-source, proposal-condition, active-basis, active-evidence, active-reliance. In particular active-reliance rejects an Active DECISION with a live depends_on assertion to a target that is not an Active DECISION: a close local analogue of inverted_premise. The SDK supports action-local conditional field requirements/prohibitions and typed references, as well as final-state native SPARQL checks. Its native check expectation can be null for observation rather than veto. The installed profile has fourteen schemes and no CONSTRAINT scheme; the named checks are embedded configuration rather than separately addressable entries with native standing. This does not establish that all constraints are absent, that the runtime cannot express a particular pattern, or that the current record needs a new scheme.

# Interpretation / open inquiry (not adopted)

Nucleation's useful precedent is the development of executable detectors from lived inquiry, with rationale and meaningful distinctions such as reliance versus corroboration and a separation of reporting from enforcement. Simple Substrate can first examine actual local tensions using existing SPARQL views/checks, then decide if a finding warrants a governing constraint. A normative expectation, executable expression, evaluation result and its adoption/enforcement mode can disagree; keep them distinguishable. Consider independently addressable constraint knowledge only if the need to inspect grounds, scope, history, exceptions or implementation links is demonstrated. A prospective constraint that matches existing records should first be assessed as a finding, not silently turned into a veto. Do not assume that merely using a label or linking a decision constitutes enforcement. Neither the need for a new compiler/DSL nor full incremental maintenance is established by this comparison.

Related implementation inquiries: #73 (incremental validation), #84 (reusable profile authoring), #94 (commitment and requirement reconciliation); the current acceptance ledger already distinguishes scoped pattern parity from full legacy lint. This observation records a project-local use/representation question rather than duplicating those implementation tasks.

Limits: source/profile inspection only; no native restore, lint execution, candidate mutation, or coverage claim. No change to installed checks, profile or governing standing is proposed in this filing.
Reference: 3b7f94c4-3fc2-5d44-a30d-73794b6a7ef3

The owner reviewed the observation-to-guideline composition in PR #135 and proposed: "the connection between an observation and a guideline needs ot be mediated by some insight that was distilled from the experience observed. the criterion is fine as a guideline, but there should be some kind of judgement mediating its interaction with the motivating observation."

The installed G80 profile confirms the representational gap: GUIDELINE.evidence is a required plural reference targeting OBSERVATION directly; propose-guideline requires condition and evidence, and there is no JUDGEMENT or INSIGHT scheme. HYPOTHESIS represents a conjecture with a test/defeater; INQUIRY specifies a question-pursuing process; DECISION represents a proposed or adopted choice. None is expressly the interpretation distilled from experience that grounds a recommendation. Reusing one would need a justified change of meaning.

The #135 guideline proposal "Preserve semantic identity in human-facing knowledge projections" links directly to the observation "A readable filing preview concealed the entry's scheme." The observation reports the owner's inability to see the scheme; the guideline recommends preserving semantic identity. The interpretation that omission transfers classification work to the reviewer and that material readability differs from epistemic legibility is not a separately addressable entry. This is an inspectable gap in the submitted artifacts, not a claim about whether the guideline is true or adopted. At the inspected Git main, #135 is merged as submitted envelopes and burn previews; its native publication is still absent (G80). The relevant original observation and guideline have predicted entry UUIDs 01b5b004-1ba6-5cd4-9278-07416442d0fd and 7ed47e40-4548-519c-bc20-f599fa14fb4e, respectively; these are not yet authoritative entries.

Related existing proposed commitments: DP-002 (grounds), DP-004 (learn from friction), DP-005 (ontology pressure), DP-006 (distinctions that can disagree), DP-007 (origin, evidence and implementation). The owner's proposal is a normative/ontological suggestion, not evidence of its universal necessity.

## Subsequent correction of the proposed remedy

The owner rejected the redundant per-observation path condition as unnecessary: "we just enforce that the relation kind which grounds a GUIDELINE can't accept an OBSERVATION as an input." They directed attention to Nucleation's luria.yaml. At pinned commit 85ec15fd678b23957ecc08ab5fdcf3549ea52a7c (https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/luria.yaml), relations.rests_on.between declares ARG, CLAIM and DISTINCTION as sources and CLAIM as target; relations.grounds.between allows ARG and CLAIM to target CASE, LIT or THEORY. Relation-specific admissible endpoints carry the distinction, without having to maintain another direct edge and assert path equivalence.

The current Simple Substrate SDK already validates per-scheme reference target lists in runtime.check_target and source scheme in entry_scheme; create and link actions invoke that validation. This corroborates the owner's simpler mechanism. The existing GUIDELINE.evidence field is required and targets OBSERVATION; changing that installed field and its population is nonadditive. runtime.review_amendment rejects changes to existing field declarations, and revision.py's bounded migration forms do not include relation retargeting. This is a migration limitation, not absence of endpoint typing. No live migration or validation test was run.

## Atomic schema and data transition

The owner further corrected the implementation framing: "we can make multiple changes in a single transaction, we're enforcing constraints before and after." Source inspection confirms that the kernel Transaction accumulates graph/material changes and registers checks against the final candidate, then uses checked_update to accept or veto the entire update. The existing publication generate path checks the old committed state before native review and the new committed state after apply. transport.stage already stages profile definition and digest together with bounded revision operations in a transaction; evaluate observes the candidate and vetoes unconditionally, and apply checks the fresh reviewed delta. There is no requirement that transient staging states satisfy each profile or that profile and data changes be individually published.

The earlier assistant framing confused a limitation of the SDK's presently exposed portable contribution grammar with an underlying transactional limitation. The precise open implementation question is how to express and review the composed schema/data transition in the portable SDK path, not whether an additive intermediate profile is necessary. Existing action target checking is action-local; the transaction must register any final-state checks necessary for the revised profile's required fields and endpoint typing. No actual migration was executed in this exchange.
Reference: 3ac94e3d-b3f2-5034-8518-c034c09990a8

# Hand-maintained orientation documents drifted 56 generations behind the native record

At main 7508677 (native generation 84, 67 indexed entries), the developer handoff and roadmap
reported their inspected state as native generation 28: 19 entries, four submitted envelopes,
PROP-003 and PROP-004 Proposed, an unprotected main, and a submission-inbox and explicit
authorization workflow. The published record instead showed PROP-003 and PROP-004 Active,
POL-001 Withdrawn, direct filing described by PROC-002/PROT-002, and a separate SDK journal.
The acceptance ledger likewise described generation 28.

Every one of those stale facts was derivable from the published baseline: the descriptor,
the index (label, scheme, standing, title) and installed native views. The documents copied
them by hand, so each of 56 publications in about two days left them further behind.

A new collaborator onboarding from the documents would have followed a retired workflow and
misread the standing of adopted decisions. The owner responded: "let's refresh the roadmap and
handoff docs, which should probably be getting generated by the luria sdk from the knowledge
tracked on the substrate anyway."

This observation records the drift and the owner's direction; it does not by itself adopt any
remedy.
Reference: 8b99423b-937d-5206-932e-a1fd439a01be

# Separating publication-config changes from integration has no recorded rationale

The publication verifier refuses a pull request that changes project-record/publication.json
together with a native transition ("publication config changed with integration") and refuses
config edits alongside touched submissions ("separate publication config edits"). The rule was
introduced in commit 3ec62b2 (PR #19, 2026-12-14) with the README sentence "Changes to
publication config must be separate from integration." Neither that PR's description and
discussion, the commit message, the maintained docs nor the native record states why.

Consequence observed on 2026-12-17: configuring generated orientation documents and filing
the first native roadmap entries required two sequential pull requests. The owner asked
whether a rationale had been recorded; none was found.

Assistant interpretation (conjecture, not recorded intent): exact replay attributes every
derived baseline byte to one cause. Mixing a projection change with a native transition would
make a projection difference ambiguous between the two, and at the time the base baseline was
verified under the head configuration. The projection-refresh path in PR #141 keeps the
separation rather than relaxing it. Whether the rule should remain is undecided.
Reference: 3b911cce-55bc-52b1-a5e7-aa59e367501b

# The front-page README had drifted from the code and the record

At main f2f4a00 (native generation 101) the repository README was hand-maintained prose and
nothing exercised it:

- Run in order, its second and third Python examples fail with "store closed": the first
  example opens the store in a `with` block that has closed before the later examples reuse
  `store`. Each block is plausible alone; the sequence the page presents does not work.
- It sends readers to docs/roadmap.md to see work ordered and to docs/acceptance.md for evidence
  against each requirement. The roadmap is now a generated projection (ROADMAP.md) and the
  acceptance ledger was last reconciled at native generation 28.
- It names no source for its claims, so a reader cannot tell which still rest on adopted
  decisions (ADR-001, ADR-002, ADR-003, PROP-003) and which are unexamined.

The owner asked that the README "live on the substrate and be published via the luria sdk",
decomposed into logical units associated with the knowledge and justifications they rely on,
"to make it harder for the README to go stale on us." This observation records the drift;
it does not adopt a remedy.
Reference: 6f95d391-da15-5279-87b3-2fddf88059d4

# Proposed standing has functioned as limbo rather than as a pending decision

At native generation 112 the index holds 96 entries. 41 are Proposed and 6 are Active
(ADR-001, ADR-002, ADR-003, PROP-003, PROP-004, GL-001); the rest are Observed, Described,
Defined, Current or Withdrawn. Proposed entries include design principles, guidelines,
decisions whose mechanisms are already merged and in use (DEC-001, DEC-002), and every
workstream. Few were ever revisited: Proposed has accumulated rather than resolved.

The owner's direction, verbatim:

> adopt DEC-002. we should probably file things in their appropriate "active" state (e.g. adopted) unless we specifically want to hold onto them proposed. proposed state has functionally operated as mainly a kind of limbo. Filing isn't *strictly* endorsement by policy, but speaking practically: most proposal ambiguity gets resolved while filing the PR, including rejecting content that never even makes it onto the record proposed or active to begin with. so yes, adopt DEC-002, and let's also loosen up how we file things in general.

The owner's account of practice: the substantive review of a filing happens on its pull
request. Ambiguity is resolved there, and content that is rejected never reaches the record
in any standing. Merging a filing therefore already carries most of the judgement that a
later, separate adoption step was meant to supply, and the separate step has mostly not
happened.

This observation records the measured distribution and the direction; the resulting
convention is filed as a guideline.
Reference: 6a5fb920-acfe-5d19-9d49-1d2a20fc1426

# Real workload: recover OBS-LURIA-072 without reauthoring

On 2026-12-16, the targeted CI step for #122 used the merged direct publication command on the actual authoritative G69 baseline, selecting the existing G68 intent 111d4c47-9d36-5083-843d-af60a113fd96 (OBS-LURIA-072, predecessor import under #100). It independently generated and replayed G70 (snapshot SHA-256 41864a8c0c6b5818c5f823df789dcb0fbf067c70b31a134b48cdce058a732087). No separate authorization was created; the original authored intent was retained. The candidate was not yet published at that point.

Job 153860405821, run 49921305336, log timestamps (UTC): ordinary no-record-change verification started 22:30:26.922, BASELINE_UNCHANGED 22:30:27.912 (approximately 0.99 s); targeted direct command started 22:30:27.931, PUBLICATION_DIRECT_REPLAY_VERIFIED 22:30:36.013 (approximately 8.08 s, includes generation, staging and independent replay, not just native mutation). Artifact 17056466867 finished uploading 22:30:38.519 (10.59 s from targeted step start; compressed 181,140 bytes). These are wall-clock intervals between log markers, not instrumented kernel timings. The full job was cancelled during subsequent ordered-batch regression; the targeted generation and upload steps succeeded. The G69 snapshot was 1,427,897 bytes.

# Coordination failure and recovery

#122 was opened at 22:29:58 and merged at 22:36:53 (6 min 55 s), but the only merged change was the temporary candidate-generation workflow step. The native record remained G69, and the source observation remained submitted. This is not a completed one-PR filing or a publication latency measurement. The candidate was generated in seconds, but generation, human interpretation of merge readiness, and artifact-to-Git handoff were separate operations. The temporary implementation edit also selected full mechanism regression suites rather than a record-only review. #123 was opened at 22:38:57 to recover the exact emitted G70 candidate, restore the original workflow, remove only the integrated submission, and independently replay the actual transition. #123 then independently replayed the actual target in approximately 3.82 s (job 153866356334, 22:39:13.449–22:39:17.270 UTC), merged at 22:42:36, and published OBS-LURIA-072 at G70. End-to-end time from #122 opening to authoritative publication: 12m38s, including the premature preparation merge and corrective PR.

# Second real workload: fresh Nucleation filing

#124 prepared a new local hypothesis from Nucleation CLAIM-1670@2 against G70. Candidate generation and checks took approximately 3.96 s (job 153871124764, run 49924365899, 22:46:46.639–22:46:50.600 UTC); the PR opened 22:46:21 and merged the preparation-only intent at 22:47:18. #125 opened 22:48:01, independently replayed the exact transition in about 4.10 s (job 153872171465, run 49924663290, 22:48:29.726–22:48:33.823 UTC) and merged at 22:49:49, publishing HYP-002 at G71 with Proposed standing. All #125 workflows passed. Total first-PR-to-native-publication elapsed time 3m28s; corrective PR elapsed 1m48s. The candidate and native replay intervals are log-marker wall times, not instrumented kernel timings.

# Collaboration convention

The owner clarified that draft PRs are valuable for GitHub navigation and should remain the contribution workspace. Draft means the author does not yet endorse the intended content for merging; ready for review means the author endorses that content for merge consideration, not that the knowledge introduced is adopted or that the PR is technically mergeable. Native Proposed standing is independent. Accordingly, #126's branch-only experiment is not the desired UX; keep a single navigable PR through candidate preparation, stage the actual native artifacts on the same PR and independently verify replay. The owner further clarified that author readiness concerns content: CI need not pass before the PR leaves draft. Pending or failing technical checks, structural conflicts and packaging repairs can coexist with content readiness; readiness is not permission to bypass those checks. Avoid conflating an eligible candidate-generation check with completion of a publication transition. This is a collaboration convention, not a separate authorization artifact or native governing policy.

# Comparison with controlled fixture

The successful #118 publication job 153843017184 (run 49916361992) reported G69 direct_seconds 8.733 and legacy_seconds 9.394, with identical native baseline and contribution/review/receipt bytes excluding the legacy authorization artifact. In #122's later run the same comparison reported 6.147 and 6.951 seconds, respectively, also identical native results. Each comparison is one local run per path, legacy reuses submission candidate, excludes Git/CI queue/build and human waiting. Neither establishes a reliable causal speedup, general equivalence, or scale behavior.

# Interpretation and implications

The real workload establishes bounded feasibility of exact authored-intent reconciliation and replay without a separate authorization artifact; it also exposes an operational bottleneck in candidate transport and merge readiness, not evidence that the native kernel is slow. A single PR is not sufficient if the PR can be merged while it contains only preparation machinery. Use a targeted, non-speculative PR-local candidate-generation path, using draft status only while the author withholds endorsement of the intended content; track native artifact staging and independent replay separately. Test the workflow without adding another mandatory persistent queue. Measure actual publication latency and interaction counts only for completed native transitions; record generation, replay, upload, reconstruction and human waiting separately. Both mechanisms still perform full snapshot work; investigate #73/#74/#75 as independent problems. This observation establishes neither adoption nor requirement fulfillment.
Reference: 98a26ec1-1c68-5ee9-a00d-82c88239d6f4

# Independent oracle detects a counterfeit shared evaluator

## Local interpretation and scope

Use independent expected witness sets, deliberate counterfeit evaluators and negative controls in #73 and #97; fresh evaluation is a maintenance oracle but shared defects require independent tests. Historical evidence only, not Oxigraph certification.

## Retained predecessor material (verbatim composition)


## Independent oracle detects a counterfeit shared evaluator

PR #78, head 97e2101c056a9a0da2686ec8c39b295c97dc1d90. Python matrix, Luria parity and publication passed; graph, native delta and deliberate counterfeit tests passed in https://github.com/dmarx/luria-substrate/actions/runs/48772243968/job/149939072428 (151 tests total). The independent oracle rejects a wrong argued_from evaluator even when incremental and fresh evaluation share it. This is scoped evidence, not universal certification; native authoring generated valid deltas, not a comprehensive test of authoring.


## Provenance and limits

Luria Substrate OBS-033@1, permanent source UUID f1a05d24-46e6-4f8f-bc06-cc19a76dbb3f, last revision transaction 56, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-f1a05d24-46e6-4f8f-bc06-cc19a76dbb3f.html.

Source fragments and occurrence identifiers: c4bb128d-e5be-4484-b28b-4ed920b952a1 / 0c52bd24-20c4-4adc-86cd-bdefcced39c8 [0, 583). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 2329a26f-bc3c-58bd-ad28-c6fc5cba1129

# Undeclared evaluator drift can persist mixed-generation results

## Local interpretation and scope

For #73 and #84, evaluator meaning/version and dependency state matter independently of graph mutations. Characterization of the predecessor's trusted-caller contract; no current fingerprint policy or proof of a Simple Substrate defect.

## Retained predecessor material (verbatim composition)


## Undeclared evaluator drift can persist mixed-generation results

PR #79, head a6f6260d71b91b07bb6087eff81106bebc4849b9. Three characterization tests passed across JSON, compact and interned in https://github.com/dmarx/luria-substrate/actions/runs/48772519322/job/149940013984 . Reopen with multiplier 3 under unchanged version after materializing multiplier 2, edit only a, and obtain {(a,15),(b,6)} versus fresh {(a,15),(b,9)}. The mismatch persists after reopen; version bump rejects and equivalent implementation passes. This violates the documented trusted caller obligation, not a scheduler defect within that contract. No fingerprint policy adopted.


## Provenance and limits

Luria Substrate OBS-034@1, permanent source UUID de432467-07b3-47a7-904b-166b907b99ce, last revision transaction 56, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-de432467-07b3-47a7-904b-166b907b99ce.html.

Source fragments and occurrence identifiers: fecba0bf-d2b5-4e1d-8c55-9ac90c8a8f13 / 7e0963a9-f2b7-43e9-8360-0f702731017a [0, 660). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 0ecf6cb8-2c50-5db4-acec-12d136c3fa26

# Commitments are an umbrella category, not a mandatory motivating parent

## Local interpretation and scope

Relates to #94, #99 and #100. A conceptual umbrella need not be a parent entry or a motivation edge. A taxonomy's shape does not determine per-entry classification or adoption. Old exact-type union and reclassification are historical facts, not an imported SDK contract.

## Retained predecessor material (verbatim composition)


## Commitments are an umbrella category, not a mandatory motivating parent

Owner agreed to represent GOAL and REQUIREMENT as conceptual subtypes of COMMITMENT using existing ontology features and redistribute the residual undertakings. The earlier #117 direct-motivation candidate passed its scoped checks but was closed unmerged: it addressed an unnecessary requirement to create literal commitment parents. Preserve the COMMITMENT structural definition's identity as a conceptual umbrella with no direct members under a project convention. Conceptual-subtype-of assertions relate the GOAL and REQUIREMENT type definitions to it. Native predicate contracts cannot restrict these untyped definition endpoints by structural kind; the assertions are authoring conventions, not inherited contracts or executable subtype membership. Historical specialization transformations are not used as synchronic subsumption. Reclassify COMMITMENT-001 as REQ-024 (verification coverage during CI optimization), COMMITMENT-002 as REQ-025 (explicit owner acceptance review, conditional on a replacement claim), and COMMITMENT-003 as GOAL-007 (short reliable feedback cycles). Preserve UUIDs, original prose, standing and prior assertions; retain original labels in historical revisions. REQ-024 and REQ-025 acquire explicit criteria, but no satisfaction assessments; existing assessments remain anchored to their original requirements. QUERY-COMMITMENTS uses a versioned exact-type union of GOAL and REQUIREMENT. PUB-GOALS-REQUIREMENTS publishes both once, not a duplicated general section. No inheritance, dynamic hierarchy expansion, abstract-type enforcement, taxonomy of principles/guidelines/decisions, new library machinery or task labeling is adopted.


## Provenance and limits

Luria Substrate OBS-050@1, permanent source UUID 6f08d8e3-6364-4633-8f88-dec9e46e6cb4, last revision transaction 106, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-6f08d8e3-6364-4633-8f88-dec9e46e6cb4.html.

Source fragments and occurrence identifiers: 03178968-29ad-4308-99db-6501f0090a34 / f869f296-c326-49fe-9ac5-dc942492f44f [0, 1744). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 68e32638-b09c-5072-aa8d-4f24f1414cac

# Dynamic commitment selection can follow asserted conceptual subtype edges

## Local interpretation and scope

Relates to #94 and #100: possible dynamic commitment inventory after demonstrated need. Do not infer executable inheritance or current parity from the historical worklist implementation.

## Retained predecessor material (verbatim composition)


## Dynamic commitment selection can follow asserted conceptual subtype edges

The #123 pilot uses a reusable callback worklist with tracked adjacency and type-member reads, including empty reads and independently bound consumers. The independent three-format fixtures exercise cycles, duplicate support, withdrawal, restoration, rollback/reopen and copy migration from earlier plans. Restricted publication scopes reject v5 conservatively. Its initial standard CI and upstream parity passed. The owner merged #123 and #124. This contribution revises the existing QUERY-COMMITMENT-UNION and QUERY-COMMITMENTS identities in place to follow incoming transitive conceptual-subtype-of edges, with a separate unrestricted PUB-COMMITMENTS. Exact GOAL and REQUIREMENT publications remain unchanged. At native head 112 the exact union has 46 members; adoption must preserve the exact set and expose the two candidate types. Tests must exercise the adopted query without restaging its definition. This is reachability, not inherited structural contracts, semantic proof, automatic classification or unrestricted recursion. No satisfaction assessment is implied by the pilot or adoption.


## Provenance and limits

Luria Substrate OBS-055@1, permanent source UUID 1d2db0b4-c379-45cc-9f19-38d177791e7e, last revision transaction 113, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-1d2db0b4-c379-45cc-9f19-38d177791e7e.html.

Source fragments and occurrence identifiers: b9683bae-bba8-4805-8cb5-2926229ef77d / 0b2bed2c-8a6b-4eb2-aabb-2aecf2c2c1c6 [0, 1178). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 06fae628-dfa6-5eaf-bd9c-5a423c78534b

# The first onboarding inventory duplicated ontology classification in code

## Local interpretation and scope

Relates to #93 and #100: static enumerations of schemes are bounded and tests that duplicate the same enumeration do not establish completeness. Investigate single semantic source when adding more schemes; no automatic view change.

## Retained predecessor material (verbatim composition)


## The first onboarding inventory duplicated ontology classification in code

The initial #163 survey explicitly enumerated five types and compared its output to a raw revision scan using those same types. The run passed membership equality within that declared domain; it did not establish completeness relative to a dynamically extended commitment hierarchy, comprehension or relevance. The existing QUERY-COMMITMENTS traverses conceptual-subtype-of from COMMITMENT; only GOAL and REQUIREMENT were linked before this contribution. Owner directed reuse of this query and classification of PRINCIPLE and GUIDELINE. Remove the duplicate consumer inventory rather than retain parallel classification policy.


## Provenance and limits

Luria Substrate OBS-063@1, permanent source UUID 7bce174b-4a59-45b8-9f5c-a45085a3c4f7, last revision transaction 119, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-7bce174b-4a59-45b8-9f5c-a45085a3c4f7.html.

Source fragments and occurrence identifiers: a182765d-a7c5-41f8-882c-416963643e50 / 0a55edb0-d40d-4b21-af06-d6af9910e0b3 [0, 707). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: d7657661-92e2-56f9-8cf2-27e2afc615ce

# Active decisions need not be enduring commitments

## Local interpretation and scope

Relates to #94 and #98: an Active historical decision may not establish a continuing commitment; preserve applicable decisions without treating DECISION as universally a commitment. Retain scope of sample.

## Retained predecessor material (verbatim composition)


## Active decisions need not be enduring commitments

Pinned Nucleation has 196 ADR files (excluding directory stub and template). Active ADR-002 and ADR-049 express continuing rules; ADR-070 documents a terminology split, ADR-146 a particular atlas reorganization, and ADR-176 a dialectic implementation change. The examples mix historical dispositions and ongoing obligations. Owner endorsed classifying principles and guidelines but raised concern about blanket decision classification. Keep DECISION outside the commitment hierarchy; retrieve applicable decisions in task-specific work, and investigate independently addressable enduring obligations where needed. This is a sampled comparison, not an exhaustive audit or a claim that decisions have no governing authority.


## Provenance and limits

Luria Substrate OBS-064@1, permanent source UUID c457c5e8-1036-4cf2-bad1-1d23e455c10c, last revision transaction 119, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-c457c5e8-1036-4cf2-bad1-1d23e455c10c.html.

Source fragments and occurrence identifiers: 8c8ddb9f-ab19-49f2-83e2-da5f7f8ec059 / 42de382d-b325-4404-a2fa-fea4c4c89b28 [0, 778). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 20fb5575-d2b4-57ee-b7ca-3e9cb77374c3

# Onboarding exposes contextual applicability of commitments

## Local interpretation and scope

Relates to #94 and #99: applicability, motivation, procedure and fulfillment remain distinct; missing scope should not silently become universal.

## Retained predecessor material (verbatim composition)


## Onboarding exposes contextual applicability of commitments

The original requirement scheme largely left project applicability implicit. The onboarding requirements instead concern a particular undertaking or protocol, while their motivating goal remains project-wide. Applicability is distinct from motivation, procedure and fulfillment. TERM-060@4 explicitly admits context-indexed obligations; CLAIM-470@10 relates inquiry to revisable specification. These motivate the local representation, not a general formal contextuality result. Missing scope remains unclassified, not universal. No broad migration, inheritance or automatic compatibility judgment.


## Provenance and limits

Luria Substrate OBS-065@1, permanent source UUID f780b0bc-13b2-47a1-bcdb-6f5a5e94f34d, last revision transaction 119, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-f780b0bc-13b2-47a1-bcdb-6f5a5e94f34d.html.

Source fragments and occurrence identifiers: d5a0a3c0-6389-424f-aa50-e09544619f77 / b7ad3784-2959-4771-94d5-88ea2706b3fa [0, 662). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: 0a6ab01d-c050-5f04-87c0-33a11b68f704

# Consolidated CI preserves exercised correctness checks with reduced routine work

## Local interpretation and scope

Preserve scoped observed CI measures, coverage rationale and caveats. No inference of current performance or comprehensive verification. #87/#97.

## Retained predecessor material (verbatim composition)


## Consolidated CI preserves exercised correctness checks with reduced routine work

PR 165 head 45fea0f0dda117052ce0be93e8d6d231b8463e42 completed comprehensive regression in 295 seconds, human publication in 22, columnar in 119 and Luria parity in 32. Four standalone shards replace twelve, human delivery no longer duplicates standalone tests, columnar benchmarks move to explicit dispatch, optional dependency tests remain. This is one measured run, not a causal estimate or evidence all verification needs are satisfied. Required-check protection inspection denied by GitHub integration.


## Provenance and limits

Luria Substrate OBS-072@1; UUID d362cbef-e927-49ea-901e-b832cd7be931; transaction 122; journal head 127; Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; material author(s): ChatGPT; revision actor: ChatGPT; historical standing Active. Verified publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-d362cbef-e927-49ea-901e-b832cd7be931.html.

Source fragment / occurrence identifiers and bounds: fa2b9462-edbb-4cbb-9f87-102e8fc223bd / 23aad052-569e-49cf-84e4-93ab16d80d80 [0, 594). Original body is stored locally, not remote-only. Original identifiers and selection coordinates are provenance text, not a lossless migration of native identities or all historical relations. Source authorship and standing do not transfer local authority.
Reference: fa21aeb5-fc79-5e04-ad5e-4acf0b992c1b

# Metatype classification is distinct but its governance is deferred

## Local interpretation and scope

Relates to #84 and #100: type-definition classification and conceptual subsumption are distinct, but no new metatype machinery absent a demonstrated workload.

## Retained predecessor material (verbatim composition)


## Metatype classification is distinct but its governance is deferred

The owner distinguishes conceptual subsumption (upward-closed membership) from classification of type definitions as objects; the latter is relevant to generic ontological purposes but awaits demonstrated need. Disposable PR 168 confirms existing define_type classification can enforce required definition metadata and predicate endpoint type contracts without changing subsumption; an ordinary entity can also satisfy that metaclass classification, so kind exclusivity is not enforced. The initial relational-alternative check failed due to reversed incoming lookup arguments; corrected experiment passes and confirms an independent role relation can identify the intended definitions. No new kernel kind, metatype governance obligation or live reclassification adopted. Reconsider when a concrete definition-level query or validation need cannot be adequately met by existing relations and contracts.


## Provenance and limits

Luria Substrate OBS-074@1, permanent source UUID 2867e2f0-d253-4d36-b987-378134f22c60, last revision transaction 125, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-2867e2f0-d253-4d36-b987-378134f22c60.html.

Source fragments and occurrence identifiers: 7c809f48-43a2-4b35-b503-2bbe0f28bdf5 / 92cabc77-723b-4311-8b8c-75b907edbc18 [0, 975). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.
Reference: e161eb20-0737-5986-9bb7-13e5f598d70e

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Open proposals across schemes (not instructions)

# Generate orientation documents from the native record

## Context

Hand-maintained orientation documents copied record state and drifted 56 generations behind
it (see the linked observations). The owner directed that the roadmap and handoff should be
generated by the Luria SDK from knowledge tracked on the substrate, chose generation as a
publication projection (rendered on every filing and verified in CI) over a standalone
command, and chose to file the roadmap sequencing as native knowledge now rather than keep it
as hand-maintained prose.

## Proposed decision

1. Publication configuration may declare named Markdown documents composed of the published
   descriptor, index rows and installed native views. They are rendered beside CONTEXT.md on
   every publication, hashed in index.json and verified byte-for-byte (PR #141). The project
   record configures STATE.md (state, pending standing decisions, adopted commitments,
   operative descriptions) and ROADMAP.md.
2. A change to projection configuration or code over an unchanged native snapshot is verified
   as a projection refresh in its own pull request, preserving the separation of configuration
   changes from native transitions.
3. Planned work is a project-local WORKSTREAM scheme with priority, exit criteria, tracking and
   typed links to requirements, goals and observations, with explicit lifecycle actions
   (adopt, defer, complete, withdraw, reprioritize). The roadmap view lists open workstreams
   by priority; view templates may show projected fields.
4. docs/developer-handoff.md keeps only material that cannot be derived from the record
   (install, test, contribution mechanics, contracts); docs/roadmap.md defers to the generated
   roadmap.

## Alternatives considered

- A standalone `luria-record` document command with a CI staleness check: leaves the
  publication path untouched but makes every filer regenerate documents. Not chosen.
- Appending more views to CONTEXT.md: one undifferentiated document; no state table.
- Continued hand maintenance: the observed drift.
- Recording priorities as GOAL or REQUIREMENT entries: conflates planned work and its
  ordering with aims and obligations (DP-006, keep distinctions that can disagree).

## Consequences and limits

Generated documents are projections, never an authority. Content changes happen through native
filings; layout changes need a separate projection-refresh PR. Filing a workstream does not
adopt it or agree its priority; adoption is a separate action with a recorded basis. The
requirement specification is still largely Markdown until its native transcription is
published. Standing of this decision is Proposed.
Reference: 5f782b81-a02d-5a40-8456-7f70387f22dd

# Establish the need before designing an intervention

Establish the relevant need or limitation before undertaking a compensating intervention. Inspect whether existing capabilities, tools, vocabulary or arrangements suffice; distinguish demonstrated failure, unfamiliarity, implementation preference and speculative demand. The required grounds should be proportionate to intervention cost, consequences and reversibility. Exploratory work to discover a need and warranted precautions against credible risk are legitimate; neither proves an observed failure. Avoid unjustified resource limits: derive meaningful numbers from requirements, measurements or stated constraints, and remove bounds that serve no demonstrated purpose. This does not require a new approval step for ordinary reversible exploration.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-015@1; GL-006@2, GL-011@1, GL-017@1, GL-018@1.

OBS-001/002 document comparative storage/query investigation and OBS-009 measures actual publication cadence. Q3/B1 already prefer existing infrastructure; this principle generalizes the inquiry to other interventions, including local conventions and ontology.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 94788080-cf19-539a-8e2d-df6100e46158

# Make consequential knowledge increasingly justifiable

Preserve and progressively expose the grounds of consequential claims, decisions, requirements and implementation behavior. Distinguish origin, supporting evidence, reliance, alternatives, approval and implementation. Record significant corrections with the evidence or insight that prompted them; preserve historical grounds and expose missing, stale, contested or incomplete current grounds. Do not invent a rationale to satisfy a check. A successor should be able to locate, examine and challenge the relevant reasons without reconstructing a private conversation. This principle is an objective of project stewardship, not a requirement to exhaustively justify every edit or impose a particular native justification schema.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-013@4, GOAL-005@1, REQ-018@1, GL-013@1; DP-007@1.

OBS-004 describes predecessor usage, OBS-011 motivates external-source reliance monitoring, and OBS-006 preserves an actual correction and its cause. They motivate this principle; they do not demonstrate general justification coverage. C2/U2 already cover orientation and exact sources; #80 addresses concrete attribution work.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: dce0ae54-21e5-5436-bbe2-c703e3b84e2f

# Give consequential knowledge discoverable addresses

Give consequential knowledge stable, resolvable and discoverable addresses at the granularity at which later inquiry needs to distinguish it. An address may identify an enduring object, exact revision, assertion, occurrence or selection; do not equate addresses with display codes or insist that every passage become a separate entity. Preserve distinct meanings that could require independent correction. Assess retrieval and practical discoverability as well as storage identity. A known source pin is not proof that a collaborator can locate it. Reuse existing identifiers and selection affordances before creating new ones.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-014@2; DP-005@2.

OBS-007/008 demonstrate stable identities through reconciliation, and OBS-011 demonstrates pinned external selections. These are relevant positive capability evidence, not an audit of discoverability. G1, K1–K2, A1 and U2 already protect technical identity; this principle concerns meaningful granularity and discoverability.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 64031aeb-a6ff-5d77-bc49-b15b978033d3

# Learn from friction before turning culture into machinery

Treat recurring friction as a signal for inquiry, not proof of missing machinery. Record the expected operation, actual failure, workaround and any meaningful restriction. Clarify the distinction or convention, expose a useful affordance, automate mechanical work where justified, and enforce only an established invariant. A check should explain the failure it rejects and the consequence. Inspect existing grammar, tools and interfaces before extending them; avoid conflating distinct meanings solely to reuse a term. Keep local policy in the configurable project layer rather than hardcode it into shared runtime. Do not infer a universal ontology or approval workflow from this project’s experience.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-003@1, GL-015@1, GL-008@2, GL-017@1, GL-018@1; DP-015@1.

OBS-006 motivates collision-safe fixture guidance, OBS-009 motivates coordination inquiry, and OBS-011 illustrates a bounded adapter. C1/U1/B1 already establish configurability; this is a principle orienting judgment about when it is worth changing.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 295afc76-ff01-558a-8398-f95fd2f02e8a

# Treat ontology pressure as evidence about the model

## Local interpretation and scope

For #84, #94 and #100: investigate representational friction rather than forcing a nearest label; preserve classification changes, pinned participants and reasons. A revised taxonomy does not prove old memberships correct. Reuse DP-004 (local culture/friction principle), without treating every awkward case as need for machinery.

## Retained predecessor material (verbatim composition)


## Treat ontology pressure as evidence about the model

If useful content does not fit a vocabulary, first reconsider the organizing axis rather than forcing a nearest wrong label or dropping the content. Represent partitions, specializations, fusions and recompositions with pinned participants and rationale. A new taxonomy does not establish the right classification of its old instances.


## Provenance and limits

Luria Substrate DP-008@1, permanent source UUID dca5e000-0000-4000-8000-000000000068, last revision transaction 1, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis); revision actor: ChatGPT (bootstrap, at dmarx's request); predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000068.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-000000000066 / dca5e000-0000-4000-8000-000000000067 [0, 393). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.
Reference: 46e67175-b230-5d2d-b8cb-4ca57d50021c

# Keep distinctions that can disagree

## Local interpretation and scope

For reclassification (#91), portfolio/assessments (#94), and the owner’s approval-vs-physical-batching correction (#101), preserve distinct meanings and lifetimes when foreseeable corrections could separate them. Avoid treating equal current outputs as equivalence of the underlying meanings. Reuse DP-003's practical addressability and DP-001's demonstrated need to bound proliferation.

## Retained predecessor material (verbatim composition)


## Keep distinctions that can disagree

Separate assertions when their standing, identity, rationale, or lifetime can diverge. A paragraph can carry several claims; a text span is not automatically the claim it expresses. A field that needs two meanings or an edge whose explanation must identify which half of its target matters signals a missing distinction. Model that distinction before hiding it in prose.

A further test is correction safety: preserve independently distinguishable premises or assertions when a foreseeable correction could separate them, even if their current query consequences agree. Nucleation CLAIM-1427@3 establishes the precise criterion for declared deterministic correction and query families; it does not require retaining every conceivable distinction. DP-014 supplies addressability at the granularity of such distinctions.


## Provenance and limits

Luria Substrate DP-005@2, permanent source UUID dca5e000-0000-4000-8000-000000000057, last revision transaction 57, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis), ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000057.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-000000000055 / dca5e000-0000-4000-8000-000000000056 [0, 412); 2691a3e3-388e-4687-a922-c18a1f204886 / 1d37fcd0-9b6c-4b82-b81a-617bd4dbd86f [0, 448). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.
Reference: d5086c42-61c8-5898-8070-4f855a274321

# Origin, evidence, and implementation are different

## Local interpretation and scope

For #80, #94 and #97: distinguish author/origin, motivating evidence, adopted authority, implementation attribution and assessment of fulfillment. A Git merge can publish a Proposed entry without adopting it; distinguish publication from adoption rather than importing the predecessor's merged-PR wording as a universal rule. Preserve exact citations and scoped results.

## Retained predecessor material (verbatim composition)


## Origin, evidence, and implementation are different

Distinguish where an idea came from, what tests or observations support it, and which code currently manifests it. A merged PR demonstrates adoption; an independent parity test establishes only its tested equivalence; a scoped benchmark establishes only its measured workload. Neither implementation nor repetition is evidence of general correctness.


## Provenance and limits

Luria Substrate DP-007@1, permanent source UUID dca5e000-0000-4000-8000-000000000062, last revision transaction 1, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis); revision actor: ChatGPT (bootstrap, at dmarx's request); predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000062.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-000000000060 / dca5e000-0000-4000-8000-000000000061 [0, 407). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.
Reference: 8eaa3b08-8745-5cfe-9c06-c5f4b7192901

# Accept only checks that reject the counterfeit

## Local interpretation and scope

For #73 and #97: test expected refusal and deliberately counterfeit behavior; independent answer/witness sets where shared evaluator defects matter. Full-evaluation parity does not alone prove query correctness. Apply with proportionality and retain limits. POL-002 and GL-002 complement this principle rather than replace it.

## Retained predecessor material (verbatim composition)


## Accept only checks that reject the counterfeit

A green test is evidence about a specific exercised behavior, not proof of the project. Deliberately break a new guard and verify that it catches. For incremental maintenance, compare complete outputs after additions, retractions, empty-result changes and reopen against an independent evaluator or full rebuild. A matching count alone cannot establish equality. Record the falsifying case and the scope of the test.


## Provenance and limits

Luria Substrate DP-004@1, permanent source UUID dca5e000-0000-4000-8000-000000000051, last revision transaction 1, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis); revision actor: ChatGPT (bootstrap, at dmarx's request); predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000051.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-00000000004f / dca5e000-0000-4000-8000-000000000050 [0, 469). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.
Reference: dee98e5f-4116-5474-b732-3a8617b71d9d

# Make verification intelligible and comparative evidence discriminating

Explain important tests as executable accounts of the intended contract: fixture purpose, expected behavior, plausible counterfeit or regression rejected, and limitations. Link non-obvious expectations to relevant requirements or motivating defects where helpful. Characterize a reproducible discrepancy before claiming repair; use independent oracles and negative controls appropriate to the claim. For comparisons affected by environmental variance, prefer replicated paired measurements on the same worker, counterbalance/interleave where practical, retain raw observations and provenance, and report variability and scoped effects. Do not require a universal replication count. Distinguish modeled improvement from measured improvement, and a green check from the broader correctness or acceptance claim.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: GL-014@2, GL-007@2, GL-002@2; DP-004@1.

OBS-001/002/003 illustrate scoped comparison and verification; OBS-006 records a real fixture collision; OBS-009 demonstrates runner variability and coordination timing. Q2 and I2 already require differential checks, and GL-001 concerns test-only names. This guidance does not duplicate that naming convention.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: dc7c0289-cfaa-5e03-99ee-a88553eac276

# Make handoffs actionable and preserve collaborator attention

Provide a proportionate self-contained handoff: what changed or was learned, exact current state, consequential uncertainties or blockers, next concrete action, who needs to act and the relevant durable reference. Clearly distinguish independently executable work from required owner decisions; do not disguise an authorization or merge dependency as no action needed. Reuse the inspected native context and avoid forcing collaborators to reconstruct it from chat. Read applicable commitments before changing them; preserve evidence and grounds with the corresponding work through linked reviewable artifacts, not necessarily one Git PR. Honor explicitly authorized direction without inventing substantive uncertainty, while keeping domain adoption, exact transition authorization and actual publication separate.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: GL-019@1; GL-001@2, GL-005@2, GL-009@1.

OBS-009 measures handoff intervals; OBS-005/007/008 show actual reviewed integration. This guidance does not change POL-001, PROC-001, the verifier, standing, or merge authority.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 616338a0-3635-5f2a-a11c-2895297b3407

# Keep the working repository navigable and easy to change

Treat maintainability and navigability as substantive development concerns. Consolidate redundant scaffolding, remove or reorganize obsolete implementation artifacts when their purpose is no longer justified, and update maintained references, tests and entry points. Preserve authoritative record material, exact historical evidence and reproducibility through their appropriate historical mechanisms. Distinguish maintained documentation, exploratory experiments and measured reports; do not impose a particular directory layout or delete historical fixtures just because they are old. Prefer a coherent working tree over compatibility arrangements without an identified consumer.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-012@2; GL-017@1.

OBS-004 is prior workflow evidence and OBS-006 illustrates the cost of fixtures assuming an obsolete grammar; neither establishes a general repository-footprint problem. P2 already addresses consolidation; this is guidance for everyday maintenance, not authorization for bulk deletion.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 7ebb19ff-c49f-5c3e-b1a5-00a9c7ddec35

# Avoid magic numbers and arbitrary limits

## Local interpretation and scope

For #101: distinguish staging/approval scope from physical transaction cost. The owner clarified that batching was intended to limit physical writes/WAL, not how many prospective changes can be staged or approved. MAX_BATCH=8 was documented but no numerical rationale located; #102 removes the misplaced ceiling pending verification. No universal numerical lint or new fixed bound. Measure actual transaction cost and justify any later resource limit.

## Retained predecessor material (verbatim composition)


## Avoid magic numbers and arbitrary limits

A number that encodes policy, a resource bound, a threshold or a non-obvious invariant needs an explanation of what it means, where it comes from and why that value is appropriate. Prefer deriving it from the relevant constraint, standard, measurement or authored configuration. Do not replace an unjustified literal with a named constant and call the problem solved: if the bound has no real requirement, remove it. Use a named constant when a justified value needs shared meaning, not merely because it is numeric.

Ordinary arithmetic identities, obvious indices and protocol/schema literals whose meaning is clear do not need gratuitous names. Keep units explicit for meaningful limits; distinguish author-chosen semantic budgets, measured resource limits and model-specific constraints. Test the behavior at the real boundary and invalid values. Review context and purpose rather than enforcing a blanket numeric-literal lint. The PR #50 byte-budget ceiling was removed because it had no supporting requirement; max_bytes remains a positive integer chosen by the publication author.


## Provenance and limits

Luria Substrate GL-006@2, permanent source UUID 48e7cdff-c723-4860-ba15-6b1ccd78f107, last revision transaction 54, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-48e7cdff-c723-4860-ba15-6b1ccd78f107.html.

Source fragments and occurrence identifiers: aa7bdb73-a739-4a8d-9d66-faefdb69bf5d / 4871651a-a48f-425a-bdf9-7840327dfab9 [0, 1134). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.
Reference: 62d995bd-b84b-59e7-ae01-3e7486b3b099

# Make consequential knowledge progressively more justifiable

Increase collaborators' ability to retrieve, inspect, challenge and revise the grounds of consequential knowledge. Preserve historical grounds, unresolved objections and gaps at proportionate cost. This desired direction does not promise monotonic numerical coverage, truth or achieved satisfaction. The previously submitted principle describes the corresponding norm of judgment; this goal states an independently assessable aim, not a second copy of the principle. OBS-004 and OBS-011 motivate the aim; #80 is a concrete consumer of it.

Source: https://github.com/dmarx/luria-substrate/actions/runs/49214851100 — journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9, human-record publication artifact 16718935034; GOAL-005@1, DP-013@4, DP-014@2

Applicability: Overarching Simple Substrate project inquiry and stewardship; proportionate to consequences, foreseeable reliance and reconstruction cost.

Standing is Proposed. Local adoption and scoped evidence of satisfaction are separate. No previously recorded standing or source authority is changed by this submission.

Reference: 4406cf93-2516-523c-887a-9541877d7d94

# Perspectives coupled as an apparatus of inquiry

## Owner's formulation, preserved verbatim

On 2026-12-15, during collaboration on the separate telemetry record, dmarx wrote:

> if we treat each substrate object as a "perspective" in the dmarx/nucleation sense, then from the frame of any particular perspective, its surrounding neighbor perspectives function as sensors. from the frame of our primary knowledge record, the telemetry record is a sensor that attends to attend measures the CI workflow, i.e. it literally comprises a CI-focused "inquiry" (agin in the formal sense provided by dmarx/nucleation). From the frame of that inquiry's perspective, the primary knowledge record is a source of meaning and salience. The primary perspective (the knowledge store) subjugates the sensor perspective (the CI measurements record).

The owner subsequently asked that the discussion be preserved on the knowledge substrate, inviting proposals for useful new schemes. No durable chat URL or precise original authorization timestamp is asserted. The wording above is the owner's hypothesis, not a verified finding; the following formalization, qualifications, candidate ontology and test plan are assistant synthesis.

## Relation to the source research

[Nucleation TERM-072, perspective](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/record/terms.d/TERM-072.md) distinguishes organizational, represented and phenomenal senses. The organizational sense concerns an enacted interpretive organization of availability, significance, efficacy, evaluation and revision; it is not synonymous with a single frame, self, will-organization or phenomenal subject. Nested and overlapping regimes are possible. [TERM-095, inquiry](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/record/terms.d/TERM-095.md) specifies a question-pursuing process as (Σ, A, I, O, K, B), not a standard universal definition. [CLAIM-470](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/record/claims.d/CLAIM-470.md) argues that inquiry is specification and can revise the differences that count as an answer; keep that thesis distinct from the definition. [Organization of Perspective](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/docs/works/organization-of-perspective.md), [Organization of Inquiry](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/docs/works/organization-of-inquiry.md) and [Records of Inquiry](https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/docs/lines/records-of-inquiry.md) are related maps, not proof of the present application.

## Proposed characterization

From a focal perspective P, a neighboring perspective S can function as a sensor insofar as its operations make distinctions accessible and consequential within P's inquiry. P can supply questions, evaluation, significance, priorities and resource bounds to S. In the telemetry example S observes actual development/CI workflow and communicates evidence, findings and obstructions to P; P provides a context of meaning, salience and purpose. This is reciprocal but asymmetric coupling. The owner's word **subjugates** is retained: a functional subordination of a sensor inquiry by a primary perspective through the latter's specification of conditions under which the sensor's outputs matter. That is a candidate interpretation of subjugation here, not a newly adopted formal definition from Nucleation. It does not entail legal ownership, unilateral control of sensor evidence, or negation of the sensor's independent history and admission authority. Epistemic independence may strengthen correction even under functional subordination.

Sensorhood is a perspectival role, not a fixed substrate kind. The same record may serve as a sensor for project development, evidence for inquiry into human–AI collaboration, the object of investigation when measuring instrument reliability, or a primary perspective relative to subordinate collectors. Coupling can recurse or overlap. Graph adjacency affords coupling but is not sufficient evidence of actual information access, significance or efficacy. A bare addressable object may be the locus/carrier of a candidate perspective, not necessarily an independently realized organizational perspective. Storage, authority, perspective, inquiry and agency boundaries need not coincide. No claim of phenomenal perspective or independent agency is made.

## The CI inquiry instantiated

Question: where do development and integration bottlenecks occur, and which interventions reduce them without weakening correctness or increasing attention cost?
- Σ language: event ontology, native and external identity, temporal distinctions, interval/duration and provenance vocabulary.
- A answer space: latency distributions, bottleneck classes, comparisons of workflow designs, residual uncertainty and changed question spaces.
- I interventions: CI fast paths, cached or parallel checks, notification and integration transport changes, new instrumentation and controlled admission.
- O observations: provider PR/job/step events, future authorization/notification/observation events and exact review or replay findings.
- K evaluation: reduced coordination latency and attention, retained exact authorization and native correctness, comparability and coverage of measurements.
- B resources: compute, time, storage, tools and human attention.

Strictly, persistent telemetry is a record of inquiry; its collector, configured questions, evaluation and revision processes together realize inquiry. The historical exercise made inquiry reflexive: measuring durations disclosed handoff gaps, making new distinctions (event versus observation time, queue/start/finish and authorization versus publication) necessary. Future measurements should make their own adequacy and cost objects of inquiry rather than optimize an inadequate fixed metric. The previously filed observation contributions 671f2e40-46e8-46c6-bbf5-bb362123ae74 and 0f6a0f4f-0ec0-454a-91b1-2c9d66cf75f3 contain the measured baseline and bounded federation evidence. Their predicted native entry identities, computed by UUIDv5, are 0e597808-3332-5fef-912b-1ee30dabf73b and c7404fbc-1ab3-55ef-8dd5-0c27fc513f20 respectively. These are material citations pending actual publication and subsequent typed evidence links, not claims of existing references or evidence of the theoretical generalization.

## Proposed project-local ontology (this submission's candidate profile)

PERSPECTIVE (PER-) describes a candidate sense, carrier, organization and source; descriptive standing does not certify actual realization. INQUIRY (INQ-) describes the six components plus question, optional focal perspective and evidence. PERSPECTIVAL_COUPLING (CPL-) describes a directed, scoped relationship between two perspective descriptions; proposed roles distinguish sensory access (sensor to focal perspective), salience specification and functional subjugation (focal perspective to sensor). These can coexist without a symmetric edge being presumed. A coupling has independently addressable material, conditions, optional inquiry and evidence references. The native occurrence-based assertion model remains underneath; the reified description is project-local because the SDK does not yet expose generic qualified cross-record relations. HYPOTHESIS (HYP-) distinguishes a conjecture from a DECISION (what to do), CONCEPT (vocabulary), OBSERVATION (finding or source report), POLICY and GUIDELINE. Its source, scope, defeater/test and optional evidence/concern links make warrant inspectable. First hypothesis has Proposed standing. The candidate adds create, material correction, and evidence-link actions and scheme-specific material views; no governing views, old declarations or existing checks change. No standing promotion action, no cross-record resolver, no generic perspective schema in the substrate, and no adopted epistemic authority are implied. Publishing the amendment would permit expressions in these schemes, not establish the hypothesis. Later create descriptions for the primary and telemetry perspectives, specify the CI inquiry, and file the directed couplings with typed links only after their targets exist. The proposed new vocabulary is subject to revision through inquiry, not a fixed taxonomy.

## Tests and defeaters

Compare a connected but inert neighbor with an actively integrated sensor under the same observations; establish whether availability, salience, evaluation and action actually differ. Hold raw telemetry fixed while changing the focal question/evaluation and test whether the sensor's selections, collection and reported distinctions change in observable ways. Hold the question fixed while perturbing the sensor's information or accessibility and measure whether the focal perspective loses relevant distinctions, detects stale evidence and revises decisions. Test whether preserving independent evidence admission protects correction against inconvenient findings rather than making the primary perspective merely insulated from them. Measure whether the resulting distinctions improve explanations, workflow design and evaluation beyond ordinary coordinated feedback. A mere static link, arbitrary carrier, label, or data-volume partition is not a demonstration of organizational perspective; lack of distinguishable consequences or explanatory advantage under the proposed interventions weakens the characterization. The verified 98-event experiment demonstrates bounded information portability and offline pin resolution, not these organizational claims. No inference from organizational to represented or phenomenal sense.

## Broader hypothesis

Luria may be studied as infrastructure for composing, coupling, individuating and reorganizing perspectives, not merely storing a graph. Partitioning can realize one kind of individuation without severing epistemic relations; remotes and migration can support reorganization without changing object identity. The project record and telemetry record are a small, measurable test bed for this claim. Preserve the owner's formulation, source research, observed workflow, proposed mechanisms, and defeaters separately so we can revise the hypothesis without rewriting the history of inquiry.
Reference: 53a10237-6dc7-5169-b23c-12f1b0415606

# Local interpretation (not predecessor text)

Nucleation CLAIM-1670 v2 gives a useful distinction for Simple Substrate: the evidence that an intervention is working can differ from the evidence that it was needed. An uneventful verification run may conceal the counterexamples that motivated a check; conversely, the persistence of a mechanism is not itself evidence that it is necessary. Preserve the grounds of both adoption and removal, including the bounded observations leading to POL-001's retirement. For #87 and #120, compare the actual function served by the inbox and authorization machinery against the evidence that prompted their introduction, then use direct native replay and recovery witnesses to check which functions survive. Preserve rarely exercised verification capabilities when justified by actual counterexamples, not simply by current utilization. This is a Proposed local conjecture, not an adopted policy or a claim that predecessor examples have been independently reproduced. No automatic transfer of predecessor standing or external typed relations; source relation codes, author attributions and version history are retained in the complete file below. Links within the retained file resolve in the original pinned source directory, not against the local record.

# Retained predecessor file (verbatim)

Source: https://github.com/dmarx/nucleation/blob/8c02008f6044ffd7e10cb9337726b4428e4ce72a/record/claims.d/CLAIM-1670.md

---
number: 1670
status: Active
formerly:
- CLAIM-tmp90cjn
title: 'A successful intervention can conceal the evidence of its own necessity'
statement: >-
  An intervention that succeeds can remove or obscure the evidence that
  warranted it, so that a later agent meets a state the intervention
  produced rather than the one it answered, and cannot tell from that state
  that the intervention is needed; the acting agent, by changing the world,
  becomes the holder of evidence others can no longer get, and so a source
  of their dependence, even when the change is beneficial
version: 2
history:
- version: 2
  date: '2026-12-07'
  note: status
role: thesis
warrant: interpretive
defeated_if: >-
  A showing that in the cases the claim rests on (an oxygen saturation
  normalized under treatment, a failure that stops once a delay is added)
  the warranting evidence stays recoverable from the present state by
  ordinary inquiry at no more cost than it took to gather first, so that
  the intervention conceals nothing a successor could not see; or an
  argument that concealment by success is no different in kind from any
  loss of evidence over time, so that no dependence arises from the
  intervention as such.
tags:
- epistemology
- ethics
- design-rationale
date: '2026-12-02'
line:
- organizational-normativity
- dependence-and-domination
works:
- organizational-origins-of-misalignment
rests_on:
- CLAIM-518
complements:
- CLAIM-702
- CLAIM-464
- CLAIM-1266
grounds:
- CASE-446
- CASE-445
summary: >-
  A's, A4 §1 and A5 §2 of the exchange "Philosophical Discourse on Care
  Transfer" (ChatGPT, 2026-12-02): "**The successful intervention
  suppresses the evidence of its own necessity.**" The owner's U2 named
  the failure it explains, "risk of inadvertently discontinuing a
  justified intervention"; the mechanism is A's. A7 §IV names the
  dependence it creates "action-generated epistemic dependence". It is the
  converse of [CLAIM-1266](CLAIM-1266.md)'s premise that an inherited arrangement's
  dependencies are only partly legible. The wording is A's (ChatGPT, at A5
  of the exchange "Philosophical Discourse on Care Transfer"); adopting it
  is the owner's call.
---


# CLAIM-1670: A successful intervention can conceal the evidence of its own necessity

## The claim

A4 §1, on the owner's EMT case ([CASE-446](../cases.d/CASE-446.md)): "The intervention has
potentially obscured the very evidence that originally warranted it. The
nurse encounters a clinical state partly produced by the EMT's actions,
rather than the clinical state to which those actions were a response.
There is a sense in which the intervention creates an **epistemic
externality**: it changes what subsequent agents can directly know about
the situation."

A5 §2 carries it to engineering ([CASE-445](../cases.d/CASE-445.md)): "This is structurally
identical to the oxygen example. **The successful intervention suppresses
the evidence of its own necessity.** The system as encountered by the
second engineer does not transparently disclose the conditions that
warranted its present configuration." So: "Their responsibility therefore
includes preserving access to knowledge that their successful intervention
may otherwise render inaccessible."

A7 §IV sets it beside two other sources of epistemic dependence,
expertise and observation, as the third, "Intervention-generated":
"Another person's actions altered the circumstances available for
inquiry." "This produces what we might call **action-generated epistemic
dependence**. The agent who changes the world can thereby become
responsible for another agent's diminished ability to understand that
world. This remains true even when the change itself is beneficial." And
it is why the duty is more than ordinary help: "The acting agent has
sometimes actively contributed to the circumstances in which assistance
becomes necessary."

## Where the record stands

- [CLAIM-518](CLAIM-518.md) holds that normative judgments can depend on histories that
  present states do not show. This claim names one way that happens: the
  intervention itself is what makes the present state silent.
- [CLAIM-702](CLAIM-702.md) holds that compensating effort which prevents failures leaves
  little trace while its lapse is visible. The same invisibility of
  prevention, there splitting credit from blame, here hiding a warrant.
- [CLAIM-464](CLAIM-464.md) holds that an intervention can raise the cost of its own
  correction. This one can raise the cost of seeing that it is needed, the
  reverse error: its wrongful removal.
- [CLAIM-1266](CLAIM-1266.md) grants, with Chesterton's fence, that an inherited
  arrangement's dependencies are only partly legible, and puts the burden
  on whoever would remove it. This claim is the converse: it explains why
  the fence's reasons are illegible, and puts a burden on whoever put it
  up.

## What it does not say

Not every intervention conceals its warrant; one whose evidence persists
or is cheap to regather does not. It does not say the concealment is a
wrong; the duty it grounds is [CLAIM-1672](CLAIM-1672.md)'s.

## Note of 2026-12-06: the exchange "Contemporary Advertising Ecosystem", A21 §3

A21 §3 applies this claim's mechanism to maintenance, without citing it:
"A successful security intervention may prevent an incident that never
becomes observable. A successful maintenance effort may make a release
completely uneventful. Good documentation may prevent thousands of
questions from ever being asked. The better these activities function,
the less visible some of their benefits become." A cites [CLAIM-1699](CLAIM-1699.md),
which cites this claim, for "the difficulty of evaluating constraints
whose successful operation has concealed the evidence of their
necessity".

Bearing: [CLAIM-1886](CLAIM-1886.md), filed from the same exchange (maintenance is
illegible to allocation that tracks the consumption of its outputs),
rests on this claim. It adds a consequence for allocation, which this
claim, about what successors can know, does not state. No change
proposed. The note is the assistant's (Claude, in this session), reporting A's (ChatGPT's) text; any change it proposes waits on the owner.

Reference: 8b3710af-63ff-5ca0-b7fc-7795a892f308

# Conjecture

A collaboration interface may allocate responsibilities to the wrong actor even when each component works correctly. Repeated contributor work to generate, verify and transport derived state, or repeated need to alter implementation machinery just to file knowledge, is a possible sensor of that misallocation. The resulting collaboration friction is evidence worth investigating, not by itself proof of an inadequate abstraction.

The older Luria workflow assigns source authoring to the contributor and mechanical repair/lint to CI, while derived views are generated after merge. Nucleation ADR-054@2 records a concrete removal of duplicated local and CI work: https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/record/decisions.d/ADR-054.md. The earlier decision is historical evidence of a possible division of labor, not a requirement to copy Markdown storage, bot write permissions, staging branches or any other implementation choice. In Simple Substrate, preserve the distinction between authorial content, native transaction validity and trust in transported derived state.

# Related conjecture: verification obligations can become detached from their implementation

A verification step introduced to discharge a particular obligation may persist after a change of architecture has discharged that obligation elsewhere. Repeated green checks do not establish the continued necessity of each execution. Conversely, a successful intervention may conceal evidence of its own necessity (HYP-002); removing it on the basis of low utilization or superficially identical results is unsafe. Recover the grounds of each obligation and seek a discriminating counterexample. Distinguish the capability to verify independently (POL-002, Proposed) from how often it is invoked. DP-008 asks for counterfeit-rejecting checks; DP-007 distinguishes evidence, origin and implementation. Neither this conjecture nor the observed duplication in #128 establishes that final actual-target replay can safely be removed.

# Implications for investigation

Treat workflow observations, including the assistant's own overengineering and the owner's corrections, as empirical input to interface design. Seek the smallest effective remedy, preserving explicit responsibility for native constraints, attribution, concurrency, history and meaningful human review. In the present case #127 is a candidate intervention; actual operational evidence must follow. No proposal to adopt a binding policy or change native standing is made here. The two narrower ideas (misallocated mechanical work, stale verification obligations) may merit independent entries when a discriminating inquiry requires it.

The implementation journal observation cf47cfa9-932f-5801-bc8f-18bf6427d523 documents #127's merged remedy and exercised checks. It bears on the conjecture but does not establish an actual operational speedup.
Reference: dc60f14b-78cd-5a28-ada2-38df20243857

# Owner's insight and formal distinction

A configuration can be viable in its own right without being reachable from the current configuration by a sequence of permitted elementary changes. Epistemic reconfiguration is a candidate name for a coordinated change that crosses such a reachability boundary, by changing the arrangement of mutually dependent commitments, relations, or distinctions together.

Let a state s = (P, D) pair operative grammar P with knowledge data D. Let V(s) mean D satisfies P. A declared elementary move set M induces directed edges between viable states when a single move takes one to another. Viability V(t) does not imply reachability t in Reach_M(s). A composed transformation can map s to t with both endpoints valid even though no sequence of elementary moves preserving validity at each committed boundary reaches t. This is a relative statement about M; enlarging the move set can change reachability without changing which states are viable. An atomic composed move need not be decomposable into admissible elementary committed moves.

# Concrete candidate

The old profile requires guideline grounding in observations. The proposed profile requires grounding in judgements, which have observation evidence. Changing the profile alone while old grounding edges remain, or replacing grounding edges alone under the old profile, need not produce a valid successor. Coordinated introduction of the judgement scheme and authored judgements, retirement of the old relations, creation of new typed relations, and profile replacement can be staged and checked as one atomic transition.

The epistemic change concerns the organization of justification, not merely a change in database values. Transactionality permits a reorganization without licensing invalid committed intermediate states. The staged construction may contain transient inconsistencies, but these are not published states. The original and revised profiles govern their respective endpoints.

# Epistemic significance of transaction granularity

Further elaboration in the owner–ChatGPT exchange, 2026-12-16: the unit of revision and evaluation need not be an individual proposition or edge. When the grounds, meaning, or admissibility of one change depend on other changes, the proper unit of evaluation may be a composed reorganization. Evaluating each constituent against the unchanged remainder can reject a coherent joint successor; this is distinct from finding the successor inadequate on its own terms. A transaction boundary chooses which changes must independently clear the publication conditions and which can be assessed jointly. It thereby affects the reachable space of committed understandings, relative to the operative grammar and transformation repertoire. Granularity of physical computation, authoring/criticism, semantic justification, and committed transition need not coincide.

A minimal structural witness: states (x,y) with x,y in {0,1}, viability x=y, and elementary operations flipping exactly one coordinate. Both (0,0) and (1,1) satisfy the invariant, but the one-coordinate moves leave no viable successor of (0,0); a joint flip connects them. This establishes the abstract possibility, not the empirical claim about the actual guideline population. The guideline example additionally changes the operative grammar and the organization of its justificatory relations. Any claim that it is disconnected must declare the elementary repertoire, including whether temporary grammar weakening, auxiliary entities or alternative transitions are allowed.

An important design qualification is that atomicity is not epistemic warrant. Joint coherence does not show that the new claims are true, well motivated, or legitimate; a coordinated error can be internally consistent. When grammar itself changes, reasons for the transition, retained commitments, scope, evidence and consequences must be assessable across the two profiles, not just by each profile judging its own state. Nor should unrelated revisions be bundled to shield them from criticism. A useful transaction boundary is the smallest adequately grounded set of coupled changes that realizes the intended coherent transition under the declared constraints, not necessarily the smallest physical write set. Individually inspectable changes and a jointly evaluated transition remain compatible. Treat this as proposed interpretation and design guidance to investigate, not a new invariant, proof of rationality, or authorization rule.

# Standing and boundaries

The state/reachability distinction is analytic given the definitions. The hypothesis is that this is a useful characterization of epistemic reconfiguration and that the proposed migration supplies a discriminating local witness. Neither viability of the complete target population nor absence of all elementary paths has yet been established. In particular, the old additive SDK planner's inability to express a move is not by itself proof of disconnectedness under every incremental regime. Do not equate incremental computation with sequentially committed elementary semantic changes: efficient incremental evaluation of an atomic reconfiguration remains possible in principle.

Record the insight separately from the implementation proposal and from the motivating observation. Its standing here is Proposed; HYPOTHESIS is the available scheme for the testable application because the proposed JUDGEMENT scheme is not installed. This choice is not a claim that the owner's analytic distinction is itself merely a conjecture.

Related DP-005 (ontology pressure), DP-006 (distinctions that can disagree), and the #136 atomic migration decision. The portable dependency on that decision keeps the authored PR closure ordered; it is not an asserted epistemic reliance or adoption.
Reference: 5f6450f3-048e-5230-8e65-13d540fa1366

# Steward verification capability independently of utilization

Distinguish the capability to detect consequential faults from the tests, tools and schedule that implement it. In a candidate reduction identify protected behavior, rare consequential failures, independence, recovery and scope; establish adequate replacement, obsolete purpose or explicitly reviewed residual risk before retiring protection. Retain proportionate evidence of actual detection, challenged expectations, controls, redundancy and unexercised scope; do not treat a passing run, absence of failures or high cost as proof of dispensability. Measurements inform judgment and do not automatically authorize retirement. Compare lifecycle cost, detection latency, replacement effort and restoration; preserve negative and inconclusive results. Seek short reliable feedback without unexamined loss of confidence. This neither mandates retaining every test nor prescribes a test-inventory system.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: REQ-024@2, REQ-044–047@1; DP-004@1, GL-016@1.

OBS-003 is checked-update evidence, OBS-006 a real regression/correct refusal and OBS-009 the measured latency baseline. #87 is the immediate consumer. I2/I4/A3/A4 already specify correctness and authorization; this adds stewardship of verification capacity.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.

Reference: 451e0b3d-eac7-500b-892d-ae56dde8a49a

# Readiness convention

Open a draft PR when the author wants a navigable work surface but does not personally endorse the intended substantive content for merging without further changes. Draft is a statement about the author's assessment of content, not the epistemic or normative standing of any native entry, nor the technical mergeability of the PR. Mark ready for review when the author endorses the intended content for merging, even if CI is pending or failing, the branch has conflicts, or mechanical packaging and integration work remains. Readiness is not a certificate that the current tree is safe to merge, a waiver of required checks, or permission to publish a preparation-only change. Identify outstanding technical blockers separately. A reviewer may disagree, request changes or decline to merge. Return to draft if the author no longer endorses the content, not automatically because a check fails. If a technical failure exposes a substantive problem, reassess endorsement.

A Proposed hypothesis, decision or policy may be filed in a merge-ready PR: filing is not adoption, and PR readiness is not certification of truth, fulfillment or governing standing. Native standing changes continue to be explicit configured actions with their own grounds. Conversely, a draft PR can contain work on an Active entry.

This preference reflects the owner's explicit clarification after the #122/#124 handoff incidents and rejection of branch-only preparation (#126). It does not require an additional authorization artifact, a separate admission PR, a particular review UI, a reviewer signature or a prescribed number of approvals. It is not a machine-enforced check or replacement for repository merge controls. This entry is Proposed; the descriptive protocol records the working preference, not adoption of a new binding policy. Revise or withdraw the convention if experience reveals a better one.
Reference: 7e8e1a48-18d6-50b0-b7f4-0ac1210d1105

Investigate why the measured affected-subject discovery takes much longer than the bounded local query. Compare alternative native SPARQL join formulations on the actual assertion representation before introducing new indexes or caching.

Reference: 8d860dd6-bdff-43f8-bf24-a26c7f6e4461

Evaluate reproducible release artifacts for the patched binding on supported platforms and an upstream-compatible packaging strategy. Do not assume the dev-profile CI wheel is a production release.

Reference: 0ffe892d-4051-4aa0-b679-3ae51962669b

# Proposed distinction

An observation records experience; a judgement (provisional scheme name JUDGEMENT) articulates what is learned, inferred, evaluated or understood from that experience, in a specified context; a guideline recommends future conduct in light of that judgement. These can disagree independently. A judgement need not be a predictive hypothesis, a decision to act, or an adoption basis. Its epistemic standing and the guideline's normative adoption are distinct. This is the owner's proposed mediation, not an adopted ontology.

Worked example from #135:

- OBSERVATION: the reviewer could not identify the scheme of a Markdown preview without inferring it from its prose.
- JUDGEMENT: material readability does not imply epistemic legibility; omitting classification transfers interpretive work from the substrate to the reviewer. In this entry-oriented review task that undermines the intended attention-saving function of the projection. This is an interpretation, not an additional observed event, and may be challenged or scoped differently.
- GUIDELINE: preserve semantic identity in human-facing knowledge projections.

A reviewer could accept the observation while disputing the interpretation, accept the interpretation but prefer another response, or retain the guideline on other grounds. Preserve these possibilities. An insight can motivate several guidelines and a guideline can rest on several insights. Grounding is not automatic entailment.

# Revised mechanism: type the relations

The owner corrected the assistant's original per-observation path-check proposal. The admissible target of the relation kind grounding a guideline should exclude OBSERVATION. The mediation should emerge from the declared relation grammar, not an additional graph invariant over redundant direct edges.

Nucleation precedent: https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/luria.yaml. Its relations.rests_on.between maps ARG, CLAIM and DISTINCTION to CLAIM, while grounds.between maps ARG and CLAIM to CASE, LIT and THEORY. The local analogue in that notation is:

```yaml
grounds:
  between:
    GUIDELINE: JUDGEMENT
evidence:
  between:
    JUDGEMENT: OBSERVATION
```

This is scoped to the source scheme, not a universal restriction on every evidence relation. The local SDK already expresses the equivalent in per-scheme field declarations:

```json
{
  "GUIDELINE": {
    "grounds": {"kind": "reference", "many": true, "required": true, "targets": ["JUDGEMENT"]}
  },
  "JUDGEMENT": {
    "evidence": {"kind": "reference", "many": true, "required": true, "targets": ["OBSERVATION"]}
  }
}
```

This is an illustrative field fragment, not a complete profile or an executable amendment. The exact naming is provisional. Prefer grounds for the guideline relation to distinguish its semantics from observation evidence. Require the new grounding field in the new guideline authoring action; use SDK check_target to reject a mistyped target. JUDGEMENT should carry attributed material, scope and initial offered/proposed standing, with a correction path. The pilot concerns experience-grounded judgements; do not invent observations for a judgement with another kind of warrant. Whether further warrant types are needed remains open.

Retain historical direct links as historical evidence, not as the current grounding grammar. If direct observations are independently useful for provenance, a separately named optional provenance relation would be a different semantic role, not a second required grounding edge. The earlier proposal to require a redundant direct link and detect each uncovered observation path is withdrawn in favor of endpoint typing. Structural typing does not establish adequacy, truth or relevance of the interpretation.

# Atomic migration and validation

The owner clarified that multiple schema and data changes can be made in one transaction, with constraints enforced before and after. The desired change is a single transition from a valid committed state under the original profile to a valid committed state under the revised profile. No additive intermediate profile permitting both meanings, temporarily incomplete guideline, or separately committed judgement is required.

At G80 GUIDELINE.evidence is a required OBSERVATION reference and propose-guideline requires it. For the affected population, explicitly author the judgements (or reuse a suitable existing one), link their evidence, retire old guideline grounding assertions, establish judgement-only grounds, and stage the revised scheme/field/action declarations and profile digest together. Preserve guideline identities, existing standing, attributable interpretation and exact history; do not manufacture retrospective rationale to fill a mandatory field. If a legitimate existing case cannot be interpreted responsibly, the proposed complete migration is not ready and its unresolved grounds should be exposed rather than hidden. #135 is still submitted as envelopes at G80; account for pending intents separately from committed state, never silently rewrite their historical authored bytes.

Mechanism: Transaction already stages multiple operations and registers checks against the final candidate; checked_update atomically accepts or vetoes. The existing publication path checks committed base and successor, and transport.stage already combines profile replacement with bounded migration operations. Native review can observe the complete candidate and veto unconditionally, then apply the exact reviewed delta against the inspected generation. The old profile's constraints govern the base; the new profile's constraints govern the successor. Do not require each intermediate staging step to satisfy both. The current portable SDK revision planner lacks this particular composed relation/schema migration, and the action planner validates references against its planning view. Extend the existing migration expression/staging path as needed for explicit authored operations and their dependencies; this is a surface limitation, not a kernel limitation or a reason to split the commit. Where low-level staging bypasses ordinary action validation, register final-state checks for required grounds and correct relation endpoint schemes, not a redundant per-observation path rule.

Discriminating tests: valid original and valid successor under their respective profiles; one native generation advance for the complete change; rejected final candidate for missing grounds, an OBSERVATION target, an invalid judgement evidence target, or unresolved required data; unchanged base/history on rejection; retained retired assertions and original profile through historical access; exact reviewed delta and deterministic replay. Also test ordinary new guideline creation/link validation under the revised profile. No tests have yet been run for this migration.

Related #132/#135, #84 (profile evolution), #94 (grounds/assessments), DP-002, DP-004, DP-005 and DP-006. This decision records a revised proposal, not approval or implementation of a profile amendment.
Reference: f3f9e287-4a80-5c9c-a0f4-fb12690b0976

# C3 — Reviewed grammar extension and historical interpretation

## Existing product requirement C3

Reviewed portable contributions can extend the grammar and use the distinction atomically; stale or invalid candidates cannot publish.

## Existing acceptance evidence

Real schema-extension/use exercise, candidate review/veto, exact apply on replicas and retained earlier profile/capture. For nonadditive changes, explicit affected population, migration and historical interpretation; no silent reinterpretation.

This is a faithful proposed native representation of the existing working specification row, not an additional requirement, replacement of its stable source identifier, weakening of the acceptance gate, or judgment of fulfillment. Reconcile this representation with the source specification and PROP-003 before adoption. Preserve the existing acceptance ledger's scope and evidence; the local observation links are motivation or bounded evidence only. Issue #84 tracks broader schema lifecycle; #91 adds bounded compatible-entry reclassification, not general migration satisfaction.

Source: https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/requirements.md; row C3; existing acceptance ledger https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/acceptance.md; PROP-003 is still Proposed at authored G35.

Applicability: Exactly the existing C3 requirement scope in the pinned product requirements; no new normative conditions or reduced gates.

Acceptance evidence (not verdict): Real schema-extension/use exercise, candidate review/veto, exact apply on replicas and retained earlier profile/capture. For nonadditive changes, explicit affected population, migration and historical interpretation; no silent reinterpretation.

Standing is Proposed. Local adoption and scoped evidence of satisfaction are separate. No previously recorded standing or source authority is changed by this submission.

Reference: 8a6c692d-16ab-57ff-bc74-4c127036627b

# Expose consequential grounds and justification gaps

Make consequential grounds, alternatives and gaps discoverable at meaningful granularity. Preserve the distinction between evidence, motivation, approval and implementation, and retain historical grounds when current knowledge changes. This is the assessable requirement serving the proposed justifiability goal; the first-slice stewardship principle gives the broader direction for judgment. #80 and U2 provide existing work and related requirements, not proof of this requirement's satisfaction.

Source: https://github.com/dmarx/luria-substrate/actions/runs/49214851100 — journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9, human-record publication artifact 16718935034; REQ-018@1, GOAL-005@1

Applicability: Consequential requirements, decisions and implementation claims where later collaborators rely on the recorded knowledge; scope and granularity proportionate to reliance.

Acceptance evidence (not verdict): On a reviewed representative sample of requirements, decisions and implementation clauses, a successor can locate exact motivating observations, alternatives, evidence and corrections, distinguish historical citations from current reliance, and identify missing, stale, contested or unavailable grounds. Exercise a changed or unavailable source; preserve the earlier pinned material and expose the relevant gap, without inventing justification or treating a sensor observation as a verdict. Report sample and unresolved coverage separately.

Standing is Proposed. Local adoption and scoped evidence of satisfaction are separate. No previously recorded standing or source authority is changed by this submission.

Reference: 3d8a9d08-7b10-56b3-bac4-0f4d29cacde7

# I2 — Equivalence of incremental and fresh evaluation

## Existing product requirement I2

Incremental results equal fresh results on the same graph/profile, including negative facts, deletions, changed reachability and changing domains.

## Existing acceptance evidence

Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.

This is a faithful proposed native representation of the existing working specification row, not an additional requirement, replacement of its stable source identifier, weakening of the acceptance gate, or judgment of fulfillment. Reconcile this representation with the source specification and PROP-003 before adoption. Preserve the existing acceptance ledger's scope and evidence; the local observation links are motivation or bounded evidence only. Issue #73 tracks general incrementality; full-query correctness alone does not demonstrate maintained-result parity.

Source: https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/requirements.md; row I2; existing acceptance ledger https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/acceptance.md; PROP-003 is still Proposed at authored G35.

Applicability: Exactly the existing I2 requirement scope in the pinned product requirements; no new normative conditions or reduced gates.

Acceptance evidence (not verdict): Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.

Standing is Proposed. Local adoption and scoped evidence of satisfaction are separate. No previously recorded standing or source authority is changed by this submission.

Reference: 4f6d79c4-fb94-577a-be09-2bd1af2f9910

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
Reference: 12e964c3-3308-51a1-9328-4a959d253dd2

# Reproducible developer baseline and checked-update distribution

Requirements P1–P2; PROP-002 (Proposed). The patched PyOxigraph binding has the same
version string as stock 0.5.14. Publication CI pins a verified Linux wheel artifact (run
49430898424, manylinux_2_38, expiring 2027-03-15); there is no supported release, no
non-Linux build and no upgrade path. The developer handoff now documents installing that
prebuilt wheel and running every regression.

Next: decide supported platforms, fork distribution or an upstream checked-update path, wheel
integrity and provenance, and artifact longevity beyond CI retention. Resolve any legacy
experiment wrapper regressions rather than adding another runtime.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 632d68f6-332a-5be6-a8f4-246b7b8ffc84

# Publish the requirement specification as native knowledge

The product requirements (docs/requirements.md) are mostly Markdown. Only REQ-001 (C3),
REQ-002 and REQ-003 (I2) are native entries. Twenty-eight further requirement transcriptions,
plus supporting observation, principle and guideline intents, were authored against G68 and
remain unpublished under project-record/submitted/; presence there is neither eligibility nor
publication.

Next: re-review those intents against the current baseline; publish, revise or withdraw each;
link workstreams to the resulting REQUIREMENT entries; then make the Markdown specification
defer to native entries, as the roadmap and handoff now do.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 3f6ed055-d0fe-5ac5-96c0-1c33ec4fd0c3

# Incremental validation with differential correctness

Requirements I1–I5; PROP-001 (Proposed). Full native candidate checks remain the
correctness oracle. Start with measured affected-root discovery over representative
constraints; reuse the Git sensor's explicit reverse-reliance closure and conservative
evaluated-state findings as a bounded comparison case, not as proof of general invalidation.
Compare localized results to fresh evaluation at each state, including insertions, removals,
absence/negation, degree spikes, dynamic domains, schema changes, missed events and rebuild. A
full fallback is appropriate when dependency coverage is unknown; never equate unknown with
valid. Measure discovery, evaluation and update cost separately; authors write constraints,
not invalidation rules.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 9aef12a7-1c06-5b21-8ee8-0db7a9c4df29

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
Reference: eb793309-c6ad-506e-ae4a-62adfd9bc8f6

# Nucleation migration: semantic, changed-state and workflow parity

Requirements M0–M4, Q1–Q2, U3. Use Nucleation as the primary integration workload. Exact
held/support and pattern parity and storage evidence exist for the pinned corpus; do not
repeat them. Extend to effective semantics and changed-state parity, then actual workflow
parity, shadow operation and a controlled cutover plan. This does not authorize switching
authority or dropping incremental and scale requirements.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 92ef8867-fc5e-5b91-91b5-5de654262c39

# Intrinsic record verification and receipt-chain audit

Requirement A4. Reconcile the useful receipt-chain design from closed, unmerged #25 with the
current direct-filing archives, historical authorization archives and configured projections
(now including generated documents). Verify trusted checkpoints, continuity, absence of forks
and gaps, archive-to-history correspondence and exact head/projections, without replaying every
generation for every normal read. Keep target-transition validation independent.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 5c234d5a-a4c9-5d99-a01b-183392ed3ec9

# Atomic multi-operation intents and broader reconciliation

Requirements A2 and C3. An explicit atomic batch contract: permanent per-operation
identities, ordered internal references, full candidate checks and one receipt. Test
intra-batch references, partial-failure rollback and deterministic re-evaluation. Extend
semantic rebase beyond additive amendments and opted-in create only where safe: preserve
authored versus actual base, compare candidate effects, test incompatible edits, negative facts
and changed governance. No general scripting engine.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 1c979ac0-8f42-53d7-88c1-ff5635459251

# Schema lifecycle and reusable profile authoring

Requirements C1–C3 and U1. Build on bounded term rename, label reallocation, typed edge
insertion and optional mediation through explicit reviewed migrations with affected
population and historical profile resolution. Test data conversion, relation semantics,
cardinality and dependent queries/templates; reject ambiguity and never silently reinterpret
history. Make profiles easier to author, discover and validate across real Nucleation, Luria
and Anthology schemes.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: 72680f85-f339-5e37-90d6-127eda03a42f

# Material correction, provenance and knowledge lifecycle

Requirements K2–K4 and M1. Exercise composition-level provenance in actual correction
workflows; richer evidence and challenge actions; preserve pinned references and retired
assertions. Reuse metadata-only Git pins and conservative correspondence; keep historical
attribution separate from current reliance and object identity separate from text and
standing.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: d0d50ac6-3bb3-5ff3-afaa-bfe7ea9f4238

# Sensor and perspectival inquiry across records

Requirements U2–U3; HYP-001 (Proposed). Reuse bounded telemetry partitioning, offline
remote pins and explicit-reliance findings, and the now-separate SDK journal (sdk-record/) as
a second independently governed record. Test real inquiry across records, stale or missing
observations and restoration; generalize interfaces only as workloads require. No automatic
sensor authority or generic cross-record query engine.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: e97ba08b-28e4-58b8-8ebb-2aa4e6601361

# Bounded publication cost and inbox retirement

In flight under #120 after POL-001 was withdrawn. Direct filing replaced mandatory
authorization; make the remaining persistent inbox, speculative advisory review and
arbitrary staging ceilings opt-in or remove them, and keep per-filing CI cost proportional to
the change without weakening exact replay. Generated orientation documents (STATE.md,
ROADMAP.md) remove the hand-maintained state that previously drifted.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: e7ae395b-b8b6-59cf-996a-57caf130096d

# Deferred expansions: only after evidence

Consider automated authorized publication, checkpoint/incremental transport, broader SHACL
tooling, reusable external material/federation interfaces, multi-process deployment and larger
schema migration only after earlier workstreams reveal demand. Do not reintroduce the
experimental custom Git journal, a bespoke query DSL, an independent FancyDoc authority,
generic CRDT convergence, a branching authoritative history or speculative service
architecture merely because they are possible.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._
Reference: f5f11468-5efe-575f-8f6b-87db9da391bd
