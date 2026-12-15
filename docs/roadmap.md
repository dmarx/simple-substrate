# Roadmap

**Working plan, not governing policy.** This document records a proposed
development sequence and acceptance gates as of the inspected
[main commit](https://github.com/dmarx/simple-substrate/tree/9df3b8e6143764211de50823dcfdb70116543085).
The native project record is authoritative for adopted decisions. PROP-003
(MVP acceptance and requirements) is still Proposed; merging this document
does not adopt it or promote any proposal. See the [developer handoff](developer-handoff.md)
for operational instructions and evidence.

## Product direction

Build a small, embedded, trustworthy substrate for knowledge work and a
configurable Luria interaction layer over it. People and agents should be
able to inspect governing context, introduce knowledge and attributed
material, challenge or correct existing knowledge, adapt the representational
grammar, and collaborate without maintaining their own invalidation machinery.

Identity is allocated locally; knowledge is authored concurrently;
integration is authorized and serialized; ordering is assigned at publication.
Use Git as a transport and review surface, not as the knowledge transaction
model. Luria's shipping implementation and actual Nucleation/Anthology
workflows are evidence of user needs, not a mandate to preserve old mechanics.

Keep these boundaries:

- **Substrate:** independent identity, attributed material, native graph
  inquiry, atomic transactions, history and generic candidate validation.
- **Luria SDK:** configurable schemes, fields, relationships, actions, views,
  standing, review, intent and preconditions. No universal knowledge ontology.
- **Publication adapter:** authorized transition of a named authoritative
  head, receipts, independent review, reproducible replicas.
- **Computation:** sound incremental evaluation and freshness over graph
  state, separate from domain-specific interpretation.

## Where we are

The [product vision and requirements](requirements.md) defines the end state
and stable requirement IDs. The [acceptance ledger](acceptance.md) is the
per-requirement evidence and gap assessment; the table below is only a
high-level summary, not the acceptance decision. Roadmap priority does not
change the importance of a requirement or authorize dropping it.

| Gate | Evidence / state |
| --- | --- |
| K1–K3 / M1 / G1: identity, material, history and atomic checking | Implemented and exercised, including real native checked-update veto. No historical arbitrary SPARQL. |
| K4: knowledge lifecycle | Correction and retirement of relations and body references; configurable field/standing transitions. No general deletion, cascade or character-level body edit provenance in the SDK. |
| C1–C2: project-defined interaction | Profiles, actions, views and captures; examples across three real legacy schemas. Action-local validation, not complete legacy lint. |
| C3: grammar change | Additive amendment plus first use integrated in #21; bounded vocabulary-term migration tested in #22. General migrations open. |
| C4: collaboration | Actual Git publication of PROP-003, OBS-005 and evaluation-evidence amendment; concurrent/rebase/dependency/retry tests passed. Real independent no-code collaboration with the new publisher remains to be exercised. |
| P1–P2: installation and consolidation | One installable SDK/CLI; Linux stock/patched wheel tests. Release packaging and full source migration open. |
| Q1–Q3: standardized inquiry | Native SPARQL selected; scoped clingo parity on actual corpus. SHACL and broader inquiry coverage open. |
| I1–I5: incremental computation | Full native candidate checks and subject-local historical reads; no general dependency engine or maintained advisory findings. Not satisfied by fast local queries alone. |
| S1–S2: scale and contention | 100K synthetic single-writer floor measured; 1M/10M, representative degree distributions and concurrency evidence open. |
| B1: separable responsibilities | Oxigraph only in kernel; SDK optional; Git adapter separate. Preserve this boundary as features grow. |

The original [direction requirements](https://github.com/dmarx/simple-substrate/blob/experiment/graph-validation/docs/direction.md)
and the [MVP proposal transcription](../experiments/luria_sdk/surface/mvp_requirements.json)
remain useful cross-references. Do not silently drop I1–I5 or S1–S2 to
declare an MVP.

## Migration-driven development

Use [Nucleation migration readiness](nucleation-migration.md) as the primary
integration workload for the next phase. The staged read-only rehearsal,
semantic parity, workflow parity, shadow operation and controlled cutover
map to the existing requirement IDs. This is not permission to switch
authority or abandon the original incremental/scale requirements.

## P0 — Finish and harden the collaboration loop

The most important remaining task is a usable, enforced, repeatable path
for two independent contributors. Avoid another sequence of infrastructure
features without exercising actual knowledge work.

### P0.1 — Authoritative publication and authorization

- The current adapter has exact target-Git-head and native-head checks,
  read-only CI, caller-attested authorization, guarded local Git staging
  and receipt recovery. **Main is unprotected** at the handoff.
- Have the repository owner configure required publication checks,
  up-to-date PRs or a merge queue, review requirements, and restricted
  direct pushes/bypass. Verify those settings and negative cases on a
  disposable test repository before relying on them. A GitHub merge into
  another branch is never evidence of publication.
- Keep the approver's authorization tied to exact submitted bytes, review
  and target. Determine the authenticated approval model (e.g. reviewed PR
  identity and a trusted attestation), rather than trusting a supplied actor
  string. Do not introduce a privileged automation token by default.
- Audit that the verification code itself cannot be bypassed by a PR that
  changes it alongside record artifacts. Use an owner-reviewed trusted
  workflow boundary and keep publisher changes independent of integrations.

**Exit:** an unauthorized, stale, duplicate, wrong-target or divergent
integration cannot advance the authoritative head through the supported
path; a retry can distinguish a staged candidate from a published receipt.
Document what the repository host, rather than the SDK, enforces.

### P0.2 — Adopt and exercise code-free authorship

The label-allocation amendment (submission
`5ba28774-cdb0-4cf9-b6bd-f88d7a84df41`, #30) is on main and reviewed, not
published. Candidate generation 18 is not authoritative. The owner must
authorize its integration separately.

After publication, use the native `observe-auto` / `propose-auto` actions,
not manual sequential numbering. Have two collaborators author independent
intents from the same head. Let one cite the other's predicted permanent
entry identity and declare the dependency. Submit in reverse dependency
order. Confirm blocked status, publish prerequisite, refresh review,
publish dependent, and check stable identity, distinct labels, unchanged
authorship context and consistent replica restoration. Include a stale
scalar/body correction and an unrelated intervening transaction. No SDK
edit, concretization sweep or stacked knowledge PR should be required.

**Exit:** a real reviewed, owner-integrated exercise, not just a fixture;
record the evidence and limitations in the native record. PROP-003 remains
Proposed unless separately adopted.

### P0.3 — Establish a reproducible developer baseline

Use the existing pinned checked-update build and SDK wheel, verify hashes
and capability, document supported platform and failure recovery, and run
both stock and patched regressions. Resolve any legacy experiment wrapper
regressions rather than adding another runtime. Keep the current external
source repos read-only. Review remaining issues with the owner before
calling this a supported small-team MVP.

**Exit:** a new developer can restore, inspect, draft, review and stage
from a clean checkout without hidden dependencies, and can reproduce the
core and publication tests.

## P1 — Make the system robust beyond the first collaboration

| Workstream | Next experiment / acceptance test |
| --- | --- |
| Intrinsic record verification | Reconcile the useful receipt-chain design in closed, unmerged #25 with current UUID inbox, authorization archives and configured projections. Verify trusted checkpoints, continuity, no forks/gaps, archive-to-history correspondence, and exact head/projections. Keep target-transition validation independent. Avoid replaying every generation for every normal read. |
| Multi-operation intents | Explicit atomic batch contract with permanent per-operation identities, ordered internal references, full candidate checks and a single receipt. Test intra-batch references, partial failure rollback and deterministic re-evaluation. Do not retrofit an unproven general scripting engine. |
| Semantic rebase | Expand beyond single action and identical profile only when safe. Guard action/schema meaning, relevant material and field/relationship state. Preserve authored vs actual base; compare actual candidate effects and findings. Test incompatible edits, changing negative facts and changed governance. No silent authorization reuse. |
| Schema lifecycle | Extend bounded term renames through explicit reviewed migrations, affected population and historical profile resolution. Test data conversion, relation semantics, cardinality and dependent queries/templates. Reject ambiguity; don't silently reinterpret history. |
| Configurable collaboration | Make profiles easier to author, discover and validate; expose useful review witnesses, evaluation views, capture freshness and work coordination. Test on real Nucleation, Luria and Anthology schemes, not a fixed universal ontology. |
| Material and lifecycle | Exercise composition-level provenance in actual correction workflows, richer evidence and challenge actions, preserve pinned references and retired assertions. Keep object identity distinct from text content and standing. |
| Packaging | Decide supported releases/platforms, dependency provenance, fork distribution or upstream checked-update path, wheel integrity and upgrade tests. Same version string is insufficient to identify patched PyOxigraph. |

## P1 — Restore the original technical investigation to the critical path

### Incremental validation and realization (I1–I5)

Start with measured affected-root discovery and actual representative
constraints. Keep full native candidate evaluation as the correctness
oracle. Use ordinary SPARQL and native deltas; investigate SHACL for shape
authoring and validation using an independent oracle where applicable.
Compare localized results to fresh evaluation at each state. Include
insertions, removals, absence/negation, degree spikes, dynamic domains,
schema changes, missed events and rebuild. A full fallback is appropriate
when dependency coverage is unknown; never equate unknown with valid.

Distinguish advisory findings, checked enforcement and maintained derived
state. Specify dependency/freshness metadata, reconstructibility and the
atomic or explicitly stale relationship of findings to committed state.
Authors should write constraints, not hand-maintain invalidation rules.
Measure discovery, evaluation and update cost separately. Only introduce
incremental machinery justified by workloads and demonstrated soundness.

### Scale and deployment (S1–S2)

Run the existing 1M arm first, recording timeout/OOM as results, not pass.
Then representative skewed graphs, actual import/update/validation,
history depth, material size, concurrent readers/writer behavior and
contention. Separate physical storage and peak memory from logical
counts, cold/warm query times, candidate/committed checks and whole
snapshot/rebase/publication costs. Compare full vs bounded validation
including discovery. Add 10M exploratory workload only with measured
budgets and controlled conditions. Evaluate single-owner embedded model
before choosing a service or multi-process write contract.

Baseline: [100K report](../reports/implementation-scale.md) (11.226s
load; 461.332ms full query; 0.449ms bounded query; **91.073ms discovery**;
0.943ms mutation; ~172 MB disk). This is a synthetic stock-binding
single-writer run, not a collaborative capacity claim.

## P2 — After evidence, not by default

Consider automated authorized publication, checkpoint/incremental
transport, broader SHACL tooling, multi-process deployment and larger
schema migration after the earlier gates reveal demand. Prefer proven
infrastructure. Do not reintroduce the experimental custom Git journal,
a bespoke query DSL, an independent FancyDoc authority, generic CRDT
convergence, a branching authoritative history or speculative service
architecture merely because they are possible.

## How to maintain this roadmap

Use small PRs directly against main. Follow the
[PR evaluation checklist](acceptance.md#pr-and-release-evaluation-checklist).
State which requirement is addressed,
what changed, how it was tested, what is still unknown and which native
proposal/evidence is relevant. Roadmap items are working priorities, not
automatically approved decisions. When a decision needs to govern future
work, submit it through the actual native record and separately evaluate
its standing. Update this overview and the handoff when milestones land;
do not hand-edit generated publication files.
