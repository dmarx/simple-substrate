# Nucleation migration plan

Working plan linked to [requirements](requirements.md) and [acceptance](acceptance.md).
Nucleation is the primary integration workload for the next development
phase, not a new universal ontology. The original record remains authoritative
until an explicit owner-approved cutover. No dual writable authorities.

## Milestones and exits

| Phase | Deliverable and exit | Requirements |
| --- | --- | --- |
| M0 — inventory and native replica | Pin source and legacy reader. Account for every entry, exact source bytes, code/alias mapping, raw fields and references, and every config declaration. Import into the maintained SDK representation; mark unsupported semantics and preserve raw source. Verify independently from native reads. Produce a browseable rehearsal and measurements. | U3, K1–K2, C1, G1, M1 |
| M1 — semantic parity | Compare explicit versus effective/derived fields and relations; retain converse/inference provenance without asserting derived edges. Compare full witness sets for all 13 patterns, 5 chains and actual lint classes, including remote references and mutations. Separate unsupported from mismatched and never certify on counts alone. | Q1–Q2, I2, I4, U3 |
| M2 — workflow parity | Port actual reading/filing, claim challenge/correction, synthesis, promotion, backlog and delegated worker briefs. Preserve role standing, exact template version, parameters, selected material and rendered context. Test configuration changes as ordinary knowledge work. | C1–C3, K4, U1–U2 |
| M3 — shadow operation | Actual human/agent inquiry on disposable native replica, no source writes. Independent concurrent contributions, protected publication, fresh checks, restore old context. Measure incremental discovery, evaluation, freshness/rebuild and scale on real mutations; compare with fresh legacy/native evaluation. | C4, A1–A4, I1–I5, S1–S2, P1–P2 |
| M4 — controlled cutover | Owner agrees supported scope and any exceptions. Freeze/reconcile outstanding legacy staging/PRs, pin final source, reconcile durable identity registry, verify latest import and public citation continuity, backup and rollback drill. Explicitly transfer authority; archive legacy history read-only. | U3, A3–A4, C4 |

Do not equate byte preservation with semantic preservation or semantic
parity with workflow readiness. A historical Git citation can remain
resolvable at its original commit without reconstructing every prior
Git commit as a native transaction. Decide the actual history migration
scope before cutover; don't invent historic attribution or approval.
Existing external source, relative links, numbered codes and aliases
need explicit compatibility/permalink policy.

## M0 first slice

Pins: Nucleation `f6ce59917dfcd4b1c651207af65d335c2ca7c0ca`,
legacy Luria `a17bb9f9a5326259af617ea097cd259a18680b48`.
Earlier corpus pilot used a different pin and `urn:luria:pilot:v1:`,
not the installed configurable surface. This rehearsal uses
`urn:luria:surface:v1:` and a read-only SDK profile with no write
actions or policy claims. Source documents, raw configuration and
frontmatter are preserved; supported authored fields and explicit
local reference occurrences are projected. The legacy reader and
clingo are migration/oracle dependencies, not SDK runtime dependencies.

Initial UUID registry is deterministic by project and source code,
not commit. This is stable across unchanged codes; renames, reuse and
aliases require registry reconciliation before any refresh/cutover.
Do not resolve formerly/derived aliases to new independent objects.
Record alias mapping and original spelling separately.

Initial reports compare authored native links against legacy held
relationships; they are intentionally different layers. Differences
are diagnostic, not a parity pass. Full rule translation, remote
entities, effective fields, historic identity reconciliation, all
legacy views/briefs and strict candidate checks are later slices.
No native writes to Nucleation; only a disposable replica and report.

## How to judge the work

Zero unexplained missing entries, source digest differences, lost
authored field occurrences or local reference projection mismatches.
Every nonprojected field/reference has a reason and exact source.
Every legacy config section/declaration has an explicit coverage status.
For semantic parity, compare complete witnesses and order where
meaningful. For scale, measure extraction, import, verification, storage,
query and complete changed-state validation separately. A green CI
rehearsal is not an authorization to migrate. Update the acceptance
ledger only within the demonstrated scope.

## Human browsing

Use the small Pages adapter as inspiration: permanent UUID links,
standing, source provenance and backlinks. For a corpus of this size,
measure index generation, search/filter, chain and brief rendering and
preserve existing public citation URLs. The first rehearsal provides
an index artifact, not a replacement for the live Nucleation site.

## First rehearsal evidence

[Run 49487617531](https://github.com/dmarx/simple-substrate/actions/runs/49487617531)
verified 14,096 entries, 93,954,778 exact source bytes, 18,210 aliases,
26,327 authored reference occurrences (26,326 distinct relationships),
and 45,389 legacy held relationships. No authored-only differences;
19,063 held-only relationships. Extraction/oracle 21.29s, load 201.80s,
readback 32.10s; 456,469 current triples, 819,982,166 disk bytes including
history. Stock Linux run, not a performance acceptance claim. 122,325
raw field instances classified undeclared-or-structural and one nonlocal
reference; retained but not yet finely classified. M0 is partial, not
complete. Next slice evaluates query-time native held relations with
explicit assertion witnesses, and all 13 pinned patterns against clingo.
Derived edges remain projections, never new authored assertions.

## Assertion-first query investigation

The first complete parity run (49493243310) matched all 45,389 held
relations and all 13 pattern witness sets but took 1,149.55s for the
held query, 38.16s for the patterns. The new formulation first projects
live assertion occurrences with endpoint types, then joins a small
orientation mapping table in SPARQL; the old formulation remains as a
fixture oracle. Full-corpus comparison now includes exact independent
source occurrence support IDs and orientations in addition to legacy
held and pattern sets. Measure the new timing before claiming a speedup.
No persisted derived state or new query engine is introduced.
