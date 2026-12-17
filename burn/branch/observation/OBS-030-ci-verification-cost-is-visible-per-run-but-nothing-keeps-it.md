# Added: OBS-030 — CI verification cost is visible per run but nothing keeps it

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 98d63e11-cf81-5e27-bd1f-bb309d9f2652

## After

    {
      "assertions": [],
      "body_references": [
        "b0e09308-3b6a-5222-b5f7-7f33caee9f3a"
      ],
      "fields": {
        "code": "OBS-030",
        "source": "GitHub Actions REST records for project-publication runs on claude/eloquent-hawking-hickog, 2026-12-17: run 50026872282 (head 34c67ce, cancelled when superseded) and the eight latest successful runs (49981452316 to 50018537226); experiments/workflow-observability; .github/workflows/project-publication.yml",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "CI verification cost is visible per run but nothing keeps it"
    }

### Body (b0e09308-3b6a-5222-b5f7-7f33caee9f3a)

Run 50026872282 spent 472 s (10:02:23 to 10:10:15 UTC) in "Verify publication or generate candidate", then about 5 minutes in regression suites (direct publication 94 s, concurrent authoring 30 s, serialized integration 29 s, create intents 29 s, profile reconciliation 23 s, others under 20 s each) before it was cancelled at 13 minutes, during "Verify ordered batch publication and recovery". The eight latest successful runs on the same branch took from 1.5 to 13 minutes end to end. Locally, rebuilding and verifying a 44-contribution chain took about 7 minutes, consistent with OBS-013's doubled preparation.

None of this is retained. MECHANISM_TIMING reaches the job summary only in the manual --compare-live diagnostic; DIRECT_PUBLICATION_TIMING and BATCH_REVIEW_METRICS stay in logs and artifacts. The workflow-observability experiment already models these events (WORKFLOW_EVENT, per job and step, with provider times and run attempts) as a separate telemetry record, but it only replays a fixed sample of 98 events from 2026-12-15, is rebuilt in a temporary directory, and its CI rehearsal runs only when its own files change. WS-013's exit asks that routine CI cost be measured; it is not.
