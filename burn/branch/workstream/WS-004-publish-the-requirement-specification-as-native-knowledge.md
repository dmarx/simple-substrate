# Changed: WS-004 — Publish the requirement specification as native knowledge

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Active
- Native identity: d21172d6-1f80-5da3-99e0-ae3d56901510

## Before

    {
      "assertions": [
        [
          "9664dfd0-8d10-5d09-9124-34acf820e313",
          "urn:luria:surface:v1:relation/goals",
          "f795e183-69c2-5c8a-842d-921f72e14166"
        ]
      ],
      "body_references": [
        "3f6ed055-d0fe-5ac5-96c0-1c33ec4fd0c3"
      ],
      "fields": {
        "code": "WS-004",
        "exit": "Every requirement ID in docs/requirements.md has a published native REQUIREMENT entry or a recorded reason for omission; no stale requirement intent remains in submitted/; workstreams link the requirements they address.",
        "goals": [
          "f795e183-69c2-5c8a-842d-921f72e14166"
        ],
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § Where we are; Start here; reconciled at native G84",
        "status": "Proposed",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/94, https://github.com/dmarx/simple-substrate/issues/99"
      },
      "scheme": "WORKSTREAM",
      "title": "Publish the requirement specification as native knowledge"
    }

### Body (3f6ed055-d0fe-5ac5-96c0-1c33ec4fd0c3)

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

## After

    {
      "assertions": [
        [
          "9664dfd0-8d10-5d09-9124-34acf820e313",
          "urn:luria:surface:v1:relation/goals",
          "f795e183-69c2-5c8a-842d-921f72e14166"
        ]
      ],
      "body_references": [
        "3f6ed055-d0fe-5ac5-96c0-1c33ec4fd0c3"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. In progress (requirement transcription).",
        "code": "WS-004",
        "exit": "Every requirement ID in docs/requirements.md has a published native REQUIREMENT entry or a recorded reason for omission; no stale requirement intent remains in submitted/; workstreams link the requirements they address.",
        "goals": [
          "f795e183-69c2-5c8a-842d-921f72e14166"
        ],
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § Where we are; Start here; reconciled at native G84",
        "status": "Active",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/94, https://github.com/dmarx/simple-substrate/issues/99"
      },
      "scheme": "WORKSTREAM",
      "title": "Publish the requirement specification as native knowledge"
    }

Body unchanged.
