# Added: GL-008 — Agents file through the luria-record CLI and SDK, and record the gaps

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Active
- Native identity: 5b4e692a-728e-50db-95c1-1059b5576a17

## After

    {
      "assertions": [
        [
          "5bbf4285-1f8e-5c56-be74-61e9fd4ed357",
          "urn:luria:surface:v1:relation/evidence",
          "c05dc7d4-b265-55f4-80f4-8f4072fd1677"
        ]
      ],
      "body_references": [
        "33a094ca-6b9d-5a19-a2d8-cfd8a853755b"
      ],
      "fields": {
        "basis": "Owner direction: \"definitely at least switch to the cli moving forward\", and file what we think should be filed (\"prioritize getting it in\").",
        "code": "GL-008",
        "condition": "Any agent authoring contributions to a Luria record.",
        "evidence": [
          "c05dc7d4-b265-55f4-80f4-8f4072fd1677"
        ],
        "status": "Active"
      },
      "scheme": "GUIDELINE",
      "title": "Agents file through the luria-record CLI and SDK, and record the gaps"
    }

### Body (33a094ca-6b9d-5a19-a2d8-cfd8a853755b)

Draft, review and apply contributions with `luria-record` (or the SDK it wraps) rather than hand-writing contribution payloads, so filing dogfoods the tooling. Where the CLI falls short, work around it and record the gap as an observation instead of bypassing the tooling silently.
