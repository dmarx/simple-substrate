# Added: SEC-002 — README: where to start

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: c8b50a1a-64bd-5f9d-89fd-11afd8b2b3a5

## After

    {
      "assertions": [
        [
          "3534c88e-040d-54dc-8853-be6ec903282f",
          "urn:luria:surface:v1:relation/grounds",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308"
        ],
        [
          "5ad449d0-888d-55e2-b38e-682b6c890c45",
          "urn:luria:surface:v1:relation/grounds",
          "d21172d6-1f80-5da3-99e0-ae3d56901510"
        ],
        [
          "77c17e21-6f2a-5c22-b6cf-2efcd9578a30",
          "urn:luria:surface:v1:relation/grounds",
          "26a12058-8d53-5819-8432-9c3be99bffb4"
        ],
        [
          "dcedafce-fe82-51da-837a-139fab9832c1",
          "urn:luria:surface:v1:relation/grounds",
          "bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
        ]
      ],
      "body_references": [
        "b98ee0d9-c1e4-53d0-a4e0-7977b4df5a36"
      ],
      "fields": {
        "code": "SEC-002",
        "document": "README",
        "grounds": [
          "bbe766ab-85d4-548f-be0f-361e0e1e4bc3",
          "26a12058-8d53-5819-8432-9c3be99bffb4",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308",
          "d21172d6-1f80-5da3-99e0-ae3d56901510"
        ],
        "position": "0200",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: where to start"
    }

### Body (b98ee0d9-c1e4-53d0-a4e0-7977b4df5a36)

## Start here

- [Product vision and requirements](docs/requirements.md) describes what we are building and
  how to judge it. Native transcription of the requirements is in progress.
- [Record state](project-record/baseline/STATE.md) and the [roadmap](project-record/baseline/ROADMAP.md)
  are generated from the native project record on every publication: adopted commitments,
  entries awaiting a standing decision, and open workstreams by priority.
- [Developer handoff](docs/developer-handoff.md) explains how to install, test and file knowledge.
- [Acceptance and implementation gaps](docs/acceptance.md) records evidence against each
  requirement. It is hand-maintained; check the generation it states before relying on it.
