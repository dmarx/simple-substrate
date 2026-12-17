# Added: WS-016 — Resolve missing display labels by configured logic

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Proposed
- Native identity: 04af3433-80d1-573f-8408-8fbe14010daa

## After

    {
      "assertions": [
        [
          "795074b4-3ab2-5ba3-b8c0-27ee99b1092e",
          "urn:luria:surface:v1:relation/evidence",
          "a917381c-69c5-5672-9678-d570805fb165"
        ],
        [
          "b8787b8a-9258-5df0-8467-d4a7981bf215",
          "urn:luria:surface:v1:relation/evidence",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ],
        [
          "d8bfaa9e-fd5a-5863-9b0e-f5b3556db0d3",
          "urn:luria:surface:v1:relation/requirements",
          "067f82b1-0d5a-5bb7-9875-11f53c3d2288"
        ]
      ],
      "body_references": [
        "35d79b9d-06e9-5aea-b5c5-7b6e85e0b3a8"
      ],
      "fields": {
        "code": "WS-016",
        "evidence": [
          "145aadc7-176d-57f2-92b8-2c024f81ceac",
          "a917381c-69c5-5672-9678-d570805fb165"
        ],
        "exit": "A record or scheme configures how a null label resolves: identity (default), empty, warn or error; views and publications use the resolved label; the configured warn/error behaviour is enforced through native checks; a resolved identity is never treated as a meaningful label (the counterfeit DP-4 warns about). Body prose cites entries by identity token (for example `[[<uuid>]]`), rendered as the current resolved label in views and publications, so a relabel needs no text edit; drafting through the CLI converts a typed label into a token. Relabelling keeps the old label in a `formerly` field, and one advisory native check reports any current body that still mentions a former label (current body references only, not superseded fragments); the PROP-001/PROP-002 mentions in existing workstream bodies are resolved.",
        "priority": "P1",
        "requirements": [
          "067f82b1-0d5a-5bb7-9875-11f53c3d2288"
        ],
        "source": "Owner direction in the Claude Code session that filed DEC-003.",
        "status": "Proposed"
      },
      "scheme": "WORKSTREAM",
      "title": "Resolve missing display labels by configured logic"
    }

### Body (35d79b9d-06e9-5aea-b5c5-7b6e85e0b3a8)

Labels are optional data. When an entry has none, its display label resolves according to logic configured for the record or scheme, defaulting to the identity, with an easy switch to resolve empty, warn (softly encouraging a label) or error (requiring one). The missing-label check is already advisory.
