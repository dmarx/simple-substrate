# Branch native state

**Disposable native snapshot comparison — not a publication verdict.**

- Before: G173 / 68f60772-8e33-5916-b533-2aea1b5e949d / snapshot 22116a324262f698da68c984d13a9c9a6c1b67208c9cd7dccbb463480d6e959c
- After: G206 / 3da9a443-1677-5081-8057-2f8d58c9d9a1 / snapshot 8e2a9f9ff276e9e285d0d476d034a65741db47b6cc75b42f5ae30cbab11fee32

## CHECK

- [Added: CHK-001](check/CHK-001-every-entry-carries-a-display-label.md) — Every entry carries a display label
- [Added: CHK-002](check/CHK-002-display-labels-are-unique.md) — Display labels are unique
- [Added: CHK-003](check/CHK-003-every-labelled-entry-has-a-body.md) — Every labelled entry has a body
- [Added: CHK-004](check/CHK-004-every-labelled-entry-has-exactly-one-body.md) — Every labelled entry has exactly one body
- [Added: CHK-005](check/CHK-005-observations-record-their-source.md) — Observations record their source
- [Added: CHK-006](check/CHK-006-proposed-decisions-state-their-condition.md) — Proposed decisions state their condition
- [Added: CHK-007](check/CHK-007-active-decisions-record-their-basis.md) — Active decisions record their basis
- [Added: CHK-008](check/CHK-008-active-decisions-cite-an-observation.md) — Active decisions cite an observation
- [Added: CHK-009](check/CHK-009-active-decisions-rely-only-on-active-decisions.md) — Active decisions rely only on Active decisions
- [Added: CHK-010](check/CHK-010-entries-should-carry-a-display-label.md) — Entries should carry a display label
- [Added: CHK-011](check/CHK-011-observations-tagged-for-upstream-are-relayed.md) — Observations tagged for upstream are relayed

## DECISION

- [Changed: DEC-004](decision/DEC-004-benchmark-affected-subject-lookup.md) — Benchmark affected-subject lookup
- [Changed: DEC-005](decision/DEC-005-distribute-a-reproducible-checked-update-binding.md) — Distribute a reproducible checked-update binding
- [Added: DEC-006](decision/DEC-006-report-proposed-checks-as-advisory.md) — Report Proposed checks as advisory
- [Added: DEC-007](decision/DEC-007-add-a-no-new-violations-tier-for-checks.md) — Add a no-new-violations tier for checks
- [Added: DEC-008](decision/DEC-008-exemptions-from-checks-must-expire.md) — Exemptions from checks must expire

## GUIDELINE

- [Added: GL-008](guideline/GL-008-agents-file-through-the-luria-record-cli-and-sdk-and-record.md) — Agents file through the luria-record CLI and SDK, and record the gaps

## OBSERVATION

- [Added: OBS-024](observation/OBS-024-filing-through-the-luria-record-cli-exposes-five-gaps.md) — Filing through the luria-record CLI exposes five gaps
- [Added: OBS-025](observation/OBS-025-the-nucleation-record-s-guidance-on-invariants-bears-on.md) — The nucleation record's guidance on invariants bears on native checks
- [Added: OBS-026](observation/OBS-026-where-identity-lives-decides-whether-a-stale-label-is-an.md) — Where identity lives decides whether a stale label is an identity error

## WORKSTREAM

- [Added: WS-016](workstream/WS-016-resolve-missing-display-labels-by-configured-logic.md) — Resolve missing display labels by configured logic
- [Added: WS-017](workstream/WS-017-agent-toolkit-mediating-access-to-the-record.md) — Agent toolkit mediating access to the record
- [Added: WS-018](workstream/WS-018-reciprocal-relay-between-this-record-and-the-nucleation.md) — Reciprocal relay between this record and the nucleation inquiry


## Profile changes

- Before digest: 1685ff4ded44dd72c9c53d40b92943309ea4d0f3660fa9227b0bd7bf09b9063f
- After digest: 8bd61de6bf855b4d37ee00cd8dbadac8bdab14d5a83a5f6f4cdc9bfb6a266864
- schemes/CHECK: added
- schemes/OBSERVATION: changed
- actions/adopt-check: added
- actions/define-check: added
- actions/mark-upstream: added
- actions/propose-check: added
- actions/record-check-basis: added
- actions/record-check-grounds: added
- actions/record-relay: added
- actions/relabel-decision: added
- actions/retire-check: added
- actions/revise-check: added
- actions/supersede-check: added
- checks/active-basis: removed
- checks/active-evidence: removed
- checks/active-reliance: removed
- checks/ambiguous-body: removed
- checks/duplicate-code: removed
- checks/missing-body: removed
- checks/missing-code: removed
- checks/observation-source: removed
- checks/proposal-condition: removed
