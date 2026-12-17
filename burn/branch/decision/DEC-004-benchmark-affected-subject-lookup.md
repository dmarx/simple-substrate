# Changed: DEC-004 — Benchmark affected-subject lookup

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Active
- Native identity: 49368207-30f5-41b8-9132-836aa1ca4fdc

## What changed

- **code:** PROP-001 → DEC-004

## Before

    {
      "assertions": [
        [
          "670a18f8-3235-48c1-b826-9ec8ee861c12",
          "urn:luria:surface:v1:relation/depends_on",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        [
          "706761dc-df57-432f-93f8-391bc6072382",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "8d860dd6-bdff-43f8-bf24-a26c7f6e4461"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. Adopted as a decision to investigate; WS-005 carries the work.",
        "code": "PROP-001",
        "condition": "Review reproducible measurements and correctness parity; explicit owner decision.",
        "depends_on": [
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        "evidence": [
          "826824bf-c846-4156-8e22-439be10d7703"
        ],
        "status": "Active"
      },
      "scheme": "DECISION",
      "title": "Benchmark affected-subject lookup"
    }

### Body (8d860dd6-bdff-43f8-bf24-a26c7f6e4461)

Investigate why the measured affected-subject discovery takes much longer than the bounded local query. Compare alternative native SPARQL join formulations on the actual assertion representation before introducing new indexes or caching.


## After

    {
      "assertions": [
        [
          "670a18f8-3235-48c1-b826-9ec8ee861c12",
          "urn:luria:surface:v1:relation/depends_on",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        [
          "706761dc-df57-432f-93f8-391bc6072382",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "8d860dd6-bdff-43f8-bf24-a26c7f6e4461"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. Adopted as a decision to investigate; WS-005 carries the work.",
        "code": "DEC-004",
        "condition": "Review reproducible measurements and correctness parity; explicit owner decision.",
        "depends_on": [
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        "evidence": [
          "826824bf-c846-4156-8e22-439be10d7703"
        ],
        "status": "Active"
      },
      "scheme": "DECISION",
      "title": "Benchmark affected-subject lookup"
    }

Body unchanged.
