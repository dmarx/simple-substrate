# Added: WS-017 — Agent toolkit mediating access to the record

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Proposed
- Native identity: b91d27e2-e870-5b1f-8d06-6378a5964f05

## After

    {
      "assertions": [
        [
          "1708e903-73a8-53a1-8547-433824425fed",
          "urn:luria:surface:v1:relation/evidence",
          "c05dc7d4-b265-55f4-80f4-8f4072fd1677"
        ]
      ],
      "body_references": [
        "a88d23de-3fe3-5444-9268-84322b705faf"
      ],
      "fields": {
        "code": "WS-017",
        "evidence": [
          "c05dc7d4-b265-55f4-80f4-8f4072fd1677"
        ],
        "exit": "An MCP server or toolkit exposes read, draft, review and publication-preparation operations over the CLI/SDK; agents file without hand-written payloads or temporary files; the gaps in OBS-024 are closed or recorded as declined.",
        "priority": "P2",
        "source": "Owner idea in the Claude Code session that filed DEC-003 (\"maybe we should add a MCP/toolkit\").",
        "status": "Proposed"
      },
      "scheme": "WORKSTREAM",
      "title": "Agent toolkit mediating access to the record"
    }

### Body (a88d23de-3fe3-5444-9268-84322b705faf)

Mediate agent access to the record through a toolkit built on the CLI/SDK, so agents dogfood the tooling and cannot bypass it.
