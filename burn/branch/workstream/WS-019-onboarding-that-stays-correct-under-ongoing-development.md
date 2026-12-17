# Added: WS-019 — Onboarding that stays correct under ongoing development

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Proposed
- Native identity: 05230a07-3467-59d9-a0d7-44205a3f5854

## After

    {
      "assertions": [
        [
          "98eecf7c-1659-5a1e-a72b-602d6abac65a",
          "urn:luria:surface:v1:relation/evidence",
          "0477359d-c67a-5a3d-b7ea-15510e98bba8"
        ],
        [
          "d5f7ade7-dab7-5140-b2ea-0d2ad169beb1",
          "urn:luria:surface:v1:relation/evidence",
          "2c50ae98-1b54-5d22-aa3a-d31eb3bcb349"
        ],
        [
          "d93f33a6-c4bf-5f0c-94fb-7c313f0743b8",
          "urn:luria:surface:v1:relation/evidence",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308"
        ]
      ],
      "body_references": [
        "e8f44030-da97-52fd-8281-fb426cb9fc44"
      ],
      "fields": {
        "code": "WS-019",
        "evidence": [
          "2c50ae98-1b54-5d22-aa3a-d31eb3bcb349",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308",
          "0477359d-c67a-5a3d-b7ea-15510e98bba8"
        ],
        "exit": "Nothing in onboarding material is authored twice. The contributing procedure is rendered from the native procedure, protocol and guideline entries rather than restated; the module map is generated from module docstrings; entry standing is linked to generated documents, never restated; cited labels become identity tokens (WS-016). What cannot be generated is guarded (tests/test_handoff.py; CLI commands named in the runbook checked against the parser). A short generated agent briefing, mirrored to a root AGENTS.md through publication.json, lists Active guidelines and policies and current priorities with links into the generated documents. Experiment READMEs that describe superseded interfaces are marked historical.",
        "priority": "P1",
        "source": "Owner direction: \"revisit our onboarding material and look for opportunities to make it more robust to ongoing development\".",
        "status": "Proposed"
      },
      "scheme": "WORKSTREAM",
      "title": "Onboarding that stays correct under ongoing development"
    }

### Body (e8f44030-da97-52fd-8281-fb426cb9fc44)

Onboarding fails quietly: stale prose is read and trusted. Move each kind of onboarding fact up the ladder from prose to a guard or generation, so drift fails a check instead of a newcomer.
