# Changed: REQ-003 — I2 — Equivalence of incremental and fresh evaluation

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** REQUIREMENT
- **Standing (after):** Active
- Native identity: 4968a93c-d8e9-58f4-8e37-9972439d7c0f

## Before

    {
      "assertions": [
        [
          "25f8bfed-270d-5f82-890a-5d8e68474b69",
          "urn:luria:surface:v1:relation/evidence",
          "840f695a-b6db-46e0-a737-ff9a68a8e58d"
        ],
        [
          "2cd1a425-fe1d-5b8a-835c-b3c6164f29a7",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "b143e86f-a9d1-5a95-9571-2f2479094652",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "4f6d79c4-fb94-577a-be09-2bd1af2f9910"
      ],
      "fields": {
        "acceptance": "Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.",
        "code": "REQ-003",
        "condition": "Exactly the existing I2 requirement scope in the pinned product requirements; no new normative conditions or reduced gates.",
        "evidence": [
          "840f695a-b6db-46e0-a737-ff9a68a8e58d",
          "826824bf-c846-4156-8e22-439be10d7703",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "source": "https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/requirements.md; row I2; existing acceptance ledger https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/acceptance.md; PROP-003 is still Proposed at authored G35.",
        "status": "Proposed"
      },
      "scheme": "REQUIREMENT",
      "title": "I2 — Equivalence of incremental and fresh evaluation"
    }

### Body (4f6d79c4-fb94-577a-be09-2bd1af2f9910)

# I2 — Equivalence of incremental and fresh evaluation

## Existing product requirement I2

Incremental results equal fresh results on the same graph/profile, including negative facts, deletions, changed reachability and changing domains.

## Existing acceptance evidence

Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.

This is a faithful proposed native representation of the existing working specification row, not an additional requirement, replacement of its stable source identifier, weakening of the acceptance gate, or judgment of fulfillment. Reconcile this representation with the source specification and PROP-003 before adoption. Preserve the existing acceptance ledger's scope and evidence; the local observation links are motivation or bounded evidence only. Issue #73 tracks general incrementality; full-query correctness alone does not demonstrate maintained-result parity.

Source: https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/requirements.md; row I2; existing acceptance ledger https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/acceptance.md; PROP-003 is still Proposed at authored G35.

Applicability: Exactly the existing I2 requirement scope in the pinned product requirements; no new normative conditions or reduced gates.

Acceptance evidence (not verdict): Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.

Standing is Proposed. Local adoption and scoped evidence of satisfaction are separate. No previously recorded standing or source authority is changed by this submission.


## After

    {
      "assertions": [
        [
          "25f8bfed-270d-5f82-890a-5d8e68474b69",
          "urn:luria:surface:v1:relation/evidence",
          "840f695a-b6db-46e0-a737-ff9a68a8e58d"
        ],
        [
          "2cd1a425-fe1d-5b8a-835c-b3c6164f29a7",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "b143e86f-a9d1-5a95-9571-2f2479094652",
          "urn:luria:surface:v1:relation/evidence",
          "826824bf-c846-4156-8e22-439be10d7703"
        ]
      ],
      "body_references": [
        "4f6d79c4-fb94-577a-be09-2bd1af2f9910"
      ],
      "fields": {
        "acceptance": "Differential test each transaction sequence against full reference evaluation; compare entire witness/result sets, including absence, repeated witnesses, edge retirement, new entities, schema changes and randomized sequences. Zero unexplained mismatches.",
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. docs/requirements.md row I2 is unchanged since the pinned source, and PROP-003 is Active.",
        "code": "REQ-003",
        "condition": "Exactly the existing I2 requirement scope in the pinned product requirements; no new normative conditions or reduced gates.",
        "evidence": [
          "840f695a-b6db-46e0-a737-ff9a68a8e58d",
          "826824bf-c846-4156-8e22-439be10d7703",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "source": "https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/requirements.md; row I2; existing acceptance ledger https://github.com/dmarx/simple-substrate/blob/5328bb07f6429e9402917583301b2bfba7f7dd21/docs/acceptance.md; PROP-003 is still Proposed at authored G35.",
        "status": "Active"
      },
      "scheme": "REQUIREMENT",
      "title": "I2 — Equivalence of incremental and fresh evaluation"
    }

Body unchanged.
