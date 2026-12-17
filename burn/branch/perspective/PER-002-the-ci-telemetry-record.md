# Added: PER-002 — The CI telemetry record

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** PERSPECTIVE
- **Standing (after):** Described
- Native identity: 90c7a219-efe8-5ff5-895a-324720a11322

## After

    {
      "assertions": [
        [
          "03323544-221b-53b5-9aec-9cbeadaecc02",
          "urn:luria:surface:v1:relation/evidence",
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ]
      ],
      "body_references": [
        "2a40e502-b5ff-5a49-9262-1a48a7fc6630"
      ],
      "fields": {
        "carrier": "A separate record holding WORKFLOW_EVENT entries (experiments/workflow-observability), today a rehearsal rebuilt per run; to become persistent under DEC-010",
        "code": "PER-002",
        "evidence": [
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ],
        "organization": "Collects provider-reported workflow events (jobs, steps, attempts, times) under its own profile and history, and exposes cadence and cost distinctions by query; what it collects and reports is shaped by the questions the project record poses.",
        "sense": "organizational",
        "source": "Owner formulation of 2026-12-15, preserved verbatim in the context note \"Perspectives coupled as an apparatus of inquiry\"; filed at the owner's direction on 2026-12-17",
        "status": "Described"
      },
      "scheme": "PERSPECTIVE",
      "title": "The CI telemetry record"
    }

### Body (2a40e502-b5ff-5a49-9262-1a48a7fc6630)

The sensor perspective: a record that attends to the CI workflow and comprises a CI-focused inquiry of its own. It keeps its own evidence admission and history; the project record cites it with pinned references rather than absorbing its events.
