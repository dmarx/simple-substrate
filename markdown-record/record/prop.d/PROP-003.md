---
status: "Active"
title: "MVP acceptance and requirements"
basis: "Proposed adoption basis for owner review: the owner requested clearing the proposal backlog after reviewing the remaining roadmap. Accept PROP-003 as the project's scope and acceptance requirements, not as a declaration that the MVP is complete. The G35 acceptance ledger distinguishes measured scoped results from open gates. Retain I1–I5, S1–S2, standardized query/constraint inquiry, independently exercised collaboration, packaging and migration requirements. Track remaining work in GitHub issues #73–#87. No exception, authority transfer, release claim, or waiver of acceptance tests is implied."
condition: "Owner reviews MVP scope and retained technical requirements."
evidence:
- "OBS-002"
- "OBS-003"
depends_on:
- "ADR-003"
evaluation_evidence:
- "OBS-005"
---

# PROP-003: MVP acceptance and requirements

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
