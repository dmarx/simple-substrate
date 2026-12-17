# Added: OBS-027 — Onboarding material drifts as the code and record change

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 2c50ae98-1b54-5d22-aa3a-d31eb3bcb349

## After

    {
      "assertions": [],
      "body_references": [
        "44dd2e6e-cd11-5883-adc2-1f4b9a40484f"
      ],
      "fields": {
        "code": "OBS-027",
        "source": "Review of docs/developer-handoff.md after #149-#151 in the Claude Code session",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "Onboarding material drifts as the code and record change"
    }

### Body (44dd2e6e-cd11-5883-adc2-1f4b9a40484f)

The handoff is deliberately a runbook, not state, with state generated elsewhere. Even so, within one session of development:

1. Its hand-maintained module map omitted the two SDK modules added that day (native_checks.py, nativize.py) and seven support scripts.
2. Its prose cites record labels and states their standing ("POL-001 is Withdrawn"); both break silently on a relabel or a standing change, the same failure as PROP-001 left in workstream bodies.
3. Its contributing steps did not mention native checks, `luria-record check` or CLI-first filing.
4. There is no short agent entry point: an agent onboards through README, the handoff and a 1,500-line generated CONTEXT.md.

This is the third occurrence of one pattern, after OBS-018 (orientation documents 56 generations behind) and OBS-020 (the front-page README). Each fix moved one kind of content to generation (state and roadmap; the README as a verified mirror), but the runbook stayed hand-written prose and keeps absorbing derivable facts. Its contributing section restates PROC-002/PROT-002 "in brief", so every procedural change is authored twice, once in the record and once in prose; the handoff was edited alongside the GL-006 and GL-007 filings for exactly that reason. The friction of that double write was the signal, and it went unread.

A stopgap guard now exists: tests/test_handoff.py fails when a module is missing from the map or a cited label no longer exists. A guard catches drift; it does not remove the double write.
