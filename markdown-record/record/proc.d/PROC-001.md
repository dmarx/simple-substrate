---
status: "Described"
title: "Authorization and authoritative native publication procedure"
source: "Owner request in collaboration 2026-12-15; pinned Git specifications and CI results at 6353e151bd55cadde73fde7aac7e6ba6f8b469a7; assistant synthesis and explicitly distinguished proposed correction."
scope: "How the Simple Substrate project record's Git-mediated review, scoped authorization, replay and publication are performed; pinned G30 implementation. Applicability and authority are separately specified by policies."
observations:
- "OBS-005"
- "OBS-007"
- "OBS-008"
- "OBS-009"
- "OBS-010"
related_decisions:
- "ADR-003"
- "PROP-003"
concerns:
- "OBS-009"
---

# PROC-001: Authorization and authoritative native publication procedure

# Procedure: authorization and authoritative native publication

## Identity and scope

This is a description of how the implemented Git-mediated authorization and publication operation is performed for the Simple Substrate project record, observed at Git commit `6353e151bd55cadde73fde7aac7e6ba6f8b469a7`, native generation 30. It is an object of inquiry, not a governing decision, authenticated approval, or delegation of authority. The owner requested that the protocol itself be addressable, observable, criticizable and correctable, and subsequently distinguished a protocol's constituent policies (when a procedure applies) from its procedures (how an operation is performed). This object describes the latter. The assistant authored this description in response. The associated applicability policy is a separate Proposed POLICY contribution (6b21ce1b-0d92-49de-bb13-8638987925b7); this description neither adopts that proposal nor expands the scope of authority.

