# Added: OBS-026 — Where identity lives decides whether a stale label is an identity error

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 478f4f31-fa85-5bcd-8f17-242314eb78af

## After

    {
      "assertions": [],
      "body_references": [
        "425d6aa0-f79f-5b6a-ba9d-08dc8302c882"
      ],
      "fields": {
        "code": "OBS-026",
        "source": "Check conversion (G173-G201) read against dmarx/nucleation record/questions.d/QUESTION-541.md, record/syntheses.d/SYNTHESIS-013.md and luria.yaml fail_on",
        "status": "Observed",
        "upstream": "dmarx/nucleation QUESTION-541 (see also SYNTHESIS-013)"
      },
      "scheme": "OBSERVATION",
      "title": "Where identity lives decides whether a stale label is an identity error"
    }

### Body (425d6aa0-f79f-5b6a-ba9d-08dc8302c882)

Two findings bearing on nucleation's QUESTION-541 (Open): what must stay invariant across an inquiry's representations and grammar revisions for its objects to keep their identity.

1. Nucleation stipulates identity by code, carried through renames by `formerly:` (SYNTHESIS-013, "addressability, not storage"), and blocks lingering temporary codes (`workflow-temp-codes` in `fail_on`). Here identity is the entry's UUID and the label is presentation. A former label left in prose (PROP-001 after relabelling to DEC-004) is therefore a presentation error, not an identity error, which grounds making the former-label check advisory rather than blocking, and favours citing by identity token rendered as the current label (WS-016).
2. The nativize-checks migration is a worked partial answer for one kind of object: a check keeps its identity across a grammar revision (profile JSON to native entry) when query, expectation and severity are preserved, while location and name may change. The real invariant is the set of states the check rejects, but SPARQL equivalence is undecidable in general, so the migration requires identical query text: a decidable condition strictly stronger than the invariant. In practice the invariant is replaced by a stronger checkable proxy, the safe direction of DP-4's counterfeit warning.

Weaker: replay verification demands byte-identical reproduction of the whole record, a third and strictest identity criterion; whether it says anything about individual objects is open.
