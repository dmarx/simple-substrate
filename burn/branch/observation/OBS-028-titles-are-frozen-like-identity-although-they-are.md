# Added: OBS-028 — Titles are frozen like identity although they are presentation like labels

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 21efffaa-e7ff-56b3-a6b3-2749ac5dd292

## After

    {
      "assertions": [],
      "body_references": [
        "4d28bd58-93dd-50ef-9a63-a32b68b0ff33"
      ],
      "fields": {
        "code": "OBS-028",
        "source": "Attempt to rephrase DP-004's title in the Claude Code session; luria_sdk/runtime.py create staging",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "Titles are frozen like identity although they are presentation like labels"
    }

### Body (4d28bd58-93dd-50ef-9a63-a32b68b0ff33)

Labels are an ordinary profile-declared field (`code`): set-field actions can set or reallocate them, so relabelling PROP-001 to DEC-004 was a plain data change. Titles are a reserved predicate (`sf:title`) written once at create beside scheme and body; they are not in the field catalog, so no action can change one, and unlike bodies they have no revision path. Rephrasing an Active principle's title (DP-004) therefore needs either supersession, which misrepresents a wording change as a change of meaning, or new SDK machinery.\n\nNothing depends on titles being stable: identity is the UUID, and generated documents and burn previews read the current title. Nucleation's QUESTION-541 asks whether a claim's revised title is the same claim; here the answer is yes by construction. The asymmetry is an accident of the kernel, and another instance of friction marking a design smell (GL-010).
