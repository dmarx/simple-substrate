# Added: DEC-007 — Add a no-new-violations tier for checks

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Proposed
- Native identity: dccc428a-c680-525f-ad13-50c49abc3bae

## After

    {
      "assertions": [
        [
          "3b81fa11-1edb-5ea9-abfa-6a00eb95fb6b",
          "urn:luria:surface:v1:relation/evidence",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ]
      ],
      "body_references": [
        "bcc4159f-10b3-5402-a636-3545f71ebe05"
      ],
      "fields": {
        "code": "DEC-007",
        "condition": "When adopting a check over a record that already violates it.",
        "evidence": [
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ],
        "status": "Proposed"
      },
      "scheme": "DECISION",
      "title": "Add a no-new-violations tier for checks"
    }

### Body (bcc4159f-10b3-5402-a636-3545f71ebe05)

Add a severity between blocking and advisory: the number of violations may fall but not rise. This lets a constraint govern new work while legacy violations are repaired, as nucleation does with a falling baseline (OBS-025). Its counterfeit is resolving one violation while adding another; compare violation sets, not only counts.
