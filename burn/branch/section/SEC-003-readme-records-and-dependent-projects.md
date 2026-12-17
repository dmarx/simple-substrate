# Added: SEC-003 — README: records and dependent projects

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: 8776d2aa-e86f-58f5-8112-36073c4f0068

## After

    {
      "assertions": [
        [
          "2b4e26a8-d19f-534f-904d-3b3deefc1a3e",
          "urn:luria:surface:v1:relation/grounds",
          "7ed613b1-57d7-4a2b-ac37-e37b14e29ab7"
        ],
        [
          "483ec8b9-81f0-509c-a5a9-77b8d794fca3",
          "urn:luria:surface:v1:relation/grounds",
          "3e7f6905-65be-5c0a-aac1-d1f8088c5d8f"
        ],
        [
          "8a49268b-e4d3-557e-b579-f806c10da7db",
          "urn:luria:surface:v1:relation/grounds",
          "8f85162d-b8d5-5776-9658-977e1ec3f206"
        ]
      ],
      "body_references": [
        "6a0754f5-0d6e-5b0d-bbd9-b04693479913"
      ],
      "fields": {
        "code": "SEC-003",
        "document": "README",
        "grounds": [
          "7ed613b1-57d7-4a2b-ac37-e37b14e29ab7",
          "3e7f6905-65be-5c0a-aac1-d1f8088c5d8f",
          "8f85162d-b8d5-5776-9658-977e1ec3f206"
        ],
        "position": "0300",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: records and dependent projects"
    }

### Body (6a0754f5-0d6e-5b0d-bbd9-b04693479913)

## Records and dependent projects

The [project record](project-record/README.md) is this project's native knowledge: decisions,
requirements, observations and procedures published as an exact Simple Substrate snapshot
and verified in CI. The [independent Luria SDK journal](sdk-record/README.md) records
SDK-specific design rationale and future extraction work.

For projects building on the SDK, see [configuring dependent authoring and composition
guards](docs/dependent-authoring.md) for prerequisite declarations, profile validation and
ordered publication. For a human-readable view of the accepted record, see the
[record publication guide](docs/human-record.md) (GitHub Pages / offline preview).
