# Changed: DP-006 — Keep distinctions that can disagree

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** PRINCIPLE
- **Standing (after):** Active
- Native identity: 0a2d01bd-8b09-53d4-b2ce-5f06b0add5ec

## Before

    {
      "assertions": [
        [
          "2a4739ab-3daf-5746-bb99-14ef85fb169d",
          "urn:luria:surface:v1:relation/evidence",
          "a2ed21e4-aaeb-554f-83be-46361cb2c102"
        ],
        [
          "39137045-a08a-5dcd-9c2f-5b14c7f24f99",
          "urn:luria:surface:v1:relation/evidence",
          "1715b5e0-c295-5062-b7bc-35b8e2e549a4"
        ],
        [
          "57547ab5-0a01-5554-a32a-be37557a555c",
          "urn:luria:surface:v1:relation/evidence",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ],
        [
          "5964452a-3cf2-5890-bf9c-c32c80da9df5",
          "urn:luria:surface:v1:relation/evidence",
          "2fc19ac0-9fc4-5bff-bab1-5fdea7dbeaff"
        ]
      ],
      "body_references": [
        "d5086c42-61c8-5898-8070-4f855a274321"
      ],
      "fields": {
        "code": "DP-006",
        "condition": "Organizing or correcting knowledge, choosing ontology, and designing interfaces that conflate independently evolving concerns.",
        "evidence": [
          "2fc19ac0-9fc4-5bff-bab1-5fdea7dbeaff",
          "1715b5e0-c295-5062-b7bc-35b8e2e549a4",
          "a2ed21e4-aaeb-554f-83be-46361cb2c102",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ],
        "status": "Proposed"
      },
      "scheme": "PRINCIPLE",
      "title": "Keep distinctions that can disagree"
    }

### Body (d5086c42-61c8-5898-8070-4f855a274321)

# Keep distinctions that can disagree

## Local interpretation and scope

For reclassification (#91), portfolio/assessments (#94), and the owner’s approval-vs-physical-batching correction (#101), preserve distinct meanings and lifetimes when foreseeable corrections could separate them. Avoid treating equal current outputs as equivalence of the underlying meanings. Reuse DP-003's practical addressability and DP-001's demonstrated need to bound proliferation.

## Retained predecessor material (verbatim composition)


## Keep distinctions that can disagree

Separate assertions when their standing, identity, rationale, or lifetime can diverge. A paragraph can carry several claims; a text span is not automatically the claim it expresses. A field that needs two meanings or an edge whose explanation must identify which half of its target matters signals a missing distinction. Model that distinction before hiding it in prose.

A further test is correction safety: preserve independently distinguishable premises or assertions when a foreseeable correction could separate them, even if their current query consequences agree. Nucleation CLAIM-1427@3 establishes the precise criterion for declared deterministic correction and query families; it does not require retaining every conceivable distinction. DP-014 supplies addressability at the granularity of such distinctions.


## Provenance and limits

Luria Substrate DP-005@2, permanent source UUID dca5e000-0000-4000-8000-000000000057, last revision transaction 57, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis), ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000057.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-000000000055 / dca5e000-0000-4000-8000-000000000056 [0, 412); 2691a3e3-388e-4687-a922-c18a1f204886 / 1d37fcd0-9b6c-4b82-b81a-617bd4dbd86f [0, 448). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.

## After

    {
      "assertions": [
        [
          "2a4739ab-3daf-5746-bb99-14ef85fb169d",
          "urn:luria:surface:v1:relation/evidence",
          "a2ed21e4-aaeb-554f-83be-46361cb2c102"
        ],
        [
          "39137045-a08a-5dcd-9c2f-5b14c7f24f99",
          "urn:luria:surface:v1:relation/evidence",
          "1715b5e0-c295-5062-b7bc-35b8e2e549a4"
        ],
        [
          "57547ab5-0a01-5554-a32a-be37557a555c",
          "urn:luria:surface:v1:relation/evidence",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ],
        [
          "5964452a-3cf2-5890-bf9c-c32c80da9df5",
          "urn:luria:surface:v1:relation/evidence",
          "2fc19ac0-9fc4-5bff-bab1-5fdea7dbeaff"
        ]
      ],
      "body_references": [
        "d5086c42-61c8-5898-8070-4f855a274321"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "DP-006",
        "condition": "Organizing or correcting knowledge, choosing ontology, and designing interfaces that conflate independently evolving concerns.",
        "evidence": [
          "2fc19ac0-9fc4-5bff-bab1-5fdea7dbeaff",
          "1715b5e0-c295-5062-b7bc-35b8e2e549a4",
          "a2ed21e4-aaeb-554f-83be-46361cb2c102",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ],
        "status": "Active"
      },
      "scheme": "PRINCIPLE",
      "title": "Keep distinctions that can disagree"
    }

Body unchanged.
