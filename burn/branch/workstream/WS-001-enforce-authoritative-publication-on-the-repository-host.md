# Changed: WS-001 — Enforce authoritative publication on the repository host

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Active
- Native identity: 17a01285-3f78-5fe1-bb01-fb6163c5af32

## Before

    {
      "assertions": [],
      "body_references": [
        "49a1c64b-88f5-5d1a-8cab-6ba39410a099"
      ],
      "fields": {
        "code": "WS-001",
        "exit": "An unauthorized, stale, duplicate, wrong-target or divergent integration cannot advance main through the supported path, demonstrated on a disposable repository; a retry distinguishes a staged candidate from a published receipt; what the host enforces versus the SDK is documented.",
        "priority": "P0",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0.1; reconciled at native G84",
        "status": "Proposed",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/78, https://github.com/dmarx/simple-substrate/issues/81"
      },
      "scheme": "WORKSTREAM",
      "title": "Enforce authoritative publication on the repository host"
    }

### Body (49a1c64b-88f5-5d1a-8cab-6ba39410a099)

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

## After

    {
      "assertions": [],
      "body_references": [
        "49a1c64b-88f5-5d1a-8cab-6ba39410a099"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "WS-001",
        "exit": "An unauthorized, stale, duplicate, wrong-target or divergent integration cannot advance main through the supported path, demonstrated on a disposable repository; a retry distinguishes a staged candidate from a published receipt; what the host enforces versus the SDK is documented.",
        "priority": "P0",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0.1; reconciled at native G84",
        "status": "Active",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/78, https://github.com/dmarx/simple-substrate/issues/81"
      },
      "scheme": "WORKSTREAM",
      "title": "Enforce authoritative publication on the repository host"
    }

Body unchanged.
