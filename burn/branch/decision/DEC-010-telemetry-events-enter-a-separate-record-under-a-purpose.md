# Added: DEC-010 — Telemetry events enter a separate record under a purpose-limited append authority

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Active
- Native identity: 049e7eeb-6555-586a-851c-6f90df29d9bb

## After

    {
      "assertions": [
        [
          "8c858c4d-5f3a-527f-b1ca-b0d20ce2a9f6",
          "urn:luria:surface:v1:relation/evidence",
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ]
      ],
      "body_references": [
        "811f4f18-d177-5789-8b41-cd8d40258e2f"
      ],
      "fields": {
        "basis": "Owner direction, 2026-12-17: \"set the decision active since we're acting on it, if we want to downgrade it later we can.\"",
        "code": "DEC-010",
        "condition": "Collecting CI workflow events for measurement (INQ-001, WS-013).",
        "evidence": [
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ],
        "status": "Active"
      },
      "scheme": "DECISION",
      "title": "Telemetry events enter a separate record under a purpose-limited append authority"
    }

### Body (811f4f18-d177-5789-8b41-cd8d40258e2f)

Workflow events are admitted to a separate telemetry record, not to the project record, by an automated collector without a reviewed PR per event. The authority is limited to this purpose:

- Scope: create-only WORKFLOW_EVENT entries from provider records of completed runs (Actions REST jobs and steps) and the suites' timing lines. No other scheme, no edits, no authority over project knowledge.
- Integrity: entry and commit identities derive from the provider key (run, attempt, job, step); re-importing an identical payload is a no-op and a conflicting payload is refused, as the workflow-observability rehearsal already verifies. Provenance keeps the source URL and payload digest. Corrections are new events, never rewrites.
- Storage: the telemetry record lives outside the project record's publication path (a dedicated branch or directory with its own history), so per-event admission does not touch main's verification. Where it lives can change without changing this authority.
- Reliance: the project record never imports raw events. Findings come back as observations filed through the normal flow, citing pinned telemetry snapshots (DEC-009's citation form when it lands).

The collector itself is code and goes in a separate PR (GL-007). Downgrade to Proposed if the admission rules prove wrong in practice.
