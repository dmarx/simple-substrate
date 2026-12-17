# Changed: WS-013 — Bounded publication cost and inbox retirement

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Active
- Native identity: 4b0e5783-6952-533f-9bc3-61e3cc6d3e28

## What changed

- **evidence link:** added OBS-030

## Before

    {
      "assertions": [],
      "body_references": [
        "e7ae395b-b8b6-59cf-996a-57caf130096d"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. In flight under #120.",
        "code": "WS-013",
        "exit": "Ordinary filing needs one PR with no inbox step, routine CI cost is measured and bounded, and no check is weakened; legacy paths remain only for historical replay.",
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0 and P2 (publication automation); reconciled at native G84",
        "status": "Active",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/87, https://github.com/dmarx/simple-substrate/issues/101, https://github.com/dmarx/simple-substrate/issues/120"
      },
      "scheme": "WORKSTREAM",
      "title": "Bounded publication cost and inbox retirement"
    }

### Body (e7ae395b-b8b6-59cf-996a-57caf130096d)

# Bounded publication cost and inbox retirement

In flight under #120 after POL-001 was withdrawn. Direct filing replaced mandatory
authorization; make the remaining persistent inbox, speculative advisory review and
arbitrary staging ceilings opt-in or remove them, and keep per-filing CI cost proportional to
the change without weakening exact replay. Generated orientation documents (STATE.md,
ROADMAP.md) remove the hand-maintained state that previously drifted.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

## After

    {
      "assertions": [
        [
          "a329b8ab-820c-5f73-8398-42f646defdb2",
          "urn:luria:surface:v1:relation/evidence",
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ]
      ],
      "body_references": [
        "e7ae395b-b8b6-59cf-996a-57caf130096d"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. In flight under #120.",
        "code": "WS-013",
        "evidence": [
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ],
        "exit": "Ordinary filing needs one PR with no inbox step, routine CI cost is measured and bounded, and no check is weakened; legacy paths remain only for historical replay.",
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0 and P2 (publication automation); reconciled at native G84",
        "status": "Active",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/87, https://github.com/dmarx/simple-substrate/issues/101, https://github.com/dmarx/simple-substrate/issues/120"
      },
      "scheme": "WORKSTREAM",
      "title": "Bounded publication cost and inbox retirement"
    }

Body unchanged.
