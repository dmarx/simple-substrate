# Developer handoff

**Inspected state:** 2026-12-15, main
[`ea82008b0ca8564171982b99e995d8c47aa0ab1f`](https://github.com/dmarx/simple-substrate/tree/ea82008b0ca8564171982b99e995d8c47aa0ab1f),
following the G28 evidence reconciliation in [#65](https://github.com/dmarx/simple-substrate/pull/65).
This is an orientation/runbook, not a competing knowledge record or
authorization to change standing. Recheck the actual main and inbox
before acting. See [roadmap](roadmap.md) for proposed priorities.

## Start here

First read the [product vision and requirements](requirements.md), then the
[acceptance ledger](acceptance.md). They distinguish the intended end state
from the current implementation, and give the requirement IDs, tests and
remaining gaps that should guide implementation. The roadmap is sequencing,
not the requirements specification.

Simple Substrate is an embedded Python 3.11+ graph and attributed-material
kernel backed by Oxigraph 0.5.14. Luria SDK is the optional configurable
interaction layer in this repo; the existing
[dmarx/luria](https://github.com/dmarx/luria) remains a separate shipping
implementation. The clean-slate effort deliberately did not inherit the
experimental [luria-substrate](https://github.com/dmarx/luria-substrate)
journal or use [FancyDoc](https://github.com/dmarx/fancydoc) as a second
material authority. The project profile is an example, not a canonical
ontology. The native record has three Active decisions: ADR-001 Oxigraph,
ADR-002 native material, ADR-003 pilot SDK here. PROP-001 through PROP-004 remain Proposed. Scheme and standing are
separate: GL-001 is a Proposed guideline, not governing policy.

| Path | Responsibility |
| --- | --- |
| `simple_substrate/store.py`, `material.py` | Generic graph/material/history kernel; one owning handle and atomic native update |
| `luria_sdk/runtime.py` | Profile validation, action plan/stage, views, captures, additive amendments |
| `luria_sdk/revision.py`, `relabel.py` | Bounded explicit vocabulary-term and display-label migration |
| `luria_sdk/reconciliation.py` | Historical profile recovery, additive reconciliation and opt-in create compatibility |
| `luria_sdk/transport.py` | Trusted canonical snapshot/restore, native review veto, exact-delta apply |
| `luria_sdk/concurrent.py` | Format 3 intents, immutable inspected base, stable identities, guards/dependencies and review differences |
| `luria_sdk/cli.py`, `catalog.py` | Installable CLI; optional legacy catalog normalization |
| `scripts/publish_record.py`, `submissions.py` | Configured projections, UUID inbox, candidate generation and exact transition verification |
| `scripts/authorization.py`, `integrate_submission.py`, `review_inbox.py` | Content-bound attestation, local guarded Git staging/recovery and read-only authoritative inbox |
| `project-record/` | Actual native publication, immutable integrated archives, submissions, configured projections |
| `experiments/nucleation-migration/`, `nucleation-storage/` | Pinned corpus projection, exact held/support parity, storage reconstruction and cadence measurements |
| `experiments/workflow-observability/`, `git-file-sensor/` | Separate telemetry records, pinned remotes, external source observations and advisory reliance findings; experimental adapters, not installed SDK contracts |
| `experiments/` | Other historical probes, fixtures, legacy corpus comparison and benchmarks; not parallel production SDKs |
| `tests/`, `scripts/test_*.py`, `.github/workflows/` | Kernel, installed SDK, publication, concurrent authoring, migration and integration regression coverage |

Read [architecture](architecture.md), [SDK](sdk.md),
[concurrent authorship](concurrent-authorship.md),
[profile reconciliation](profile-reconciliation.md), [schema revision](schema-revision.md),
[scheme and standing](scheme-standing.md), and the
[project record runbook](../project-record/README.md).
Some experimental READMEs describe their original PR-era scope; use the
current code and native profile for the actual interface.

## Current record and work in flight

The G17 developer handoff is historical. The label-allocation amendment
was published at G19, additive and opted-in create reconciliation were
exercised against live main, and the corresponding evidence is in OBS-007
and OBS-008. Closed unmerged [#25](https://github.com/dmarx/simple-substrate/pull/25)
is not adopted; intrinsic history audit remains a gap.
[#26](https://github.com/dmarx/simple-substrate/issues/26) is the historical
concurrent-authorship design discussion.

| Item | Value at inspected Git head |
| --- | --- |
| Authority | `refs/heads/main` (unprotected; no repository rulesets at inspection) |
| Native generation | 28 |
| Native head | `464db9e1-aac6-4dda-a1b5-2767cfc43f87` |
| Snapshot SHA-256 | `814e227fe9b831554c69e7c9ce398d4c5bca176a7c6af16b6d2c4895b980a001` |
| Profile SHA-256 | `e7112ceaf761d5a4605ed05ca9d0d9a6dc7addf51c1b98cbf02de3707d2df2c0` |
| Entries | 19: 3 Active decisions, 3 Defined concepts, 1 Proposed guideline, 8 observations, 4 Proposed decisions |
| Submitted envelopes | 4; inspect current inbox for eligibility, not merely file presence |

The [G28 inbox run after #65](https://github.com/dmarx/simple-substrate/actions/runs/49670960252)
completed successfully. The four submitted envelopes at the inspected
head concern workflow cadence (`671f2e40-46e8-46c6-bbf5-bb362123ae74`),
telemetry partitioning (`0f6a0f4f-0ec0-454a-91b1-2c9d66cf75f3`),
perspectival inquiry grammar and hypothesis
(`a03222e1-3ec8-472d-be40-d7c01f51e053`), and Git file sensor rationale
(`af51d223-bc87-4cd2-93f1-a06a5b3d2cc3`). These are not published or
approved by the existence of this handoff. Inspect a fresh exact-head
review packet before any authorization; a docs-only merge invalidates
an old Git-head-bound packet even if the native descriptor is unchanged.

The published [index](../project-record/baseline/index.json) resolves
display labels to UUIDs; [context](../project-record/baseline/CONTEXT.md)
is a generated brief. At G28 the G13 governing capture matches current
selected material, but not current text, view or profile. Keep the
capture intact and use freshness metadata rather than rewriting history.

Discover current actions from the native profile. `observe-auto` and
`propose-auto` are installed; for new decisions prefer
`propose-decision`, with separate `propose-guideline` and `propose-policy`
where their semantics apply. Existing labels and legacy creators remain
until an explicit reviewed migration publishes; [#56](https://github.com/dmarx/simple-substrate/pull/56)
implemented bounded label reallocation, not a live renumbering at G28.

## Install and test

Use separate environments for stock and checked-update PyOxigraph.
The stock package is enough for ordinary kernel writes and many tests.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[sdk]'
python -m unittest discover -s tests -v
luria-record capabilities
```

Strict profiles, portable review/apply and publication need the
experimental fork, not stock 0.5.14. Source:
[dmarx/oxigraph PR #1](https://github.com/dmarx/oxigraph/pull/1), pinned
commit `19d3e5d2908b543a12af334c7ef4b2972479588c`. Verified Linux wheel
artifacts: [installed SDK run 49430898424](https://github.com/dmarx/simple-substrate/actions/runs/49430898424),
`installed-sdk-patched`. Check SHA256SUMS from the artifact root,
platform compatibility and provenance. The fork has the same package
version as stock, so do not rely on version alone. If artifacts expire,
rebuild from the pinned commit with recursive submodules and locked
Cargo dependencies:

```sh
# In a separate clone of dmarx/oxigraph and the desired Python environment:
git checkout 19d3e5d2908b543a12af334c7ef4b2972479588c
git submodule update --init --recursive
python -m pip install 'maturin>=1,<2'
maturin build --manifest-path python/Cargo.toml --interpreter python \
  --out wheels --locked --features abi3
python -m pip install --force-reinstall wheels/*.whl
python -c 'from pyoxigraph import Store; assert hasattr(Store, "checked_update")'
```

Return to the substrate checkout, install SDK extra in the same environment,
and verify capability again. This is a pinned-source development recipe,
not a supported distribution or bit-reproducibility guarantee.

```sh
python -m pip check
python -m unittest discover -s tests -v
python -I scripts/test_publish_record.py
python -I scripts/test_concurrent_intents.py
python -I scripts/test_profile_reconciliation.py
python -I scripts/test_profile_extension_intents.py
python -I scripts/test_integrate_submission.py
python -I scripts/test_schema_revision.py
python -I scripts/test_scheme_standing.py
python -I scripts/test_label_reallocation.py
```

The scripts create disposable databases/Git repositories. Do not replace
the real record with their fixture outputs. For installed-package testing,
use the `Installed SDK wheel` workflow, which builds both arms and tests
the actual console command outside the checkout without legacy Luria.
Core CI covers Python 3.11, 3.12 and 3.13; installed/native verification
is Linux, not a Windows/macOS support claim.

## Safe local inquiry

From the trusted checkout, restore into a new, nonexistent directory:

```sh
work=$(mktemp -d)
sha=$(python -c 'import json; print(json.load(open("project-record/baseline/base.json"))["sha256"])')
luria-record restore --db "$work/record" \
  --snapshot project-record/baseline/base.nq \
  --descriptor project-record/baseline/base.json --trusted-sha256 "$sha"
luria-record discover --db "$work/record"
luria-record profile --db "$work/record"
printf '%s\n' '{"role":"contributor"}' > "$work/params.json"
luria-record preview --db "$work/record" governing-knowledge --inputs "$work/params.json"
luria-record preview --db "$work/record" evaluation-evidence --inputs "$work/params.json"
luria-record check --db "$work/record"
```

The digest is trusted because this checkout was reviewed, not because
the file self-attests a hash. Restore does not validate arbitrary RDF
as a trusted record. Local writes are experiments; a local DB is not
the published authority. Use `query --sparql FILE`, `inspect UUID --at N`,
`profile --at N`, and `commit N` for inquiry/history. Historical arbitrary
SPARQL is intentionally unsupported.

## Contributor and integrator workflow

**Submission:** fetch main, inspect the current profile and context, and
draft against the exact descriptor. Use format 1 for exact-base action
or additive profile amendment, format 2 for bounded migration, format 3
(`draft --concurrent --allow-rebase`) for single-action concurrent intents.
A format-1 additive amendment may receive bounded reconciliation against a
new head. Format-3 creates can explicitly opt in to unchanged action and
scheme compatibility across additive profiles with
`--allow-profile-extension`; this does not cover arbitrary edits or schema
migration. See [profile reconciliation](profile-reconciliation.md).
Use `--depends-on UUID` for unpublished contribution dependencies and
`--requires FILE` for exact effective-field preconditions (required when
rebasing set-field). `identity UUID` predicts the first allocated identity
for an action that actually allocates an entity, including create.
A contribution's UUID is distinct from its created entry UUID. Preserve
original inspected base, action and reason. Never change its base merely
to get a green check.

Submit only `project-record/submitted/<contribution UUID>.json` in a PR to
main. Do not include a successor snapshot, modify prior receipts, or
merge a stack of dependent knowledge PRs. Missing declared dependencies
are blocked, not necessarily invalid. An accepted submission remains
unpublished.

**Review:** inspect the `authoritative-review` artifact on the main push
or manually triggered main workflow. It contains `inbox.json`, and each
eligible submission's packet/candidate. GitHub-only agents can recover
exact files from `PUBLICATION_NEXT_CHUNK` log records (validate path,
contiguous offsets, complete file count and descriptors; never invent
snapshot data). A stale review is not transferable to a new Git head.

**Authorization and staging:** the trusted local integrator can produce
the same packet and stage an integration branch. Follow the
[record runbook](../project-record/README.md#serialized-integration-trusted-local-integrator):

```sh
git fetch origin main
id=SUBMISSION_UUID  # replace with actual eligible ID from fresh inbox
python scripts/integrate_submission.py review "$id" \
  --expected-git-head "$(git rev-parse refs/remotes/origin/main)" > packet.json
# Inspect exact review. Only an authorized reviewer performs this next step.
python scripts/integrate_submission.py authorize --packet packet.json \
  --actor "REVIEWER" --reason "ACTUAL APPROVAL BASIS" > authorization.json
python scripts/integrate_submission.py stage --authorization authorization.json
```

These are instructions, not an authorization. Keep scratch artifacts
outside the committed record. Stage returns a local integration branch
and commit; push it and open a separate PR to main. CI requires the
preexisting exact submission, archived authorization, exact actual target
Git head, native replay, correct successor, and unchanged prior archives.
The submitted file is removed in that integration. No push/merge is
performed by the staging tool. For GitHub-only integration, the equivalent
candidate archive must include the real reviewer's content-bound
authorization; never fabricate a reviewer's identity or decision.

Publication is established only by the receipt reachable from main.
`integrate_submission.py status UUID` and a retry of the same authorization
recover published state from fetched main. Re-fetch first. A candidate
branch or CI fixture success is not publication. Publishing a decision
proposal does not make it Active.

**Merge hazards:** main is not protected. Configure and verify owner-approved
required checks/reviews and strict target freshness; local ref transactions
do not lock the remote. The CI check is run on every PR and supports
merge-group checks for one integration at a time. Do not enable an
unreviewed privileged bot, use force-push to repair ancestry, or relax
exact-base checks. If a branch diverges, recover from the authoritative
record and re-review the immutable intent. Do not recreate identities.
Even docs-only changes to main invalidate an old Git-head-bound packet.

## Contracts to preserve

- UUIDs identify objects, assertions, references and material. Display
  labels are properties, not identity. Native actions can allocate
  serial labels within the candidate; projects must constrain uniqueness
  and reuse. Never rewrite historical material to concretize a label.
- Assertions are individually addressable (parallel and meta-assertions
  allowed); retiring changes the live structural type, not its historical
  descriptor. Queries must select live types explicitly.
- Fragments are immutable attributed text; selections use Unicode code
  points; compositions preserve ordered occurrences and exact origins.
  SDK whole-body correction is not character-level provenance-preserving
  composition editing. Capture selected material and rendered text
  separately.
- Graph, material, commit metadata and net add/remove history commit in
  one native update. Missing checked-update capability fails closed.
  Checked candidates see final staged state; no interactive candidate
  query API. Native acknowledgement errors may be ambiguous: reopen and
  reconcile commit UUID; never assume rollback.
- Review uses an unconditional native veto; apply re-evaluates and
  checks exact delta and policy at the expected generation. A native
  policy pass means eligible, not authorized. Old contribution formats
  and receipts must remain readable and replayable.
- Format 3 rebase currently reconstructs the inspected snapshot by
  reversing deltas, checks dependency commits and explicit guards, and
  requires the same profile by default. Opted-in create intents may cross
  verified additive changes when the action, source/target/guard schemes
  and checks remain unchanged. Format-1 additive amendments have a separate
  bounded reconciliation contract. Changed review needs renewed authorization;
  this is not automatic semantic equivalence or dependency inference.
  Current snapshot export and rebase are full-scan small-record mechanisms.
- External material pins, sensor findings, selective migration and pinned
  remotes are demonstrated adapter capabilities. A source observation is
  not endorsement or write authority; historical attribution is not current
  epistemic reliance. Unknown coverage is not freshness. No generic SDK
  external material datatype or automatic dependency engine is implied.
- Profiles and SPARQL/templates are trusted project configuration;
  not a secure untrusted query service. No cross-process write contract,
  distributed convergence, full legacy lint parity or general migration.

## Evidence and experimental runbooks (implementation, not standing)

The [acceptance ledger](acceptance.md#evidence-index) is the maintained
per-requirement evidence index. At the inspected head it contains E1–E17,
including the following newer verified slices:

| Evidence | What to reuse / limits |
| --- | --- |
| [Nucleation migration](nucleation-migration.md), [49498331526](https://github.com/dmarx/simple-substrate/actions/runs/49498331526) | Exact held/support and 13 pattern witness sets on 14,096 entries; assertion-first query 1.974s versus prior 1,149.55s. No persisted derived graph or general incrementality. |
| [Storage and maintenance](../experiments/nucleation-storage/README.md), [49498724018](https://github.com/dmarx/simple-substrate/actions/runs/49498724018) | 913,602 quads, verified full reconstruction (~207 MB versus ~820 MB original), historical readback, 200 revisions and flush cadence. Trusted closed-replica maintenance, not crash-safe authority transfer. |
| [Profile reconciliation](profile-reconciliation.md), [OBS-007/008](../project-record/baseline/CONTEXT.md) | Live G17–G19 additive and G24–G26 opt-in create reconciliation, unchanged original envelopes, fresh authorization. Not independent multi-user acceptance. |
| [Temporal observability](../experiments/workflow-observability/README.md), [federation](../experiments/workflow-observability/FEDERATION.md), [49646762823](https://github.com/dmarx/simple-substrate/actions/runs/49646762823) | 98-event cadence, selective migration and pinned offline remotes. Disposable records; no production collector, cross-record transaction or authority transfer. |
| [Git file sensor](../experiments/git-file-sensor/README.md), [attribution](../experiments/git-file-sensor/ATTRIBUTION.md), [49664236418](https://github.com/dmarx/simple-substrate/actions/runs/49664236418) | Exact metadata-only historical source selections, conservative endpoint correspondence, transitive explicit-reliance findings, typed code-rationale attribution rehearsal. No general dependency inference or automatic sensor admission. |

For the newer corpus rehearsal use the pinned Nucleation and legacy Luria
versions in [nucleation-migration.md](nucleation-migration.md), not the earlier
pilot's pins. The [original pilot](../experiments/luria_sdk/README.md) retains
its own read-only Luria/Nucleation/Anthology fixture pins. Do not alter
authoritative source records. The scale workflow has a manual 1m option,
not yet verified here; inspect output status for timeout rather than
treating CI success alone as performance evidence.

## First tasks for the next developer

1. Re-fetch main; inspect inbox, current settings and CI. Confirm with
   owner how main protection and authenticated approval should work.
2. The no-code action amendment is published. Build on live reconciliation
   evidence with the independent collaborator/dependency/conflict and
   recovery exercise in the roadmap; do not repeat the old G17 prerequisite.
   Any pending rationale or telemetry contribution needs a fresh review and
   explicit authorization. Keep sensor observations separate from adoption.
3. Reconcile intrinsic history auditing (#25) with the current adapter.
   Use measured native query/storage results and explicit-reliance sensor
   findings as starting points for general incrementality; run the 1M
   workload before broad architectural expansion. Generalize interfaces
   only as actual workloads justify them.

Use small direct-to-main PRs. Keep code-only work separate from native
knowledge integrations. Include tests for changed behavior and failure
cases; preserve old artifacts; identify fixture-only evidence as such.
Do not merge on behalf of an owner without actual approval. Update this
handoff with inspected commit, record generation, unresolved blockers
and next steps when the work changes.
