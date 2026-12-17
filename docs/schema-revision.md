# Bounded nonadditive schema revision

Portable contribution format 2 supports one limited migration: rename a
term in a writable closed scalar vocabulary. Supply the full candidate
profile and explicit mapping
`{"scheme":"ITEM","field":"state","from":"Draft","to":"Pending"}`.
The runtime derives the only permitted profile, retains term metadata,
updates scalar default and relevant fixed values/from-to guards, and
enumerates exact entry UUIDs whose stored value changes. Correspondence
is asserted by a reviewer, not inferred.

Use `revision_contribution` or
`luria-record draft --base base.json --actor NAME --reason REASON
--profile revised.json --migration rename.json`. No accompanying action.
Review reports affected identities, changed actions, profile digests,
policy witnesses and exact delta. Candidate review rolls back; apply
replays with exact delta checks. Prior profiles and values remain
recoverable. Format 1 receipts remain unchanged.

Existing checks are unchanged. Direct textual references to the old
term elsewhere in the profile cause rejection. Conservative screening
is NOT semantic dependency analysis; computed/indirect dependencies
can be missed. Reviewers must assess external queries, publication
configuration and interpretation. No automatic rewrite of SPARQL,
templates, conditionals, fields or references, term merges, deletion,
type/cardinality changes, nonadditive policy edits or general migration
language. Strict native binding required. The actual project view is
tested against generation 17; the migration uses a disposable synthetic
record, with no change to actual project standing or vocabulary.


## Reallocate display labels

Labels are ordinary data. To relabel individual entries, a profile can
declare a `set-field` action on the label field with `allocate_label`
(same `field`, `prefix`, `width` as the create allocator): invoked with
only `entry`, it assigns the next free label against the current base in
the same transaction, so the relabel itself never passes through an
unlabeled state. Labels remain optional data: whether an entry may lack
one is the project's call through its checks (here `missing-code`), not
the action's. A plain `set-field`
on the label field sets a chosen value; the project's uniqueness check
still applies. Rebasing intents guard the label they replace, as for any
`set-field`. The migration below remains for whole-scheme normalization
and for retiring competing label-writing create actions.

Format 2 also supports this explicit exact-base migration descriptor:

    {"kind":"reallocate-labels","action":"propose-decision","retire_actions":["propose","propose-auto"]}

The selected action must be an installed create allocator. The scheme,
field, prefix and width come from that declaration, not from a hardcoded
ontology. Supply the candidate profile returned by
luria_sdk.revision.expected_profile(old, migration). Only explicitly
listed competing label-writing create actions of the same scheme may
be removed; leave the list empty for data-only relabeling. Direct
references to retired action names are screened; indirect dependencies
and external consumers require review.

Select existing entries of that scheme whose label is missing or
does not match the allocator's canonical format. Preserve canonical
labels. Compute occupancy as though the selected labels were cleared,
then call the same sequential allocator used by creation, in native
object-creation generation order, breaking ties by UUID. Missing or
ambiguous creation history fails closed. All remaining labels for the
configured field, including other schemes, occupy the namespace.
The resulting UUID/old/new/generation mapping is in the review. Only
label fields and explicitly retired action declarations change; there
is no committed unlabeled intermediate state. Review/apply retain
native checks, exact-delta veto, rollback and reproducible replay.

Native commits record generation, UUID, actor, message and delta counts,
not wall-clock timestamps. Generation is logical publication order,
not authorship time. Git timestamps are not native history. Any future
wall-clock metadata needs an explicitly supplied replayable contract;
it is unnecessary for reallocation.

Historical labels remain inspectable by UUID and generation and in the
migration review. Do not silently rewrite historical material or
textual citations. Pages uses UUID entry URLs; consumers of the current
label-keyed index must refresh. No automatic aliases, arbitrary
schema edits or standing changes.


## Reclassify one published entry (bounded, compatible fields)

Format 2 also supports an exact-base data-only migration:

    {"kind":"reclassify-entry","entry":"<permanent entry UUID>","from":"POLICY","to":"PRINCIPLE"}

Both schemes must already be installed and have identical field declarations.
Use `expected_profile(old, migration)` to obtain the unchanged candidate
profile, then the existing `revision_contribution` and exact review/apply
path. This is an explicit classification judgment, not proof that the two
schemes are semantically equivalent. General field mapping, changes to
vocabularies or constraints and derived/sourced fields are not supported.

The review enumerates the selected entry and its incident live SDK typed
references. All must remain valid against the target classification,
including incoming references from other schemes (for example, a protocol
requiring a POLICY cannot silently point to a PRINCIPLE). A move with
incompatible links or unknown typed fields fails closed. The entire candidate
is subject to existing native checks. Historical captures are unchanged;
inspect live views and external dependencies separately. The only domain
delta for a successful move is replacement of the scheme value. Identity,
authored profile digest, material/occurrence identities, existing assertions,
standing, display label and historical classification survive. Display label
normalization, when warranted, is a distinct reviewed operation using the
existing label-reallocation migration.

The actual project-profile rehearsal uses a disposable copy of the accepted
baseline, a compatible test scheme, a refusal of moving the policy linked
from the native protocol, and a newly filed disposable policy as the
positive move. It checks review rollback, delta, exact material and evidence
retention, historical readback, stale/tampered review refusal and deterministic
replay on a restored replica. No published project entry is moved by the test.

## Move profile checks onto native check entries

`{"kind": "nativize-checks", "checks": {"<profile check name>": "<entry UUID>"}}`
removes named profile checks once each is matched exactly by an Active
native check entry. See [native checks](native-checks.md).
