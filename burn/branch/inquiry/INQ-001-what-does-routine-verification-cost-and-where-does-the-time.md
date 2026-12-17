# Added: INQ-001 — What does routine verification cost, and where does the time go?

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** INQUIRY
- **Standing (after):** Specified
- Native identity: 8f4eeb00-b0eb-5041-b722-b33647b30bb7

## After

    {
      "assertions": [
        [
          "440c0cae-aae6-5a50-88f8-2a7f1ae95a62",
          "urn:luria:surface:v1:relation/perspective",
          "90c7a219-efe8-5ff5-895a-324720a11322"
        ],
        [
          "4af8f2b3-c188-52d9-aadc-1b9b697ec607",
          "urn:luria:surface:v1:relation/evidence",
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ],
        [
          "fea3fc12-2578-5385-81a3-65b919b6acda",
          "urn:luria:surface:v1:relation/evidence",
          "fb640923-9424-56c5-9666-482afa77eb7f"
        ]
      ],
      "body_references": [
        "08f67778-0487-53ec-a4c4-0dc551e61b47"
      ],
      "fields": {
        "answer_space": "Per-step durations and their trend against record size and chain length; which steps dominate; whether a change moved cost; whether cost stays within a stated bound.",
        "code": "INQ-001",
        "evaluation": "A finding counts when it names steps, runs and a comparison baseline; cancelled and retried runs are kept distinct and never silently picked or averaged.",
        "evidence": [
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652",
          "fb640923-9424-56c5-9666-482afa77eb7f"
        ],
        "interventions": "Changing the verification path (for example removing doubled preparation, OBS-013), regression selection, or caching, each compared against the collected baseline. No intervention may weaken a check (WS-013).",
        "language": "Workflow runs, attempts, jobs and steps with provider-reported start and completion times; head commit and PR; record generation and chain length; the timing lines the suites print (MECHANISM_TIMING, DIRECT_PUBLICATION_TIMING, BATCH_REVIEW_METRICS).",
        "observations": "A collector reads the Actions REST record of each completed publication run and the suites' timing lines, and appends them as WORKFLOW_EVENT entries; queries derive durations and trends.",
        "perspective": "90c7a219-efe8-5ff5-895a-324720a11322",
        "question": "How long does routine CI verification of a filing take, which steps account for the time, and does it stay bounded as the record and its chains grow?",
        "resources": "One small collector job per publication run; no extra verification work; the project record receives findings as observations, not raw events.",
        "source": "Owner formulation of 2026-12-15, preserved verbatim in the context note \"Perspectives coupled as an apparatus of inquiry\"; filed at the owner's direction on 2026-12-17",
        "status": "Specified"
      },
      "scheme": "INQUIRY",
      "title": "What does routine verification cost, and where does the time go?"
    }

### Body (08f67778-0487-53ec-a4c4-0dc551e61b47)

The CI-focused inquiry the owner identified: the telemetry record pursues it, and the project record gives it purpose through WS-013. Its first data point is OBS-030.
