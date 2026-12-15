# Portable collaboration: exact-base pilot

One authority per project. In a Git-published project, the reviewed
snapshot is the published state; local native databases are working
replicas. In a hosted project, the native DB could instead be authoritative.
This experiment does not implement a publication service, Git integration
bot, or reconciliation protocol. Keep the existing source projects untouched.

## Artifacts

- **Baseline:** complete sorted RDF N-Quads dataset (current default graph,
  immutable history and commit metadata) plus a small descriptor containing
  format/schema, generation, exact head UUID, profile digest and SHA-256 of
  the bytes. This is native stored RDF term serialization for the named-node
  subset, not general RDF dataset canonicalization (no blank nodes or empty
  named graphs). No engine-specific RocksDB directory in Git.
- **Contribution:** one UUID, exact base descriptor, asserted actor/reason,
  one optional configured action with inputs, and/or one additive profile
  amendment. No arbitrary SPARQL update or executable command sequence.
  Author offline without a database; Git can review the JSON.
- **Review:** native candidate query outcomes, action/inputs, profile
  additions and affected counts, exact delta digest and added/removed
  counts, candidate identity and generation. This is a bounded semantic
  summary, not general consequences analysis. Review always vetoes the
  actual native transaction, even if all checks pass.
- **Integration:** explicit apply checks exact baseline and recomputes the
  review; stage deterministic identities derived from the contribution UUID.
  Execute profile checks again and enforce exact added/removed set equality
  within the native transaction. Publish profile amendment and action
  together or neither. A replay, stale/divergent base, edited review or
  failed check is rejected. The resulting snapshot may be published by
  the reviewer via their existing Git process. No automatic rebase or
  merging. UUID identity is not a signature.

The reviewed snapshot must be trusted before restore (e.g. obtained from
a reviewed Git tree). Restore is an offline operation into a new path,
verifies expected hash and roundtrip, and never overwrites an existing
store. It is NOT a validator for hostile arbitrary RDF; the digest only
establishes byte equality. No independent provenance/authorization or
structural correctness proof. Use trusted declarative profiles and
deterministic local policy queries; no remote services, sandbox or
nondeterministic policy result guarantee. Checks run again at apply and
exact delta equality is separately enforced; policy results themselves
may change if a policy is nondeterministic. No direct import of arbitrary
delta statements. No second authoritative journal.

## Example commands

From the surface directory (with patched binding and initialized DB):

    python transport_cli.py export --db record --snapshot base.nq > base.json
    python transport_cli.py draft --base base.json --actor collaborator --reason "File evidence" --action file-claim --inputs inputs.json > contribution.json
    python transport_cli.py review --db record --contribution contribution.json > review.json
    python transport_cli.py apply --db record --contribution contribution.json --review review.json

For another checkout, restore base.nq with base.json and the SHA-256 from
a trusted publication, using `restore --db new-record --snapshot base.nq
--descriptor base.json --trusted-sha256 HASH`. The contributor can
instead supply a candidate profile file via draft --profile. A newly
introduced action may be invoked in the same contribution. For now only
one action; no generic batch DSL, arbitrary revision or deletion. An
amendment may add optional fields, schemes, actions, views and templates,
but existing definitions and checks must remain unchanged.

Full dataset hashing and sorting, repeated candidate review and native
delta equality checks are intentionally simple and may be costly. Scope
is small project records; no 100K corpus interchange performance claim.
Full snapshots duplicate logical history in transport; no incremental
snapshot protocol or remote authority. The tested policy remains a
scoped pilot, not complete legacy Luria lint enforcement.
