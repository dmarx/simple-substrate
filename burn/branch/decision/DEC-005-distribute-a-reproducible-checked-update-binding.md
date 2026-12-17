# Changed: DEC-005 — Distribute a reproducible checked-update binding

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Active
- Native identity: 20c11162-4a13-4b86-91ee-bf6d054cb161

## What changed

- **code:** PROP-002 → DEC-005

## Before

    {
      "assertions": [
        [
          "70762f74-0007-4f88-ad35-5bbcd30acaba",
          "urn:luria:surface:v1:relation/depends_on",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        [
          "bf61e272-16ec-4d7a-bef4-3b7418686ab6",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ]
      ],
      "body_references": [
        "0ffe892d-4051-4aa0-b679-3ae51962669b"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. Adopted as a decision to evaluate distribution; WS-003 carries the work.",
        "code": "PROP-002",
        "condition": "Review packaging, platform test results and dependency policy; explicit owner decision.",
        "depends_on": [
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        "evidence": [
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "status": "Active"
      },
      "scheme": "DECISION",
      "title": "Distribute a reproducible checked-update binding"
    }

### Body (0ffe892d-4051-4aa0-b679-3ae51962669b)

Evaluate reproducible release artifacts for the patched binding on supported platforms and an upstream-compatible packaging strategy. Do not assume the dev-profile CI wheel is a production release.


## After

    {
      "assertions": [
        [
          "70762f74-0007-4f88-ad35-5bbcd30acaba",
          "urn:luria:surface:v1:relation/depends_on",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        [
          "bf61e272-16ec-4d7a-bef4-3b7418686ab6",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ]
      ],
      "body_references": [
        "0ffe892d-4051-4aa0-b679-3ae51962669b"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. Adopted as a decision to evaluate distribution; WS-003 carries the work.",
        "code": "DEC-005",
        "condition": "Review packaging, platform test results and dependency policy; explicit owner decision.",
        "depends_on": [
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        "evidence": [
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "status": "Active"
      },
      "scheme": "DECISION",
      "title": "Distribute a reproducible checked-update binding"
    }

Body unchanged.
