<!-- docs/native-checks.md -->
# Native check entries

Status: implemented in the SDK (WS-015, decision DEC-003). The project
record does not use it yet. Converting its nine profile checks is a
separate filing.

## Context

Profile checks live inside the single JSON profile value. They have no
identity, standing or basis. An additive amendment cannot edit or remove
one, so changing a check takes a migration. DEC-003 treats grammar
elements as native knowledge, starting with checks.

## Decision

A scheme that declares `"native_checks": true` holds check entries.
They are ordinary entries, created, linked, labelled and revised through
ordinary actions. Each one stores:

| Field | Shape |
| --- | --- |
| `query` | scalar text, SPARQL evaluated against the candidate state |
| `expect` | closed vocabulary, a subset of `empty`, `nonempty`, `true`, `false` |
| `severity` | closed vocabulary with exactly `blocking` and `advisory` |
| `status` | closed vocabulary that includes `Active` |

Other fields (label, basis, a `supersedes` reference) are up to the
project. Profile validation enforces the following:

- A create action must supply all four fields, as `required` inputs or
  `fixed` values.
- `query`, `expect` and `severity` are immutable: no `set-field` may
  target them. To change a check, file a successor and set the
  predecessor's status to Superseded.
- A `status` change must name a fixed target (`to`).
- These fields cannot be derived, sourced or defaulted, and a check
  scheme takes no intermediaries.

### Which checks govern a transaction

Every transaction (invoke, capture, amend, review/apply) is checked
against:

1. the profile's JSON `checks`, unchanged;
2. every check entry that is Active in the **base**;
3. any check entry the transaction itself makes Active, whether by a
   create with status Active or by a status change to Active.

Because of (2), retiring or superseding a check cannot violate it: the
retirement is still checked against it. Because of (3), a new check
governs its own filing, so it cannot be adopted while the record
violates it. Blocking checks reject a failing candidate. Advisory checks
are evaluated and reported but never block.

### Review identity

A review lists each native check after the profile checks, with `check`
(the entry's identity, or the identity this filing creates) and
`severity`. `eligible` ignores failed advisory checks. When any native
check governs, the summary adds `check_set`, a digest of the governing
checks' identities, query hashes, expectations and severities. Apply
re-evaluates and must match, so a review is bound to the check set it
was taken under.

A check's definition (`query`, `expect`, `severity`) is immutable: profile
validation refuses any action that edits one in place, so a check changes
only by being superseded by a new check (or retired). The governing set
therefore changes only by identities joining or leaving it, and
`concurrent.review_difference` reports any such change between two
reviews of one intent as `checks` (`scripts/test_native_checks.py`,
`review_identity`).

DEC-003 says the profile identity covers the Active check set. This
implementation deliberately does **not** fold the check set into the
snapshot descriptor's `profile` digest:

- That digest is the base identity intents are authored against. Folding
  the check set into it would make every check addition change the
  profile, blocking every rebasing intent in flight.
- The historical-profile proof (`concurrent.verify_intent`) compares the
  descriptor against the `PROFILE` digest literal in native history, and
  would no longer match.

Checks constrain only the candidate's final state, so re-evaluating a
rebased intent against the current governing set is safe. The reviewed
`check_set` records which checks applied. This revises the decision's
initial design, which the decision itself marks as revisable.

### Compatibility

Records without a native check scheme behave exactly as before: no new
review keys and an unchanged eligibility rule. The project record's full
history replays with identical results. Like profile checks, native
checks need the patched `checked_update` binding.

## Moving profile checks onto entries

The format 2 migration `{"kind": "nativize-checks", "checks": {NAME: ENTRY, ...}}`
removes the named profile checks. Each named check must be matched by an
Active native check entry in the base with the identical query and
expectation. An enforced check needs a blocking entry, and an observed one
(`expect: null`) needs an advisory entry. The governing constraint set is
therefore unchanged; only where each check lives changes. The migration
writes nothing but the profile. Afterwards, the native entries can be
superseded or retired like any other entry.

## Known limits

- A format 2 migration that renames the `Active` term, or removes the
  `native_checks` flag, would silently stop checks from governing. Such a
  migration is explicit and reviewed, but nothing yet refuses it.
- The project record's existing profile checks are not converted yet.
  The conversion filing adds the check scheme and actions, files the
  converted checks as entries, runs `nativize-checks`, and then
  supersedes `missing-code` with an advisory successor.
