# Changed: POL-002 — Steward verification capability independently of utilization

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** POLICY
- **Standing (after):** Active
- Native identity: 5713c05e-8af6-50a3-b337-92b330595778

## Before

    {
      "assertions": [
        [
          "9874108b-e198-5eff-92f6-f4f0b2a262b4",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        [
          "c75239b4-9a58-54e8-b43c-c4f572f3fffe",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "d0760be3-5876-5f13-8f74-a4ca4ec4b103",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ]
      ],
      "body_references": [
        "451e0b3d-eac7-500b-892d-ae56dde8a49a"
      ],
      "fields": {
        "code": "POL-002",
        "condition": "When modifying checks, test suites, verification cadence, CI, or other fault-detection arrangements.",
        "evidence": [
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Proposed"
      },
      "scheme": "POLICY",
      "title": "Steward verification capability independently of utilization"
    }

### Body (451e0b3d-eac7-500b-892d-ae56dde8a49a)

# Steward verification capability independently of utilization

Distinguish the capability to detect consequential faults from the tests, tools and schedule that implement it. In a candidate reduction identify protected behavior, rare consequential failures, independence, recovery and scope; establish adequate replacement, obsolete purpose or explicitly reviewed residual risk before retiring protection. Retain proportionate evidence of actual detection, challenged expectations, controls, redundancy and unexercised scope; do not treat a passing run, absence of failures or high cost as proof of dispensability. Measurements inform judgment and do not automatically authorize retirement. Compare lifecycle cost, detection latency, replacement effort and restoration; preserve negative and inconclusive results. Seek short reliable feedback without unexamined loss of confidence. This neither mandates retaining every test nor prescribes a test-inventory system.

## Grounding and adaptation

Predecessor source: Luria Substrate journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; verified publication build https://github.com/dmarx/luria-substrate/actions/runs/49214851100 (human-record artifact 16718935034), https://dmarx.github.io/luria-substrate/onboarding.html and https://dmarx.github.io/luria-substrate/style-guide.html. Verification commitments also appear at https://dmarx.github.io/luria-substrate/verification-stewardship.html. Source addresses below refer to the pinned publication, not standing transferred automatically.

Source commitments: REQ-024@2, REQ-044–047@1; DP-004@1, GL-016@1.

OBS-003 is checked-update evidence, OBS-006 a real regression/correct refusal and OBS-009 the measured latency baseline. #87 is the immediate consumer. I2/I4/A3/A4 already specify correctness and authorization; this adds stewardship of verification capacity.

Local standing is Proposed until a configured, explicitly authorized adoption transition. The predecessor's standing, source provenance and local observation links are not local adoption or proof of fulfillment. No new kernel contract, schema, procedure or mandatory verification is implied.


## After

    {
      "assertions": [
        [
          "9874108b-e198-5eff-92f6-f4f0b2a262b4",
          "urn:luria:surface:v1:relation/evidence",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b"
        ],
        [
          "c75239b4-9a58-54e8-b43c-c4f572f3fffe",
          "urn:luria:surface:v1:relation/evidence",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "d0760be3-5876-5f13-8f74-a4ca4ec4b103",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ]
      ],
      "body_references": [
        "451e0b3d-eac7-500b-892d-ae56dde8a49a"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "POL-002",
        "condition": "When modifying checks, test suites, verification cadence, CI, or other fault-detection arrangements.",
        "evidence": [
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13",
          "f4cb0ce2-4786-5133-88c3-070c6f069c7b",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Active"
      },
      "scheme": "POLICY",
      "title": "Steward verification capability independently of utilization"
    }

Body unchanged.
