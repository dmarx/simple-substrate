# Changed: DP-008 — Accept only checks that reject the counterfeit

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** PRINCIPLE
- **Standing (after):** Active
- Native identity: 431400b3-1671-5073-9360-fcd297139f9b

## Before

    {
      "assertions": [
        [
          "0b07b538-ebf2-5960-b5f8-b3a7bab87c01",
          "urn:luria:surface:v1:relation/evidence",
          "0db5c85a-10ba-52bf-aa2f-a94f7ce255a2"
        ],
        [
          "742c28ee-61a4-5230-bd5f-721c6b426e2c",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "c067bfa3-87a3-5892-9d42-c12c2fb86795",
          "urn:luria:surface:v1:relation/evidence",
          "0e485ce1-d756-5503-b225-59acfc3249e6"
        ]
      ],
      "body_references": [
        "dee98e5f-4116-5474-b732-3a8617b71d9d"
      ],
      "fields": {
        "code": "DP-008",
        "condition": "Designing or changing verification, tests, incremental evaluation and claimed correctness.",
        "evidence": [
          "0e485ce1-d756-5503-b225-59acfc3249e6",
          "0db5c85a-10ba-52bf-aa2f-a94f7ce255a2",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "status": "Proposed"
      },
      "scheme": "PRINCIPLE",
      "title": "Accept only checks that reject the counterfeit"
    }

### Body (dee98e5f-4116-5474-b732-3a8617b71d9d)

# Accept only checks that reject the counterfeit

## Local interpretation and scope

For #73 and #97: test expected refusal and deliberately counterfeit behavior; independent answer/witness sets where shared evaluator defects matter. Full-evaluation parity does not alone prove query correctness. Apply with proportionality and retain limits. POL-002 and GL-002 complement this principle rather than replace it.

## Retained predecessor material (verbatim composition)


## Accept only checks that reject the counterfeit

A green test is evidence about a specific exercised behavior, not proof of the project. Deliberately break a new guard and verify that it catches. For incremental maintenance, compare complete outputs after additions, retractions, empty-result changes and reopen against an independent evaluator or full rebuild. A matching count alone cannot establish equality. Record the falsifying case and the scope of the test.


## Provenance and limits

Luria Substrate DP-004@1, permanent source UUID dca5e000-0000-4000-8000-000000000051, last revision transaction 1, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT (local adaptation and synthesis); revision actor: ChatGPT (bootstrap, at dmarx's request); predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-dca5e000-0000-4000-8000-000000000051.html.

Source fragments and occurrence identifiers: dca5e000-0000-4000-8000-00000000004f / dca5e000-0000-4000-8000-000000000050 [0, 469). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.

## After

    {
      "assertions": [
        [
          "0b07b538-ebf2-5960-b5f8-b3a7bab87c01",
          "urn:luria:surface:v1:relation/evidence",
          "0db5c85a-10ba-52bf-aa2f-a94f7ce255a2"
        ],
        [
          "742c28ee-61a4-5230-bd5f-721c6b426e2c",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "c067bfa3-87a3-5892-9d42-c12c2fb86795",
          "urn:luria:surface:v1:relation/evidence",
          "0e485ce1-d756-5503-b225-59acfc3249e6"
        ]
      ],
      "body_references": [
        "dee98e5f-4116-5474-b732-3a8617b71d9d"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "DP-008",
        "condition": "Designing or changing verification, tests, incremental evaluation and claimed correctness.",
        "evidence": [
          "0e485ce1-d756-5503-b225-59acfc3249e6",
          "0db5c85a-10ba-52bf-aa2f-a94f7ce255a2",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        "status": "Active"
      },
      "scheme": "PRINCIPLE",
      "title": "Accept only checks that reject the counterfeit"
    }

Body unchanged.
