# Changed: WS-003 — Reproducible developer baseline and checked-update distribution

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** WORKSTREAM
- **Standing (after):** Active
- Native identity: 6b033051-22ab-52f4-b667-cc36b61edd02

## Before

    {
      "assertions": [],
      "body_references": [
        "632d68f6-332a-5be6-a8f4-246b7b8ffc84"
      ],
      "fields": {
        "code": "WS-003",
        "exit": "A new developer restores, inspects, drafts, reviews and stages from a clean checkout without hidden dependencies and reproduces the kernel and publication regressions; the checked-update binding is identifiable by more than its version string and available beyond CI artifact expiry.",
        "priority": "P0",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0.3 and P1 Packaging; reconciled at native G84",
        "status": "Proposed",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/82"
      },
      "scheme": "WORKSTREAM",
      "title": "Reproducible developer baseline and checked-update distribution"
    }

### Body (632d68f6-332a-5be6-a8f4-246b7b8ffc84)

# Reproducible developer baseline and checked-update distribution

Requirements P1–P2; PROP-002 (Proposed). The patched PyOxigraph binding has the same
version string as stock 0.5.14. Publication CI pins a verified Linux wheel artifact (run
49430898424, manylinux_2_38, expiring 2027-03-15); there is no supported release, no
non-Linux build and no upgrade path. The developer handoff now documents installing that
prebuilt wheel and running every regression.

Next: decide supported platforms, fork distribution or an upstream checked-update path, wheel
integrity and provenance, and artifact longevity beyond CI retention. Resolve any legacy
experiment wrapper regressions rather than adding another runtime.

_Transcribed from the hand-maintained roadmap; reconciled at native G84 (2026-12-17). Filed Proposed._

## After

    {
      "assertions": [],
      "body_references": [
        "632d68f6-332a-5be6-a8f4-246b7b8ffc84"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision.",
        "code": "WS-003",
        "exit": "A new developer restores, inspects, drafts, reviews and stages from a clean checkout without hidden dependencies and reproduces the kernel and publication regressions; the checked-update binding is identifiable by more than its version string and available beyond CI artifact expiry.",
        "priority": "P0",
        "source": "https://github.com/dmarx/simple-substrate/blob/75086773f835f1f5be1821db439963eee606e06c/docs/roadmap.md § P0.3 and P1 Packaging; reconciled at native G84",
        "status": "Active",
        "tracking": "https://github.com/dmarx/simple-substrate/issues/82"
      },
      "scheme": "WORKSTREAM",
      "title": "Reproducible developer baseline and checked-update distribution"
    }

Body unchanged.
