# Added: GL-010 — Derive what is authored twice; a double write is the friction to look for

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Active
- Native identity: cfbc1100-f1d2-579c-933d-d0c85b916636

## After

    {
      "assertions": [
        [
          "098bc730-28df-5a2f-bfef-f0d99f1ec0a7",
          "urn:luria:surface:v1:relation/evidence",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308"
        ],
        [
          "110df7e0-2609-52ee-8476-24f77e57b049",
          "urn:luria:surface:v1:relation/evidence",
          "2c50ae98-1b54-5d22-aa3a-d31eb3bcb349"
        ],
        [
          "1c7355de-8f17-5dc4-8df3-465bbd966d3e",
          "urn:luria:surface:v1:relation/evidence",
          "0477359d-c67a-5a3d-b7ea-15510e98bba8"
        ]
      ],
      "body_references": [
        "8bd6d361-72a5-5c31-b668-c39c3a6dcf28"
      ],
      "fields": {
        "basis": "Owner direction: \"this is an example of workflow friction being a kind of code smell we should look out for.\"",
        "code": "GL-010",
        "condition": "Whenever the same fact must be written in two places, kept in sync by hand, or repaired again.",
        "evidence": [
          "2c50ae98-1b54-5d22-aa3a-d31eb3bcb349",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308",
          "0477359d-c67a-5a3d-b7ea-15510e98bba8"
        ],
        "status": "Active"
      },
      "scheme": "GUIDELINE",
      "title": "Derive what is authored twice; a double write is the friction to look for"
    }

### Body (8bd6d361-72a5-5c31-b668-c39c3a6dcf28)

Applies DP-004 (learn from friction) to one recurring kind of friction: a hand-maintained copy of something an authoritative source already knows. When a routine step means writing the same fact twice or remembering to keep two things in sync, treat that friction as a design smell and record it when noticed, even mid-task.

Remedies, strongest first (after nucleation's design principle 2, "A hand-maintained projection of a source of truth will drift — derive it", seeded from the first Luria design): derive the copy; or guard the property rather than the list; or, if a hand list must remain, make it fail loudly rather than stale. The handoff drifted three times (OBS-018, OBS-020, OBS-027) because each repair treated the symptom while the double write that caused it went unread.
