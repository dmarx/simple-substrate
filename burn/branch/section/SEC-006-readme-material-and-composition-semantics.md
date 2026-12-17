# Added: SEC-006 — README: material and composition semantics

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: 2873b788-bbe0-5b11-86d9-d722838e4c6b

## After

    {
      "assertions": [
        [
          "09fdae7f-ddeb-597b-8f7e-51e4af3f619e",
          "urn:luria:surface:v1:relation/grounds",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        [
          "9d738dad-b896-594b-9daf-1a59e6c0b239",
          "urn:luria:surface:v1:relation/grounds",
          "082cd110-4d74-5107-9e9b-27243c9dbc90"
        ],
        [
          "bf6da837-680d-5b66-878d-bd8889221fce",
          "urn:luria:surface:v1:relation/grounds",
          "cab3b5b0-a685-4405-abe9-387443bd049e"
        ]
      ],
      "body_references": [
        "dcc286bf-33cb-5ce6-b6cc-e8b3ec47a42f"
      ],
      "fields": {
        "code": "SEC-006",
        "document": "README",
        "grounds": [
          "082cd110-4d74-5107-9e9b-27243c9dbc90",
          "cab3b5b0-a685-4405-abe9-387443bd049e",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ],
        "position": "0600",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current"
      },
      "scheme": "SECTION",
      "title": "README: material and composition semantics"
    }

### Body (dcc286bf-33cb-5ce6-b6cc-e8b3ec47a42f)

A fragment is independently addressable; compositions are optional.
`tx.replace(document, start, end, parts)` revises the current composition,
preserving untouched occurrences and generating exact immediate origins
for split or copied ranges. Pinned references remain unchanged.
Graph and material writes commit together. Native SPARQL reads committed
state; structured reads see staged state. No interactive candidate SPARQL;
final-state native checks are described below.

See [architecture](docs/architecture.md) for the design. API and storage format
are provisional. Prior unmerged draft database formats are not supported by v3.
No code from the independent experimental branches is required.
