# Changed: WS-012 — Sensor and perspectival inquiry across records

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Proposed
- Native identity: 39d43e32-137d-5c2c-a77e-9a90b4a6fd4b

## What changed

- **evidence link:** added OBS-030

## Before

    {
      "assertions": [],
      "body_references": [
        "e97ba08b-28e4-58b8-8ebb-2aa4e6601361"
      ],
      "fields": {
        "code": "WS-012",
        "exit": "A real inquiry spanning two independently governed records with explicit pinned citations, handling a stale and a missing observation, recorded as native evidence for or against HYP-001.",
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P1 Record/sensor coupling; reconciled at native G84",
        "status": "Proposed",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/86"
      },
      "scheme": "WORKSTREAM",
      "title": "Sensor and perspectival inquiry across records"
    }

### Body (e97ba08b-28e4-58b8-8ebb-2aa4e6601361)

# Sensor and perspectival inquiry across records

Requirements U2–U3; HYP-001 (Proposed). Reuse bounded telemetry partitioning, offline
remote pins and explicit-reliance findings, and the now-separate SDK journal (sdk-record/) as
a second independently governed record. Test real inquiry across records, stale or missing
observations and restoration; generalize interfaces only as workloads require. No automatic
sensor authority or generic cross-record query engine.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

## After

    {
      "assertions": [
        [
          "87e24953-d2ea-5751-a79e-7f16985f529b",
          "urn:luria:surface:v1:relation/evidence",
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ]
      ],
      "body_references": [
        "e97ba08b-28e4-58b8-8ebb-2aa4e6601361"
      ],
      "fields": {
        "code": "WS-012",
        "evidence": [
          "98d63e11-cf81-5e27-bd1f-bb309d9f2652"
        ],
        "exit": "A real inquiry spanning two independently governed records with explicit pinned citations, handling a stale and a missing observation, recorded as native evidence for or against HYP-001.",
        "priority": "P1",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P1 Record/sensor coupling; reconciled at native G84",
        "status": "Proposed",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/86"
      },
      "scheme": "WORKSTREAM",
      "title": "Sensor and perspectival inquiry across records"
    }

Body unchanged.
