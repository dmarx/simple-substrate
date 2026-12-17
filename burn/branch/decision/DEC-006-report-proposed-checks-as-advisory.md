# Added: DEC-006 — Report Proposed checks as advisory

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Proposed
- Native identity: 34aec13d-912a-5f68-857c-7f1dc989372e

## After

    {
      "assertions": [
        [
          "0e74b0e4-6e9d-5c74-9b6a-80878b40bb90",
          "urn:luria:surface:v1:relation/evidence",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ]
      ],
      "body_references": [
        "79295e95-ffbb-5b0a-b010-187b3731f294"
      ],
      "fields": {
        "code": "DEC-006",
        "condition": "When a check entry is Proposed rather than Active.",
        "evidence": [
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ],
        "status": "Proposed"
      },
      "scheme": "DECISION",
      "title": "Report Proposed checks as advisory"
    }

### Body (79295e95-ffbb-5b0a-b010-187b3731f294)

Evaluate Proposed check entries on every candidate and report them as advisory, so a proposed constraint is visible before adoption instead of having no effect. Adoption still makes it blocking (or advisory) as defined. Nucleation follows Proposed rules in practice (OBS-025).
