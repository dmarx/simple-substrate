# Product vision and requirements

**Working specification for review.** This is the intended product, not a
description of today's implementation. It consolidates the earlier
[direction requirements](https://github.com/dmarx/simple-substrate/blob/experiment/graph-validation/docs/direction.md)
(Q1–Q3, I1–I5, S1–S2, M1, G1, B1) and
[MVP acceptance proposal](../experiments/luria_sdk/surface/mvp_requirements.json)
(K1–K4, C1–C4, P1–P2; published as PROP-003, still Proposed at the time
of writing). A1–A4 below refine the later distributed-authorship design
in [issue #26](https://github.com/dmarx/simple-substrate/issues/26).
U1–U3 make the intended user experience explicit; they are proposed
acceptance refinements of the earlier collaboration and corpus work,
not newly adopted governance. The native project record controls adopted
decisions. See [acceptance and implementation gaps](acceptance.md) for
the evidence-based assessment, [roadmap](roadmap.md) for sequencing and
[developer handoff](developer-handoff.md) for operating the current code.

> **Native entries control (2026-12-18).** Each requirement row below is now an Active
> REQUIREMENT entry in the native project record, transcribed verbatim (statement and
> acceptance evidence) and adopted by the owner
> ([#120](https://github.com/dmarx/simple-substrate/issues/120)): Q1 REQ-008, Q2 REQ-015, Q3 REQ-006, I1 REQ-014, I2 REQ-003, I3 REQ-005, I4 REQ-031, I5 REQ-020, G1 REQ-019, M1 REQ-026, K1 REQ-010, K2 REQ-028, K3 REQ-013, K4 REQ-023, C1 REQ-018, C2 REQ-004, C3 REQ-001, C4 REQ-016, U1 REQ-029, U2 REQ-007, U3 REQ-022, A1 REQ-030, A2 REQ-011, A3 REQ-024, A4 REQ-012, S1 REQ-009, S2 REQ-025, B1 REQ-021, P1 REQ-027, P2 REQ-017.
> Where this page and an entry differ, the entry governs; change a requirement by filing
> against its entry, not by editing this page. The introduction's description of A1–A4
> and U1–U3 as proposed refinements is historical: they are adopted.

## 1. What are we building?

Luria should be a **programmable, evolving shared knowledge environment
for people and agents**. A project can express not only what it knows
but how it represents knowledge, what relations mean, how assertions
are checked, what context a collaborator should receive, how work is
coordinated, and what constitutes adoption of a decision. These rules
and distinctions should evolve as a normal part of the project's inquiry.

Simple Substrate is the general-purpose embedded foundation that makes
that possible: independently addressable graph assertions and attributed
material, standard expressive inquiry, atomic changes, history and
sound, scalable computation over a changing record. Luria is the
interaction and interpretation layer, not the database or a fixed
ontology of what all knowledge must look like.

The intended end state is **not** just an RDF database with a document
CLI, nor a more complicated version of a Git folder of Markdown files.
It is an environment in which ordinary knowledge work, policy checking
and changes to the project's own grammar can be carried out without
programming the kernel, manually managing derived state or rewriting
identities whenever collaborators merge.

### Why this matters

The shipping [Luria](https://github.com/dmarx/luria) has real users
and implemented inquiry. [Nucleation](https://github.com/dmarx/nucleation/tree/09e09f9ec8296e8e714388e2cd042505d6a5990a)
demonstrates sustained inquiry, large evolving vocabularies and many
project-specific views. Its reported roughly 100K nodes/edges after
periodic single-user work motivates a much larger growth target; this
report is not a measured inventory. [Anthology of the SOTA](https://github.com/dmarx/anthology-of-the-sota/tree/ec878ed7440fb38b1531f49c792b44f284bf6502)
illustrates a different representational purpose. We need generality
at the level of how projects organize knowledge, not an ontology that
tries to fit all of them. The experimental
[luria-substrate](https://github.com/dmarx/luria-substrate) provides
workflow evidence, not inherited implementation obligations.

### People and agents

- A project maintainer chooses and evolves its schemas, actions, views,
  checks, standing vocabulary and review practices.
- A human or agent contributor discovers the local grammar, reads a
  context appropriate to their task, investigates source material and
  authors changes. They do not need knowledge of RDF internals or the
  implementation of invalidation and publication.
- A reviewer can inspect exactly what an intent would change, the
  evidence and governing context, policy witnesses, and whether later
  changes alter the review. Acceptance for publication is separate
  from endorsing the substantive knowledge.
- An integrator publishes authorized changes to one authoritative
  record and can recover after interruption without duplicate effects.
- A kernel/SDK developer can use these capabilities independently of
  GitHub and of any particular Luria project's ontology.

These are functions, not mandated roles or a rigid workflow. Projects
may combine or distribute them.

## 2. A concrete picture of the finished workflow

Imagine a research project with claims, papers and observations, and
a second project with architectural decisions and evidence. Both use
the same kernel and SDK, but choose different fields, relations,
standing, constraints, operations and briefs.

1. A collaborator enters a project and discovers allowed actions,
   relations and checks. A configured brief separates adopted
   instructions, proposals, work in progress and relevant evidence.
   They can inspect the exact source passage behind a summary and its
   provenance, rather than treating generated text as authoritative.
2. They ask for claims with contradictory evidence, a multi-hop
   reliance chain, missing support or a derived conclusion with
   multiple witnesses. Queries use established graph semantics, with
   no bespoke query language and no dependence on display labels.
3. They add an observation quoting an attributed passage, link it to
   a claim, and challenge a second claim. The observation, quotation,
   individual relationships and challenge are independently
   addressable. A relation can itself be qualified or disputed.
4. A change causes an existing constraint or derived view to become
   invalid. The runtime identifies affected results, reports exact
   witnesses and freshness, and distinguishes an advisory finding from
   a veto. A local edit generally does not scan the entire corpus.
   The person who wrote the constraint did not have to write an
   invalidation algorithm. If dependency coverage is uncertain, a
   conservative evaluation is safe rather than falsely reporting valid.
5. The collaborator notices that "supports" conflates independent
   corroboration with logical reliance. They propose a new distinction
   in the project's grammar, show affected knowledge, add the action
   and view that expose it, and use it in a reviewed change. Existing
   relations retain their original meaning until deliberately migrated.
6. Two collaborators can author concurrently, even offline. A draft
   can cite another draft's permanent identity and declare a dependency.
   Neither has to reserve a sequential code or predict Git merge order.
   Independent edits can integrate after fresh evaluation; incompatible
   revisions are surfaced for reconciliation. Integration is atomic,
   authorized and serialized. Any optional label is assigned without
   changing references.
7. Later, a reader can recover what the project knew at the earlier
   state, its earlier grammar, what material a collaborator inspected
   and the actual context they received. Current derived views are
   either fresh for an explicit state or marked otherwise. Restoring
   a published replica reproduces the authoritative head.

This is a target scenario, not a demonstration that all steps work
today. For example, the current publisher is a small-record Git
adapter and the constraint evaluator is not generally incremental.

## 3. Requirements and acceptance contract

Each ID below has a durable meaning and a testable outcome. Do not
mark a requirement satisfied just because an API or PR exists.
The [acceptance ledger](acceptance.md) records current evidence and gaps.
"Pilot" means the bounded small-team milestone; "target" means the
intended general system, not optional nice-to-have work. Some requirements
have a deliberately narrower pilot acceptance.

### Graph inquiry and constraint authoring

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| Q1 | Simple, standardized, expressive graph inquiry and constraint authoring. Prefer mature standards; original GQL/Cypher preference was an exploration, not a mandate. SPARQL is the current adopted execution surface; investigate SHACL for shape/constraint authoring. No bespoke query DSL. | A project author expresses real graph questions and constraints without modifying the engine or managing invalidation; compare expressiveness and authoring burden on actual use cases. Document unsupported forms and any SHACL decision. |
| Q2 | Support real inquiry patterns: traversal (including variable length), negation/absence, joins/composition, aggregation and multiple witnesses, and semantics of independently addressable relations. | Pinned representative workloads from real projects, with independent expected answer/witness sets (e.g. legacy clingo where applicable); include missing/extra witnesses, empty results and changed graph states. Scoped parity is not full lint parity. |
| Q3 | Reuse mature storage/query execution and standards infrastructure. Avoid reinventing a graph engine, transaction manager or general query language. | Explain component responsibilities; show that representative inquiry runs through the standard engine and new machinery addresses a measured missing capability. |

### Incremental computation and freshness

These are central motivations of the project, not refinements after
collaboration. The full native check path is a correctness oracle and
a possible bounded pilot fallback, not the intended steady-state
cost model.

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| I1 | Localized edits normally require localized validation/realization. Genuine global dependencies may require global work. | On representative local mutations, measure affected-root discovery, invalidation, evaluation and maintenance together; compare to full evaluation at the same state. Show work scales with affected scope where locality is real. |
| I2 | Incremental results equal fresh results on the same graph/profile, including negative facts, deletions, changed reachability and changing domains. | Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches. |
| I3 | Constraint/view authors do not supply or manually guarantee invalidation algorithms. Unknown dependency coverage uses conservative fallback. | Add ordinary project-defined queries/rules without custom invalidation; demonstrate sound automatic dependency handling or explicit fallback. Include cases that defeat subject-only invalidation. |
| I4 | Separate transactional enforcement from advisory findings. Both refer to coherent state and have explicit freshness. | Same candidate yields witnesses in advisory or enforced mode; veto leaves graph/material/history unchanged. For accepted advisory changes, persisted/served findings identify the exact evaluated state or are visibly stale; no mixed-generation answers. |
| I5 | Derived computation is reconstructible and missed changes, interrupted processing or unknown evaluation state never imply validity. | Discard derived state, restore from trusted graph/history/profile and compare to full results. Simulate skipped changes, crash/restart, out-of-order processing and profile changes; mark stale/unknown until correctly rebuilt. |

### Identity, material, history and lifecycle

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| G1 | Independent assertion identity, parallel assertions and relations about assertions; no silent edge collapse. | Create parallel relations with distinct evidence and a claim about one relation; query, correct and retire only the selected assertion. Preserve both histories. |
| M1 | Independently addressable attributed material and exact provenance through composition without a second authoritative store. | Quote discontinuous Unicode ranges, compose and revise with split/copied occurrences; resolve pinned material, attribution and exact earlier origins after edits and restore. |
| K1 | Stable object/statement identity, coherent current native inquiry and exact history. | Repeat graph read/mutation/history tests on actual API; stable UUIDs through changes, exact deltas and no-op behavior; recover previous state. Includes G1. |
| K2 | Attributed fragments, composition, pinned selections, revision and retained context. | Round-trip selections, provenance and captures with old text intact after current changes; exercise real authoring workflow in addition to kernel tests. Includes M1. |
| K3 | Graph/material/history commit together, final candidate queries, advisory and strict veto; unavailable capability fails closed. | Strict rejection and advisory acceptance/repair with detached candidate witnesses, zero leaked staged data/history on veto, stock binding refuses strict checks. Include failed or ambiguous acknowledgement and recovery. |
| K4 | Correct or withdraw existing relations, revise material and change project-defined standing without destroying earlier statements or citations. | Exercise correction, challenge/withdrawal, supersession and standing transition on a real record; stale edits reject, prior identities/material/history remain inspectable. No required unrestricted destructive deletion. |

### Configurable knowledge work and collaboration

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| C1 | A project defines schemes, fields, vocabularies, relations, actions, views and checks. Shared runtime imposes no universal knowledge ontology. | Same installed runtime runs materially different actual project profiles. Change field semantics, allowed actions and views through configuration rather than SDK patches; verify enforcement and identify unsupported semantics. |
| C2 | A contributor discovers local contracts, orients via task/role context, investigates sources and contributes without raw RDF writes. | A new collaborator can perform an unfamiliar project's ordinary task through documented SDK/CLI or adapter; recover exact selected sources and distinguish governing/proposed/generated text. |
| C3 | Reviewed portable contributions can extend the grammar and use the distinction atomically; stale or invalid candidates cannot publish. | Real schema-extension/use exercise, candidate review/veto, exact apply on replicas and retained earlier profile/capture. For nonadditive changes, explicit affected population, migration and historical interpretation; no silent reinterpretation. |
| C4 | Independent checkouts exchange reviewed contributions and recover prior material/profile, with Git as one transport. | Two actual collaborators orient, investigate, author, correct, amend, review and integrate; restore a third replica with identical native state and recover earlier context. Include independent parallel authoring, dependency and conflicting revision, not only serial fixture replay. |
| U1 | Knowledge representation and collaboration practices are project-evolvable: relation distinctions, governance, work coordination, actions and role/task views are configurable. | Maintainers of different projects adapt the local interaction surface to a real need without modifying shared runtime or being forced into one vocabulary or rigid approval workflow. |
| U2 | Context is inspectable, reproducible and appropriately scoped. A rendered brief is distinct from selected source material and records the profile, parameters, state and exact membership. | Render and capture a role/task view, change text/selection/profile/rules, then recover the exact original output/sources; expose whether old capture and maintained views are fresh. No fabricated source attribution. |
| U3 | Existing project workflows can be evaluated or migrated deliberately, not implicitly replaced. | Read-only import of pinned Luria/Nucleation/Anthology records/configs, field and relation mapping report, exact retained source digests and witness comparisons; explicit losses/unmapped semantics, migration and rollback plan before any source write-back. |

### Distributed authorship and authoritative publication

These are refinements of C4 and K1/K3, drawn from the actual stacked-PR
failure and issue #26. They do not require a distributed database.

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| A1 | Permanent locally allocated identities, optional display codes assigned independently of identity; parallel authors do not concretize/rewrite references. | Two code-free drafts from same base, another draft cites predicted permanent identity before publication, distinct labels assigned in serialized transactions, no changes to original citations or historical identity. |
| A2 | Independent immutable intents, explicit dependencies and semantic preconditions; separate inspected context from current integration base. | Reverse-order submissions block until prerequisite; unrelated intervening changes do not force redrafting eligible intent; incompatible edits/profile changes fail safely. Show actual candidate differences and preserve original authored state. |
| A3 | Publication requires explicit authority and current-state review. Authored/submitted/reviewed/authorized/published states are distinct from domain standing. | Wrong-target, stale, unauthorized, bypassed and competing transitions cannot publish via supported deployment; verify real authorization identity and protected head, exact reviewed effects and atomic expected-head transition. No proposal promotion by mere merge. |
| A4 | Recoverable, verifiable publication; idempotent retries, intrinsic continuity plus authorized transition verification. | Interrupt before/after publication; recover candidate or exact committed receipt with no duplicate effect. Detect altered archive, omitted accepted contribution, gaps/forks and unrelated valid snapshots. Validate intrinsic record from trusted checkpoint and separately validate successor against authoritative head. |

### Scale, deployment and engineering boundaries

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| S1 | Test 100K logical graph elements as floor, 1M as collaborative-growth workload, 10M as exploratory scale. These are test sizes, not claimed capacities or a requirement for arbitrary low-latency global queries. | Report correctness, end-to-end operation distributions, wall time, memory, disk, RDF expansion/history and workload parameters at each size. Include realistic mixed inquiry/updates and scale-related fallback behavior. Record timeout/OOM as results. |
| S2 | Evaluate graph degree distribution, contention, concurrent access, localized edits, imports, history and material/storage costs. | Repeat with skewed/real corpora, different history depths, material volumes and reader/writer workloads; establish supported concurrency and resource envelope, not just one-worker throughput. |
| B1 | Keep storage/query, material, computation and Luria-specific interpretation separable. Avoid importing experimental implementation commitments uncritically. | Kernel usable without Luria and Git; generic rules not domain-hardcoded; native graph and material one coherent authority. Document new dependency and boundary trade-offs with actual need. |
| P1 | Reproducibly identified, installable strict checked-update binding and supported SDK entry point. | Clean installed-wheel test from known source/artifact hashes; capability check and fail-closed stock path; publish supported platform/upgrade/recovery instructions and verify them. |
| P2 | One maintained API/CLI and explicit source migration scope, not overlapping prototypes treated as supported systems. | New arrival can use installed SDK without legacy runtime for native operations; existing examples and tests target maintained implementation; deliberate compatibility/migration report for actual consumers. |

## 4. Milestones and what they do not mean

- **Bounded prototype:** mechanisms and fixture evidence. Useful for
  design, not a claim of usability or supported deployment.
- **Small-team pilot/MVP (proposed gate):** K1–K4, C1–C4, P1–P2
  demonstrated together in a declared scope, plus relevant A1–A4
  safety and U1–U3 workflow tests. Use native full checks only with
  measured budgets and honest freshness semantics; document any
  remaining I/S gaps and get explicit agreement on bounded scope.
  Do not call the pilot a general solution.
- **Intended general end state:** the full requirements above, including
  I1–I5, S1–S2, robust schema and collaboration workflow, meaningful
  standardized constraint authoring and maintained derived state.
  Evidence must support each advertised workload and platform.

The original proposal's full-check MVP fallback was a sequencing choice,
not a cancellation of incremental requirements. No latency SLO, RAM
budget, number of simultaneous writers or cross-platform matrix was
agreed earlier. Establish representative hardware, workload and numeric
budgets before claiming performance acceptance; the scale sizes are
the agreed investigation targets, not invented performance guarantees.

## 5. Design constraints versus implementation choices

The current implementation uses Oxigraph, native material, Python and
an optional Luria SDK in this repository. These choices follow the
current Active decisions; changing them requires deliberate review.
They are not themselves a substitute for functional requirements.
No new general graph query engine, two independent material/graph
authorities, universal hardcoded ontology, provisional canonical
identities, unreviewed automatic promotion or branching authoritative
knowledge history by default. No mandated CRDT, service, Salsa,
standalone FancyDoc or custom journal. Consider new mechanisms only
when requirements and evidence justify them.

Use this specification as the reference point for evaluating new work:
identify the requirement and user outcome, state the acceptance test,
record what was actually observed and the remaining gaps. The roadmap
can change ordering without rewriting the end state. Change the
requirements deliberately, with provenance and owner review, rather
than quietly weakening them when implementation is difficult.
