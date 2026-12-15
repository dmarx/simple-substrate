# Developer handoff

**Inspected state:** 2026-12-14 Pacific / 2026-12-15 UTC, main
[`9df3b8e6143764211de50823dcfdb70116543085`](https://github.com/dmarx/simple-substrate/tree/9df3b8e6143764211de50823dcfdb70116543085).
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
ADR-002 native material, ADR-003 pilot SDK here. PROP-001, PROP-002 and
PROP-003 remain Proposed.

| Path | Responsibility |
| --- | --- |
| `simple_substrate/store.py`, `material.py` | Generic graph/material/history kernel; one owning handle and atomic native update |
| `luria_sdk/runtime.py` | Profile validation, action plan/stage, views, captures, additive amendments |
| `luria_sdk/revision.py` | Bounded explicit nonadditive vocabulary-term migration |
| `luria_sdk/transport.py` | Trusted canonical snapshot/restore, native review veto, exact-delta apply |
| `luria_sdk/concurrent.py` | Format 3 intents, immutable inspected base, stable identities, guards/dependencies and review differences |
| `luria_sdk/cli.py`, `catalog.py` | Installable CLI; optional legacy catalog normalization |
| `scripts/publish_record.py`, `submissions.py` | Configured projections, UUID inbox, candidate generation and exact transition verification |
| `scripts/authorization.py`, `integrate_submission.py`, `review_inbox.py` | Content-bound attestation, local guarded Git staging/recovery and read-only authoritative inbox |
| `project-record/` | Actual native publication, immutable integrated archives, submissions, configured projections |
| `experiments/` | Historical probes, fixtures, legacy corpus comparison and benchmarks; not parallel production SDKs |
| `tests/`, `scripts/test_*.py`, `.github/workflows/` | Kernel, installed SDK, publication, concurrent authoring, migration and integration regression coverage |

Read [architecture](architecture.md), [SDK](sdk.md),
[concurrent authorship](concurrent-authorship.md),
[schema revision](schema-revision.md), and the
[project record runbook](../project-record/README.md).
Some experimental READMEs describe their original PR-era scope; use the
current code and native profile for the actual interface.

## Current record and work in flight

At the inspected commit, all PRs through #31 were closed; #25 was closed
unmerged, not adopted. #23/#24 reconciled the earlier stacked merge
incident; #19–#22, #27–#31 are on main. Issue
[#26](https://github.com/dmarx/simple-substrate/issues/26) tracks concurrent
authorship and serialized publication.

| Item | Current value |
| --- | --- |
| Authority | `refs/heads/main` (unprotected at inspection) |
| Native generation | 17 |
| Native head | `f9f024f7-4290-48cd-a913-3f64b37f6d72` |
| Snapshot SHA-256 | `da3e75aa3abbb71e01431d04e5e3add2c5ae8c2368a55bcfcc76bac8553ca65f` |
| Profile SHA-256 | `e14bf3ec54c92aa73462e9f850de4f1bf0c1b04580f971a0dddb4481676699a9` |
| Entries | 11: 3 Active decisions, 5 observations, 3 Proposed decisions |
| Open submission | `5ba28774-cdb0-4cf9-b6bd-f88d7a84df41` — additive observe-auto/propose-auto actions |
| Candidate | Generation 18, reviewed, **not published** |

The latest [authoritative inbox run](https://github.com/dmarx/simple-substrate/actions/runs/49478292373)
passed and reported that submission as reviewed. Candidate digest:
`ff67424f09f59099a6331d800cad3d28e9c2ed7d29b726efb03656070cfbf266`.
Do not use this old packet after main changes, including a docs-only
merge. Re-fetch and obtain a fresh packet and authorization. Existing
explicit-code actions remain; no-code actions become available only
after the native amendment is published. No other standing change is implied.

The published [index](../project-record/baseline/index.json) resolves
display labels to UUIDs. [Context](../project-record/baseline/CONTEXT.md)
is a generated brief. The generation-13 governing capture matches current
selected material, rendered text and configured view/parameters, but
not the current profile digest. This is a useful freshness signal, not
a reason to rewrite history.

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
python -I scripts/test_integrate_submission.py
python -I scripts/test_schema_revision.py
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
luria-record preview --db "$work/record" governing --inputs "$work/params.json"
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
id=5ba28774-cdb0-4cf9-b6bd-f88d7a84df41  # example: check inbox before use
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
  reversing deltas, requires the same profile digest, checks dependency
  commits and explicit guards; changed review needs renewed authorization.
  Not automatic semantic equivalence or dependency inference. Current
  snapshot export and rebase are full-scan small-record mechanisms.
- Profiles and SPARQL/templates are trusted project configuration;
  not a secure untrusted query service. No cross-process write contract,
  distributed convergence, full legacy lint parity or general migration.

## Evidence ledger (implementation, not standing)

| Evidence | What it establishes / limits |
| --- | --- |
| [Oxigraph build 49411438785](https://github.com/dmarx/oxigraph/actions/runs/49411438785), [#9](https://github.com/dmarx/simple-substrate/pull/9) | Actual checked update native binding, candidate veto and regression tests |
| [Scale run 49415210707](https://github.com/dmarx/simple-substrate/actions/runs/49415210707), [report](../reports/implementation-scale.md) | 100K synthetic floor; not 1M/10M or concurrent candidate workload |
| [Corpus run 49416443519](https://github.com/dmarx/simple-substrate/actions/runs/49416443519) | 14,096 Nucleation documents, 45,389 semantic held edges, exact source digests, 13 scoped clingo witnesses matched; not lossless migration/full lint parity |
| [Installed SDK 49430898424](https://github.com/dmarx/simple-substrate/actions/runs/49430898424), [bounded revision #22](https://github.com/dmarx/simple-substrate/pull/22) | Clean wheel/CLI installation, bounded migration, not production distribution |
| [#18](https://github.com/dmarx/simple-substrate/pull/18), [#20](https://github.com/dmarx/simple-substrate/pull/20), [#21](https://github.com/dmarx/simple-substrate/pull/21) | Actual generation 15–17 integration, observation, native grammar extension and first use |
| [#28 CI](https://github.com/dmarx/simple-substrate/actions/runs/49474876935), [#29 CI](https://github.com/dmarx/simple-substrate/actions/runs/49476582984) | Disposable concurrent intents, label allocation, stale guards, actual Git staging and retry recovery |
| [#30 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477321378), [#31 CI](https://github.com/dmarx/simple-substrate/actions/runs/49477485318), [main inbox](https://github.com/dmarx/simple-substrate/actions/runs/49478292373) | Proposed real no-code actions and working read-only review packets; pending integration and real parallel-author exercise |

For the corpus experiment use read-only pinned fixtures:
Luria `6a9d836918445dae08bdeeaad90b2daa9b8c6bb8`,
Nucleation `09e09f9ec8296e8e714388e2cd042505d6a5990a`,
Anthology of the SOTA `ec878ed7440fb38b1531f49c792b44f284bf6502`.
See the [pilot README](../experiments/luria_sdk/README.md) and workflow.
Do not alter their authoritative source records. The benchmark workflow
has a manual 1m option, not yet verified here; inspect its output status
for timeout rather than treating CI success alone as a performance result.

## First tasks for the next developer

1. Re-fetch main; inspect inbox, current settings and CI. Confirm with
   owner how main protection and authenticated approval should work.
2. Get separate authorized integration of the display-label amendment;
   perform the real independent code-free contribution exercise in the
   roadmap. Record observed evidence and gaps, not unsupported claims.
3. Reconcile intrinsic history auditing (#25) with the current adapter,
   then prioritize measured incrementality and 1M workload before broad
   architectural expansion. Coordinate multi-operation and migration
   work with the actual needs revealed by the exercise.

Use small direct-to-main PRs. Keep code-only work separate from native
knowledge integrations. Include tests for changed behavior and failure
cases; preserve old artifacts; identify fixture-only evidence as such.
Do not merge on behalf of an owner without actual approval. Update this
handoff with inspected commit, record generation, unresolved blockers
and next steps when the work changes.
