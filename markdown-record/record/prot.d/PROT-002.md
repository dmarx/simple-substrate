---
status: "Described"
title: "Navigable draft PRs and direct native knowledge filing"
source: "Owner's clarification of preferred collaboration workflow, 2026-12-16 (recorded in #120); actual filing evidence #122–#125 and #87. https://github.com/dmarx/simple-substrate/issues/120 ; https://github.com/dmarx/simple-substrate/issues/87"
scope: "Working collaboration protocol for ordinary Git-mediated native filing after POL-001 retirement. The proposed readiness convention supplies the intended interpretation of PR status; the described filing procedure implements the current practical path. Neither constituent is a blanket authorization or a new adoption rule."
procedures:
- "PROC-002"
policies:
- "POL-003"
observations:
- "OBS-057"
---

# PROT-002: Navigable draft PRs and direct native knowledge filing

# Preferred workflow

Use GitHub pull requests as navigable human–agent workspaces. Keep content the author does not yet endorse in a draft PR; carry the same PR through candidate generation, exact artifact staging and independent replay. Author readiness is a separate signal and can precede completion of those technical steps. Merge the actual native transition, then confirm authoritative publication. Review the knowledge in the native record rather than a persistent admission queue.

## Constituent roles

The readiness convention distinguishes whether the author personally endorses the intended substantive content for merging from both technical mergeability and what standing the native knowledge has or ought to have. It is recorded as Proposed, not imposed as a new mandatory authorization policy. The filing procedure describes the operational activities, inputs, outputs and failure handling. The two are related but independently revisable; description of the procedure is not an obligation to use it for every operation.

## Boundaries

- Draft versus ready is the author's content endorsement signal, not native standing or technical mergeability. Pending or failing CI and mechanical integration blockers may coexist with readiness. Ready versus merged is also distinct from actually published native state. Content readiness never waives validation or repository controls.
- Filing a Proposed entry neither endorses nor adopts it. A separate native action is needed for any subsequent change of standing.
- Retain native validation, immutable attributed intent/receipt history, actual-target replay, conflict refusal and ordinary repository permissions. [POL-001](../pol.d/POL-001.md) remains Withdrawn; the previous authorization-centric protocol and procedure remain historical descriptions, not prerequisites.
- No separate authorization artifact, mandatory prepublication main inbox, branch-only authoring convention, or privileged automation is introduced.
- Keep preparation and publication distinguishable to humans. Avoid requiring extra interaction solely to satisfy a redundant transport convention.

## Iteration and evidence

Record actual observations, concerns and candidate revisions against this protocol or its individual constituents. The real [#122](https://github.com/dmarx/simple-substrate/issues/122)/#123 and [#124](https://github.com/dmarx/simple-substrate/issues/124)/#125 sequences showed that computation was brief compared with elapsed coordination and that a preparation-only merge is not native publication. They motivate this workflow but do not establish its optimality. Compare future genuine one-PR filings: authored draft to ready, ready to merge, native replay duration, artifact handoff cost, number of PRs and human interactions, recovery/refusal outcomes. Keep record-size effects separate from human waiting. Where friction remains, investigate the need before imposing new machinery. This Described entry is a concrete working protocol, not a declaration that its Proposed policy constituent is Active.
