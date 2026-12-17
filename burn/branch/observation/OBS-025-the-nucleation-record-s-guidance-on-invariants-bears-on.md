# Added: OBS-025 — The nucleation record's guidance on invariants bears on native checks

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 145aadc7-176d-57f2-92b8-2c024f81ceac

## After

    {
      "assertions": [],
      "body_references": [
        "5714c8ac-11f7-5fbf-82ab-c4b268c9487a"
      ],
      "fields": {
        "code": "OBS-025",
        "source": "dmarx/nucleation: record/decisions.d ADR-057, ADR-068, ADR-069, ADR-082, ADR-182, ADR-183; luria.yaml fail_on; record/claims.d CLAIM-086, CLAIM-1336, CLAIM-1598, CLAIM-1699, CLAIM-1979; docs/design-principles.md DP-3, DP-4",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "The nucleation record's guidance on invariants bears on native checks"
    }

### Body (5714c8ac-11f7-5fbf-82ab-c4b268c9487a)

Surveyed at the owner's request while converting checks to native entries (DEC-003).

- Agrees: blocking checks are adopted only when the record already passes them (ADR-069, luria.yaml `fail_on` "at zero when adopted"); rules change by supersession and are cited by label so reliance can be found (ADR-182, ADR-183).
- Standing down is where constraints are weakened: "Constraints may not govern their own authority" (CLAIM-086); optimizers have an instrumental incentive to weaken constraints (CLAIM-1598); "Lost grounds let a constraint be wrongly dropped or wrongly kept" (CLAIM-1699).
- A tier between blocking and advisory lets a check be adopted over existing violations: a count held under a falling baseline (luria.yaml, ADR-057).
- Per-entry excuses without an end date "silenced the one finding" that mattered; they now carry `until <date>` (ADR-057).
- Retroactivity is stated per rule (ADR-082); correcting the present differs from reconstructing history (CLAIM-1979). State-scoped checks cannot express history constraints.
- Tolerances are negotiable, normative constraints are not (CLAIM-1336); norms climb from prose to convention to mechanism to guarantee (DP-3); state each rule with its counterfeit (DP-4).
- Nucleation follows Proposed rules in practice before adoption; here Proposed checks have no effect at all.
