# Added: OBS-031 — The telemetry sensor is an engineered case of nucleation's measurement ladder

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: fb640923-9424-56c5-9666-482afa77eb7f

## After

    {
      "assertions": [],
      "body_references": [
        "7600d4ad-523d-5236-a96c-e4dd5a1b2633"
      ],
      "fields": {
        "code": "OBS-031",
        "source": "dmarx/nucleation@85ec15fd678b23957ecc08ab5fdcf3549ea52a7c: record/questions.d QUESTION-285 (and its note on LEAD-048 and CASE-332), QUESTION-097; record/terms.d TERM-089, TERM-173; record/distinctions.d DISTINCTION-003",
        "status": "Observed",
        "upstream": "dmarx/nucleation QUESTION-285 (see also DISTINCTION-003, TERM-173)"
      },
      "scheme": "OBSERVATION",
      "title": "The telemetry sensor is an engineered case of nucleation's measurement ladder"
    }

### Body (7600d4ad-523d-5236-a96c-e4dd5a1b2633)

Read against INQ-001 and DEC-010, offered both ways.

1. QUESTION-285 asks what turns an interaction into a measurement, a measurement into a record that something uses, and observation into inquiry, as achievements that can come apart: relational event, measurement, stable record, use, inquiry (the criteria of discrimination change). Our CI has them apart, each built or missing separately: runs are the events; the Actions record measures (per-step durations); the stable record rung is the one missing (OBS-030: nothing outlives the run's logs); use is WS-013's bound; inquiry is INQ-001 with the salience coupling, which lets the project record change what the collector measures. QUESTION-285 notes that no source it holds shows the stable-record rung; this is a small engineered instance where that rung is added on purpose and its effect on use can be observed.
2. Its second half asks what keeps an apparatus that revises its own discriminations answerable to what it did not produce. Our candidate answer: the subjugation coupling lets the project record revise what is measured, but admission stays keyed to the provider's record (DEC-010: identities from run, attempt, job and step; conflicting payloads refused; corrections are new events), which neither record produced. The note on LEAD-048 and CASE-332 found recovery needed a self-test of each operation on known inputs; CI verification is exactly that self-test here, which is why WS-013 may cut its cost but not weaken it (HYP-002).
3. Governing by CI duration invites measurement naivety (TERM-173) in both of DISTINCTION-003's forms: Goodhart, if duration stops tracking the cost that matters (cancelled and retried runs averaged in); Campbell, if verification reorganizes around the timer, dropping or skipping checks to look faster. WS-013's "no check is weakened" guards the second; DISTINCTION-003's test (compare with an independent measure of what verification protects, such as counterfeit-rejection cases, DP-008) would guard it observably rather than by promise.
4. QUESTION-097 keeps observable distinctions apart from feasible interventions. Here the telemetry record only observes; interventions are code PRs (GL-007) evaluated against its baseline, so a finding never acts by itself.
