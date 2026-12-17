# Added: WS-018 — Reciprocal relay between this record and the nucleation inquiry

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Proposed
- Native identity: a9721e71-3243-50d0-9668-c2411ec6c4d2

## After

    {
      "assertions": [
        [
          "71107610-6ae7-5186-8486-8f9fbe1d741c",
          "urn:luria:surface:v1:relation/evidence",
          "478f4f31-fa85-5bcd-8f17-242314eb78af"
        ],
        [
          "e542d9be-3442-566a-9a0e-65e15bf9b757",
          "urn:luria:surface:v1:relation/evidence",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ]
      ],
      "body_references": [
        "cc6daded-9a59-51d2-bec7-1c9b7b6f5bd0"
      ],
      "fields": {
        "code": "WS-018",
        "evidence": [
          "478f4f31-fa85-5bcd-8f17-242314eb78af",
          "145aadc7-176d-57f2-92b8-2c024f81ceac"
        ],
        "exit": "Tagging covers every scheme that can carry consequential findings, not only observations; a relay step drafts the upstream entry (nucleation's own intake: a note or lead citing this record by identity) and records where it landed; nucleation can tag its entries for this record the same way, so the relay runs both directions; the advisory pending-relay check reports zero for relays older than an agreed window, or each exception carries an expiry (DEC-008).",
        "priority": "P2",
        "source": "Owner direction in the Claude Code session that converted checks to native entries.",
        "status": "Proposed"
      },
      "scheme": "WORKSTREAM",
      "title": "Reciprocal relay between this record and the nucleation inquiry"
    }

### Body (cc6daded-9a59-51d2-bec7-1c9b7b6f5bd0)

A first mechanism exists: OBSERVATION's `upstream` tag, `relayed` record, and an advisory check listing tagged but unrelayed observations. This workstream makes the relay reciprocal and less manual: agreeing the intake on each side, generating drafts from tagged entries, and relaying in both directions. Tags are not relays: the debt stays visible until the receiving inquiry has the finding.
