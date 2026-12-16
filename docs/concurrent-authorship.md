# Concurrent authorship and serialized publication

Identity is allocated locally; knowledge is authored concurrently;
integration is authorized and serialized; ordering is assigned at publication.

For activation examples, typed composition fields and the format-1
dependent additive-create path, see [configuring dependent authoring and
composition guards](dependent-authoring.md).

## Intent format 3

`luria-record draft --concurrent --allow-rebase --base base.json --actor ... --reason ... --action ... --inputs input.json`
creates an immutable authored descriptor, UUID, action and inputs. Optional
repeatable `--depends-on UUID` names prior contributions; `--requires FILE`
contains a list of {entry, scheme, field, equals} exact effective-value
preconditions. `luria-record identity UUID` returns the permanent first
allocated identity, including the entry of a create action. It is not a
result prediction for actions that allocate nothing. Existing exact-base reviews remain byte-for-byte compatible. Ordinary
format 1 actions and format 2 migrations remain exact-base; see
[bounded additive profile reconciliation](profile-reconciliation.md)
for the separately reviewed stale-amendment path.

Rebase is opt-in. The inspected head must be an ancestor and its exact
snapshot hash must match reconstructed historical native deltas. The
profile digest must remain identical for format 3 by default. A create
intent may additionally opt in via `--allow-profile-extension` (requires
`--concurrent --allow-rebase`): verified additive intervening profiles,
unchanged action, source/allowed target schemes and guarded schemes,
and unchanged checks. See [bounded profile reconciliation](profile-reconciliation.md).
Nonadditive schema changes are still exact-base.
Dependencies must be committed before evaluation; cycles among submitted
intents are rejected. Body and relation corrections already require
their inspected reference/assertion. Rebasing set-field requires an
explicit guard on the edited field; additional guards may be declared.
These are bounded action-local preconditions, not automatic dependency
tracking or proof of unchanged epistemic meaning.

Native review always uses the actual current head and full candidate
policy. The review records both authored and integration descriptors.
`luria-record review-difference --previous old.json --current new.json`
reports changed effects/checks; any different review requires fresh
explicit authorization. Apply accepts only the exact fresh review,
with expected-generation and exact native delta guards. The submitted
intent is never rewritten to pretend it was authored later.

## Optional human-readable labels

A project's create action can declare
`"allocate_label":{"field":"code","prefix":"ADR-","width":3}`.
The label is not an input, and the planner assigns the next number in
the same reviewed transaction. Every stored label for the field and
prefix counts; a project must forbid later reuse/edits if it wants
permanent serial labels. The allocator scans existing labels; it is
not an efficient global counter or a guarantee of uniqueness across
arbitrary profile actions. Keep native uniqueness checks.

Suggested inbox batch review uses the installed native grammar and the actual
allocator to detect an impending collision with a pending explicit scalar-text
label claim. It tries ready claimants first, in the existing deterministic
order, and recomputes predictions after each verified successor. A rejected or
dependency-blocked claim does not reserve a label. Competing explicit claims
remain subject to native uniqueness checks; explicit batch orders, standalone
review and exact replay do not change. The summary records successful label
preemptions and the claimant, automatic intent, field and label. This is an
advisory ordering mechanism, not a reservation service or a general optimal
batch planner; claims requiring uninstalled grammar are not predicted until
the grammar exists. No identity
renaming, no rewrite of citations. Projects may omit labels entirely
if their checks and projections permit it.

For a possible alternative to serial label allocation, see [UUIDs as a local
source of conditioned randomness](architecture.md#uuids-as-a-local-source-of-conditioned-randomness).
Identity-derived suffixes can make arbitrary label choices reproducible;
actual uniqueness and preservation of published labels remain policy.
This convention does not change the allocator described above.

## Git boundary

Use submitted/<UUID>.json, separate from publication artifacts. Blocked
dependencies may be submitted, but cannot publish. An independently
reviewed successor contains the unchanged authored envelope and actual
integration receipt. The existing protected-main/explicit owner merge
process remains the serialization boundary: verify against actual target,
require up-to-date required checks or merge queue, never merge candidate
snapshots by hand. No CI write permission is introduced here. Merging a
submission is not authorization to publish; only a receipt reachable
from main proves publication in this project. Domain standing is separate.

Known limits: this slice is single-action, uses full historical snapshot
reconstruction and full native candidate checks, permits only explicitly
opted-in unchanged create grammar across additive profiles, does not implement an authenticated authorization
service or automated merge queue, and does not switch the live project
profile to allocated labels. A dedicated integration command, intrinsic
receipt-chain auditing/checkpoints, safe retry recovery and multi-action
intents are subsequent work. Historical reconstruction assumes trusted
native history, not adversarial RDF import.
