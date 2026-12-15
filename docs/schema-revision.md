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