The process specification is distributed across the [project record runbook](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/project-record/README.md), [concurrent authorship](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/docs/concurrent-authorship.md), and [requirements A3–A4](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/docs/requirements.md). The executable contracts are [authorization](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/scripts/authorization.py), [single integration](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/scripts/integrate_submission.py), [batch integration](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/scripts/batch_publication.py), [publication replay](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/scripts/publish_record.py), and [CI](https://github.com/dmarx/simple-substrate/blob/6353e151bd55cadde73fde7aac7e6ba6f8b469a7/.github/workflows/project-publication.yml). These are immutable historical source pins, not independent governing authority. A revised implementation or document may trigger review of this description; preserve the historical pins.

## Present procedure (descriptive, not an instruction to grant authority)

1. An author drafts an immutable submission with stable contribution UUID, exact authored native base, action/profile and provenance. The submission resides on main before integration. Native eligibility is not authorization.
2. Review generates exact candidate effects and findings on a trusted baseline; dependencies, guards, reconciliation and profile semantics are checked by the current SDK. Format-1 authorization binds original submission bytes, fresh review, integration base and inspected Git head. A human gives explicit scoped authorization; the actor and reason are attested, not authenticated by this mechanism.
3. Format-2 authorization, implemented in [PR #70](https://github.com/dmarx/simple-substrate/pull/70), binds one ordered chain of two to eight already-submitted contributions, each reviewed against the previous candidate, with its own exact result descriptor. Approval covers all and only the ordered chain, not a general grant. Each member retains its own native transaction and receipt.
4. Stage produces a candidate Git tree with exact successor baseline, generated projections, exact archived contribution/review/receipt/authorization, and removal of only the integrated submissions. Local ref guards do not constitute a remote lock. Independent CI replays the native transitions, compares the archive and result, and verifies the authorized Git target. Publication occurs when the successor is reachable from authoritative main. Adoption and withdrawal of domain knowledge standing are separate configured actions.
5. Existing implementation requires a fresh packet and authorization if the target Git head changes. Required checks against the actual target and branch protection are deployment requirements, not established enforcement. Existing receipt recovery and content binding are not authenticated authorization or a general intrinsic history audit.

## Observed operation and criticism

[OBS-005](../obs.d/OBS-005.md) records the first reviewed Git-mediated contribution; [OBS-007](../obs.d/OBS-007.md)/008 record actual reconciliation preserving authored identity and bytes; [OBS-009](../obs.d/OBS-009.md) measures the 1,610-second workflow cadence, including repeated human and CI handoffs. [OBS-010](../obs.d/OBS-010.md) records bounded separate telemetry inquiry and pinned remotes. These linked observations support or challenge different aspects of the protocol, not its universal correctness.

The owner criticized repeated authorization and merge cycles as unnecessarily painful. The ordered batch implementation is one response; its regression passed [CI 49678480465](https://github.com/dmarx/simple-substrate/actions/runs/49678480465) with ORDERED_BATCH_PUBLICATION_OK. At this inspection, live G30-to-G32 batch review is eligible in [CI 49681685205](https://github.com/dmarx/simple-substrate/actions/runs/49681685205), but no live batch publication is asserted.

A concrete discrepancy: PR [#70](https://github.com/dmarx/simple-substrate/issues/70) merged at `4ea00cb8435086f352cce53a18f2f1a0c37c155a` before the previously authorized [PR #69](https://github.com/dmarx/simple-substrate/pull/69). [#69](https://github.com/dmarx/simple-substrate/issues/69) was authorized against `372ad80f8ababa7fea03d1caac5e7ab40c1ddde3` (G29); its earlier PR replay [CI 49677531806](https://github.com/dmarx/simple-substrate/actions/runs/49677531806) used that exact target. The intervening [#70](https://github.com/dmarx/simple-substrate/issues/70) changed the implementation and runbook, but the G29 native descriptor was byte-equivalent in the inspected JSON fields. [#69](https://github.com/dmarx/simple-substrate/issues/69) merged as `6353e151bd55cadde73fde7aac7e6ba6f8b469a7`, first parent 4ea00cb..., second parent 7af5e4d5dde4589abc0433a3d7ce27f70fd50058. Its authoritative G30 snapshot digest `4c7c5e8bc50a22bd8c22226ac8b2443b03578e7c1655ad4e78edf5c6adf4cc68` equals the exact authorized candidate's digest, and post-merge checks succeeded. This establishes a preserved native result despite a mismatch with the current protocol's Git-target condition. It does not establish that the changed verifier replayed the exact transition against the actual merge parent, nor prove general compatibility or enforced authority. Preserve the original attestation; no rollback or retroactive authorization is claimed.

## Criticism and possible procedure correction (not adopted)

The current procedure treats the exact Git head as a conservative proxy for the authorization's dependencies. Whether a changed head ought to require a new human authorization is a question of policy, distinct from how the current verifier refuses an incompatible packet. It may change without changing the relevant native base, submitted bytes, intended effects or policy findings. Conversely, a changed implementation, authority configuration, source pin or verification contract can matter even if the native descriptor stays equal. The observed incident motivates inquiry into a compatibility witness that distinguishes harmless transport changes from materially changed authorization conditions. A verifier would bind the original attestation and relevant dependencies, independently replay at the actual current target, and explicitly record the compatibility result or require fresh authorization if it cannot establish equivalence. Do not silently rewrite the authorized packet or treat the incident as a general license to bypass existing checks.

Measure latency, approval/attention burden, bypass detection, stale/unknown evidence, and exact authorized effects against the current protocol. Compare ordered batch publication and a possible dependency-scoped authorization against the old protocol. Retain deliberate human review when scope, effects, policy or authority genuinely changes. The acceptance criteria of [PROP-003](../prop.d/PROP-003.md) remain Proposed and are not satisfied merely by the batch regression or this description.

## Lifecycle

This procedure has Described standing. Correct its description through correct-procedure, preserving historical material. Attach observations, concerns and proposed changes as independently addressable links. A protocol combines this procedure with at least one POLICY specifying when it applies; the policy has independent standing and is not implied by the procedure's existence. The composition identifies which procedures discharge which applicable obligations. A correction to the description does not itself change the implementation or the policy. The Git sensor may monitor the pinned specifications and implementation; its observations are not authority to revise, adopt or execute anything automatically.
