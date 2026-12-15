# Bounded additive profile reconciliation

This transfers the predecessor's [reviewed reconciliation
contract](https://github.com/dmarx/luria-substrate/blob/9ec678caaf147fa4e20f800e3269ad236cb091f9/docs/semantic-interchange.md#divergent-history-reconciliation-protocol-87),
not its journal or a general merge engine.

A submitted format-1 profile amendment remains byte-for-byte immutable.
An exact-base review is unchanged. If the native head advances, a fresh
review may reconcile the original amendment rather than require the
author to rewrite the inspected descriptor. The historical head,
snapshot hash and profile digest must all be verified against native
history; the recovered historical profile definition must match its digest.

Compare original profile, authored extension, and current profile.
Both extensions must be additive: new schemes (atomic declarations),
optional fields on existing schemes, actions, views and templates.
Existing declarations, checks and other configuration cannot change.
Identical additions are accounted as already present; disjoint additions
are retained; unequal additions at the same path are conflicts. A wholly
satisfied amendment without an action is reported as a no-op, not a
fabricated publication. A stale amendment may accompany only a newly
introduced create action in a newly introduced scheme; referenced target
schemes must not have changed.

Review records original descriptor and digest, integration base, incoming
declaration dispositions, intervening declaration paths, candidate profile,
native policy findings and exact net delta. The old review is never
renewed implicitly. Fresh content-bound authorization and actual target
checking remain mandatory. Deterministic allocation from contribution UUID
preserves new identities. Original submission bytes are archived unchanged.
A reconciled receipt binds authored and integration descriptors and the
reconciliation account.

Full candidate checks still execute; this is not arbitrary semantic
equivalence. Ordinary format-1 actions, nonadditive migrations and
format-3 cross-profile action rebases remain conservative by default.
No automatic integration, storage-format change or changes to old receipts.

## Opt-in create intents across additive profiles

A format-3 author may set `allow_profile_extension: true` with
`rebase: true` (CLI: `--concurrent --allow-rebase --allow-profile-extension`).
This optional key is absent from all old envelopes; old reviews and
receipts remain unchanged. Verify the exact historical snapshot and
recover its profile. The current profile must extend the authored profile
additively (the same declaration-level rules above). The action must
have existed at authorship, be a create action, and remain identical.
The whole source scheme, all its allowed reference target schemes, and
schemes named by field guards must be identical; optional field additions
to any of these schemes still block this narrow slice. The current
candidate is planned against actual state, including current display
labels, dependencies, field guards and all native policy checks.

The review records the authored and integration digests, unchanged
grammar scope and intervening declaration paths in
`profile_reconciliation`; the receipt binds its digest. New review,
authorization and target-head checks remain mandatory. This is not a
guarantee that all contextual or epistemic meaning is unchanged.
No opt-in for existing-entry edits, migrations, action introductions
after authorship, changed checks or arbitrary cross-profile equivalence.

The G17 real-input fixture exercises an old same-profile intent refusing
a changed profile and an explicitly opted-in create crossing both actual
G17 amendments; the latter retains stable identity, immutable submission
bytes, dependency checks and fresh review requirements. Further fixtures
reject source and target scheme changes, guard scheme changes, forged
ancestry, and non-create actions. The test is not owner-authorized live
publication evidence.

## Acceptance exercise

The test fixture pins the actual generation-17 baseline and original
label allocation (5ba28774-cdb0-4cf9-b6bd-f88d7a84df41) and Material
(c349f271-1633-42f9-945c-359bbe3017a7, PR #38) submissions. Copies of the
original Git blobs live under `tests/fixtures/profile-reconciliation/`;
never publish the fixture. Test both orders, exact archived bytes, old
identities, both extensions, Material's predicted UUID, transition replay,
stale review, forged ancestry and conflicts. These are disposable
real-input rehearsals, not actual owner-authorized integrations.
