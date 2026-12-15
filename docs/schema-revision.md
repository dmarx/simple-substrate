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
