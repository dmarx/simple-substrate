# Added: DEC-008 — Exemptions from checks must expire

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Proposed
- Native identity: 321bf979-a271-5ae5-8e4d-f8441e2c9779

## After

    {
      "assertions": [
        [
          "9049938a-4193-51f5-a96f-56dc797528a7",
          "urn:luria:surface:v1:relation/evidence",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ]
      ],
      "body_references": [
        "d33176a5-c1af-5ffb-a9e1-e77fd627d9ef"
      ],
      "fields": {
        "code": "DEC-008",
        "condition": "If per-entry exemptions from a check are introduced.",
        "evidence": [
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ],
        "status": "Proposed"
      },
      "scheme": "DECISION",
      "title": "Exemptions from checks must expire"
    }

### Body (d33176a5-c1af-5ffb-a9e1-e77fd627d9ef)

Every exemption names the check it answers, why, and an expiry date; an unbounded exemption is itself a violation. Nucleation found unbounded excuses silenced the finding that mattered (OBS-025).
