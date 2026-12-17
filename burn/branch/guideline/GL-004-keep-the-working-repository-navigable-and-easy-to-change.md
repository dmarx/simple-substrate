# Changed: GL-004 — Keep the working repository navigable and easy to change

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Active
- Native identity: 830e4c66-7e01-590f-aa2f-fc953b3ee953

## Before

    {
      "assertions": [
        [
          "420a0f36-afa5-5a32-96e2-79cac1950710",
          "urn:luria:surface:v1:relation/evidence",
          "e79ee7aa-9245-405f-a060-08b616d08f70"
        ],
        [
          "b145bf1a-9988-5744-a3be-962b5d61bf6c",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ]
      ],
      "body_references": [
        "7ebb19ff-c49f-5c3e-b1a5-00a9c7ddec35"
      ],
      "fields": {
        "code": "GL-004",
        "condition": "During ordinary implementation, consolidation, documentation and maintenance work.",
        "evidence": [
          "e79ee7aa-9245-405f-a060-08b616d08f70",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        "status": "Proposed"
      },
      "scheme": "GUIDELINE",
      "title": "Keep the working repository navigable and easy to change"
    }

### Body (7ebb19ff-c49f-5c3e-b1a5-00a9c7ddec35)

# Keep the working repository navigable and easy to change

Treat maintainability and navigability as substantive development concerns. Consolidate redundant scaffolding, remove or reorganize obsolete implementation artifacts when their purpose is no longer justified, and update maintained references, tests and entry points. Preserve authoritative record material, exact historical evidence and reproducibility through their appropriate historical mechanisms. Distinguish maintained documentation, exploratory experiments and measured reports; do not impose a particular directory layout or delete historical fixtures just because they are old. Prefer a coherent working tree over compatibility arrangements without an identified consumer.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: DP-012@2; GL-017@1.

OBS-004 is prior workflow evidence and OBS-006 illustrates the cost of fixtures assuming an obsolete grammar; neither establishes a general repository-footprint problem. P2 already addresses consolidation; this is guidance for everyday maintenance, not authorization for bulk deletion.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.


## After

    {
      "assertions": [
        [
          "420a0f36-afa5-5a32-96e2-79cac1950710",
          "urn:luria:surface:v1:relation/evidence",
          "e79ee7aa-9245-405f-a060-08b616d08f70"
        ],
        [
          "b145bf1a-9988-5744-a3be-962b5d61bf6c",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ]
      ],
      "body_references": [
        "7ebb19ff-c49f-5c3e-b1a5-00a9c7ddec35"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "GL-004",
        "condition": "During ordinary implementation, consolidation, documentation and maintenance work.",
        "evidence": [
          "e79ee7aa-9245-405f-a060-08b616d08f70",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        "status": "Active"
      },
      "scheme": "GUIDELINE",
      "title": "Keep the working repository navigable and easy to change"
    }

Body unchanged.
