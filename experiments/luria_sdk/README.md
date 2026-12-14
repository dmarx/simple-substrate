# First Luria SDK pilot

Opt-in Python experiment, not a replacement for the shipping Luria CLI.
Stacked on candidate checks PR #9; review that dependency first. Existing
Luria files remain authoritative and are never written by this pilot.

## Two use cases

1. Import a clean pinned Nucleation checkout through the current Luria
   document/fact reader. Preserve exact UTF-8 source text, source commit/path
   and SHA-256, code, scheme, status, title and version; import semantic held
   relations as independent assertion nodes. This is a scoped projection,
   not lossless migration of interpreted fields, raw assertions, remote
   references, aliases, converse provenance or Git history. Imported
   fragment attribution explicitly says authorship was not asserted rather
   than guessing an author. UUIDs are deterministic within the pinned
   project snapshot; native authoring uses independent identities. Import
   requires an empty target; a failed multi-batch import must be discarded.
   No refresh, synchronization or source write-back.

2. Native proposals, evidence/reliance, governing-context selection and
   pinned context captures. The frozen earlier usage guide
   [project record](https://github.com/dmarx/luria-substrate/blob/9ec678caaf147fa4e20f800e3269ad236cb091f9/docs/project-record.md),
   [native authoring](https://github.com/dmarx/luria-substrate/blob/9ec678caaf147fa4e20f800e3269ad236cb091f9/docs/native-record.md)
   and [realization](https://github.com/dmarx/luria-substrate/blob/9ec678caaf147fa4e20f800e3269ad236cb091f9/docs/incremental-realization.md)
   motivate these workflows, not inherited implementation commitments.
   New proposals remain separate from Active governing entries; imported
   statuses do not confer native governing authority. An explicit caller
   operation promotes a proposal; the sample is not authentication or
   owner authorization. Select live governing material using ordinary
   SPARQL, capture exact material addresses under an expected-generation
   transaction, retain membership and inspected generation. No custom query
   DSL, maintained view engine, automatic promotion, freshness engine,
   old Git journal, or standalone FancyDoc.

## Verification

Pinned Luria 6a9d836918445dae08bdeeaad90b2daa9b8c6bb8 and Nucleation
09e09f9ec8296e8e714388e2cd042505d6a5990a. Compare thirteen explicit
SPARQL patterns over actual assertion nodes with Luria's clingo witness
tuples. Verify all retained source texts/digests and semantic edges.
Patched binding job checks a status-only counterfactual against a fresh
clingo oracle, veto (including staged material), advisory acceptance and
strict repair. No claim of full lint parity, authorized status transitions,
general incrementality, or production rollout. Stock job verifies imports
and native authoring without claiming candidate enforcement.

Run `python experiments/luria_sdk/probe.py --root /path/to/clean/nucleation
--output result.json` after installing the pinned Luria and this package.
Add `--require-native` with the patched wheel. CI builds pinned fork
19d3e5d2908b543a12af334c7ef4b2972479588c for the native job. These are
disposable test databases, not a migration utility. Native authoring
functions are examples in this directory, not public package API yet.
