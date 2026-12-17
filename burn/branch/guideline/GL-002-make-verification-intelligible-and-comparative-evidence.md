# Changed: GL-002 — Make verification intelligible and comparative evidence discriminating

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Active
- Native identity: 349966a8-3a4c-50dc-b5e1-5bf3f4d97dfb

## Before

    {
      "assertions": [
        [
          "2d65782d-2355-5d1e-b022-0d1b9de7d0ad",
          "urn:luria:surface:v1:relation/evidence",
          "840f695a-b6db-46e0-a737-ff9a68a8e58d"
        ],
        [
          "564e3b10-9a03-5e35-9dc0-cb81cd85db03",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        [
          "78d36e65-2236-5996-8d8a-ceec7fe4706d",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        [
          "8ee03975-d2a6-58a3-91f3-439e07c4d08b",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "aadd2422-5d18-5d8f-8925-2aaa1e81ce30",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "dc7c0289-cfaa-5e03-99ee-a88553eac276"
      ],
      "fields": {
        "code": "GL-002",
        "condition": "When designing or modifying consequential tests, regression fixtures, experiments and comparative measurements.",
        "evidence": [
          "840f695a-b6db-46e0-a737-ff9a68a8e58d",
          "826824bf-c846-4156-8e22-439be10d7703",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Proposed"
      },
      "scheme": "GUIDELINE",
      "title": "Make verification intelligible and comparative evidence discriminating"
    }

### Body (dc7c0289-cfaa-5e03-99ee-a88553eac276)

# Make verification intelligible and comparative evidence discriminating

Explain important tests as executable accounts of the intended contract: fixture purpose, expected behavior, plausible counterfeit or regression rejected, and limitations. Link non-obvious expectations to relevant requirements or motivating defects where helpful. Characterize a reproducible discrepancy before claiming repair; use independent oracles and negative controls appropriate to the claim. For comparisons affected by environmental variance, prefer replicated paired measurements on the same worker, counterbalance/interleave where practical, retain raw observations and provenance, and report variability and scoped effects. Do not require a universal replication count. Distinguish modeled improvement from measured improvement, and a green check from the broader correctness or acceptance claim.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: GL-014@2, GL-007@2, GL-002@2; DP-004@1.

OBS-001/002/003 illustrate scoped comparison and verification; OBS-006 records a real fixture collision; OBS-009 demonstrates runner variability and coordination timing. Q2 and I2 already require differential checks, and GL-001 concerns test-only names. This guidance does not duplicate that naming convention.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.


## After

    {
      "assertions": [
        [
          "2d65782d-2355-5d1e-b022-0d1b9de7d0ad",
          "urn:luria:surface:v1:relation/evidence",
          "840f695a-b6db-46e0-a737-ff9a68a8e58d"
        ],
        [
          "564e3b10-9a03-5e35-9dc0-cb81cd85db03",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        [
          "78d36e65-2236-5996-8d8a-ceec7fe4706d",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        [
          "8ee03975-d2a6-58a3-91f3-439e07c4d08b",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "aadd2422-5d18-5d8f-8925-2aaa1e81ce30",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "dc7c0289-cfaa-5e03-99ee-a88553eac276"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "GL-002",
        "condition": "When designing or modifying consequential tests, regression fixtures, experiments and comparative measurements.",
        "evidence": [
          "840f695a-b6db-46e0-a737-ff9a68a8e58d",
          "826824bf-c846-4156-8e22-439be10d7703",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Active"
      },
      "scheme": "GUIDELINE",
      "title": "Make verification intelligible and comparative evidence discriminating"
    }

Body unchanged.
