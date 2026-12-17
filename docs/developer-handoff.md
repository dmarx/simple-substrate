# Developer handoff

**Runbook, not state.** This page holds only what cannot be derived from
the native record: how to install, test, inquire and contribute, and which
contracts to preserve. Current record state and priorities are generated
on every publication and verified byte-for-byte in CI:

- [Record state](../project-record/baseline/STATE.md): generation, head,
  snapshot/profile digests, entries by scheme and standing, everything
  awaiting an explicit standing decision, adopted commitments and
  operative procedure descriptions.
- [Roadmap](../project-record/baseline/ROADMAP.md): working priorities,
  goals and requirements, from native entries.
- [Project context](../project-record/baseline/CONTEXT.md): governing,
  observation and proposal views; [index](../project-record/baseline/index.json)
  resolves display labels to UUIDs.

Do not copy record state into this page; it goes stale. If something a
collaborator needs is missing from those documents, file it natively or
add a section to `publication.json` (see [Generated documents](#generated-documents)).

## Start here

Read the [product vision and requirements](requirements.md), then the
[acceptance ledger](acceptance.md) for per-requirement evidence and gaps,
then the generated state and roadmap above. Requirement IDs (K1, C3, I2, …)
are being transcribed into native REQUIREMENT entries; where a native entry
exists it is authoritative over the Markdown wording.

Simple Substrate is an embedded Python 3.11+ graph and attributed-material
<!-- cite native-engine: governed-by ADR-001 #d97371c9c699 — Engine choice; binding pin is implementation-specific. -->kernel backed by Oxigraph 0.5.14.<!-- /cite native-engine --> Luria SDK is the optional configurable
interaction layer in this repo; [dmarx/luria](https://github.com/dmarx/luria)
remains a separate shipping implementation. The clean-slate effort did not
inherit the experimental [luria-substrate](https://github.com/dmarx/luria-substrate)
journal <!-- cite separate-material: governed-by ADR-002 #5a59efc7403d — Adopted native material authority. -->or use [FancyDoc](https://github.com/dmarx/fancydoc) as a second
material authority.<!-- /cite separate-material --> <!-- cite sdk: governed-by ADR-003 #ecdb6a1add88 — Project-specific SDK pilot, not universal ontology. -->The project profile is an example, not a canonical
ontology.<!-- /cite sdk --> Scheme and standing are separate: a Proposed entry is filed,
not adopted, and Active is adoption, not fulfillment.

Two independent native records live here, each with its own grammar,
history and publication chain:

- [`project-record/`](../project-record/README.md): the backend project
  journal (decisions, requirements, observations, procedures, …).
- [`sdk-record/`](../sdk-record/README.md): the Luria SDK design journal.
  Cross-record references are explicit pinned citations, not shared standing.

| Path | Responsibility |
| --- | --- |
| `simple_substrate/store.py`, `material.py` | Generic graph/material/history kernel; one owning handle and atomic native update |
| `luria_sdk/runtime.py` | Profile validation, action plan/stage, views, captures, additive amendments |
| `luria_sdk/documents.py` | Named Markdown documents rendered from a descriptor, index rows and native views |
| `luria_sdk/native_checks.py` | Checks as native entries: validation, the governing set (base Active plus checks a filing activates), blocking vs advisory ([native checks](native-checks.md)) |
| `luria_sdk/revision.py`, `relabel.py`, `reclassify.py`, `nativize.py` | Bounded explicit vocabulary-term, display-label, scheme and profile-check-to-entry migrations |
| `luria_sdk/insertion.py`, `mediate.py` | Configured typed edge insertion and optional advisory mediation |
| `luria_sdk/reconciliation.py` | Historical profile recovery, additive reconciliation and opt-in create compatibility |
| `luria_sdk/transport.py` | Trusted canonical snapshot/restore, native review veto, exact-delta apply |
| `luria_sdk/concurrent.py` | Format 3 intents, immutable inspected base, stable identities, guards/dependencies and review differences |
| `luria_sdk/cli.py`, `catalog.py` | Installable `luria-record` CLI; optional legacy catalog normalization |
| `scripts/publish_record.py`, `direct_publication.py` | Configured projections, candidate generation, exact transition and projection-refresh verification |
| `scripts/chain.py` | Prepares and replays an ordered chain in one native replica: one restore, per-step review/apply/serialization, projections once for the final state |
| `scripts/refresh_projections.py` | Regenerate derived baseline files after a config or projection-code change |
| `scripts/burn_preview.py` | Disposable Markdown filing previews in `burn/` (never authoritative) |
| `scripts/record_site.py` | Static human record for GitHub Pages ([guide](human-record.md)) |
| `scripts/authorization.py`, `integrate_submission.py`, `batch_publication.py`, `review_inbox.py`, `submissions.py` | Legacy authorization/inbox path and submitted-file rules, retained for historical replay |
| `scripts/project_publication.py`, `integrate_project_contribution.py`, `verify_project_publication.py`, `mechanism_fixture.py` | Initial publication and pinned historical mechanism inputs, retained for replay regressions |
| `scripts/sdk_record.py` | Bootstrap and verify the separate SDK journal |
| `scripts/ci_regression_scope.py` | CI regression scope from exact Git trees |
| `experiments/` | Pinned corpus migration, storage, telemetry and sensor rehearsals; historical probes. Not installed SDK contracts |
| `tests/`, `scripts/test_*.py`, `.github/workflows/` | Kernel, installed SDK, publication, concurrent authoring, migration and integration regressions |

Further design notes: [architecture](architecture.md), [SDK](sdk.md),
[concurrent authorship](concurrent-authorship.md),
[dependent authoring](dependent-authoring.md),
[profile reconciliation](profile-reconciliation.md),
[schema revision](schema-revision.md), [scheme and standing](scheme-standing.md),
[CI publication verification](ci-publication-verification.md).
Some experimental READMEs describe their original PR-era scope; use the
current code and native profile for the actual interface.

## Install and test

Use separate environments for stock and checked-update PyOxigraph. The
stock wheel is enough for ordinary kernel writes, the kernel unit tests
and read-only projections (`burn_preview`, `record_site`).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[sdk]'
python -m unittest discover -s tests -v
luria-record capabilities
```

Strict profiles, portable review/apply and publication need the patched
fork ([dmarx/oxigraph PR #1](https://github.com/dmarx/oxigraph/pull/1),
pinned commit `19d3e5d2908b543a12af334c7ef4b2972479588c`), which has the
**same version string** as stock 0.5.14: never identify it by version.

**Prefer the prebuilt wheel** over a local Rust build (slow). Publication
CI pins the `installed-sdk-patched` artifact of
[run 49430898424](https://github.com/dmarx/simple-substrate/actions/runs/49430898424)
(Linux x86_64, manylinux_2_38, so glibc ≥ 2.38; expires 2027-03-15). Any
later successful `Installed SDK wheel` run uploads an equivalent artifact.

```sh
gh run download 49430898424 -R dmarx/simple-substrate -n installed-sdk-patched -D verified-build
(cd verified-build && sha256sum -c dist/SHA256SUMS)
python3 -m venv .venv-patched
. .venv-patched/bin/activate
python -m pip install verified-build/native-wheels/pyoxigraph*.whl
python -m pip install -e '.[sdk]'
python -c 'from pyoxigraph import Store; assert hasattr(Store, "checked_update")'
luria-record capabilities   # expect "checked_update": true
```

Without `gh`, download the artifact zip through the GitHub REST API
(`actions/artifacts/{id}/zip`). Only if no artifact is available, build
from the pinned commit with recursive submodules and locked dependencies:

```sh
# In a separate clone of dmarx/oxigraph, inside the target environment:
git checkout 19d3e5d2908b543a12af334c7ef4b2972479588c
git submodule update --init --recursive
python -m pip install 'maturin>=1,<2'
maturin build --manifest-path python/Cargo.toml --interpreter python \
  --out wheels --locked --features abi3
python -m pip install --force-reinstall wheels/*.whl
```

This is a pinned-source development recipe, not a supported distribution
or bit-reproducibility guarantee. Run the complete suite with the patched
binding; the script regressions are standalone programs, not unittest
modules (`python -m unittest scripts/...` runs no tests):

```sh
python -m unittest discover -s tests
for t in scripts/test_*.py; do python -I "$t" || echo "FAILED $t"; done
```

On stock PyOxigraph most script regressions stop with
`CapabilityUnavailable`; that is expected, not a regression. The scripts
create disposable databases and Git repositories; never replace the real
record with fixture outputs. Kernel CI covers Python 3.11–3.13; installed
and native verification is Linux only, not a Windows/macOS support claim.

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

## Contributing knowledge

The [record runbook](../project-record/README.md) is the operative source;
the native PROC-002/PROT-002 entries describe the filing workflow and
PROC-003 the optional "file as you go" participation mode (see the
generated state for their current standing). In brief:

1. Fetch main and orient on the generated state, context and live profile
   (`luria-record discover/profile` on a restored replica;
   `luria-record check` reports every governing check, including advisory
   ones). Check for duplicates among existing entries. Draft, review and
   apply through the CLI or SDK rather than hand-writing payloads, and
   record any gap you hit as an observation (GL-008).
2. Draft a portable intent against `project-record/baseline/base.json`
   with `luria-record draft`. Format 1: exact-base action or additive
   profile amendment (a grammar change plus its first use, atomically).
   Format 2: bounded migration. Format 3 (`--concurrent --allow-rebase`):
   single-action concurrent intents; add `--allow-profile-extension` for
   creates that may cross additive profile changes, `--depends-on UUID`
   for unpublished prerequisites and `--requires FILE` for exact field
   preconditions. See [dependent authoring](dependent-authoring.md) and
   [profile reconciliation](profile-reconciliation.md). A contribution
   UUID is distinct from the entry UUID it creates (`luria-record identity`).
3. Generate the complete checked candidate with
   `python -I scripts/direct_publication.py --record project-record --output DIR --contribution INTENT.json`
   (repeat `--contribution` in dependency order), copy it into one branch,
   run `python -I scripts/refresh_projections.py --record project-record`
   to write configured document mirrors (the root `README.md`), and open
   one PR. GitHub-only authors can instead add temporary
   `submitted/<id>.json` files and use the PR's candidate-integration
   artifact, replacing them with the generated baseline and archives on the
   same PR before merge.
4. CI replays the transition against the actual target and verifies every
   derived file, including the generated documents. Publication is the
   receipt reachable from main, not a green check or a ready PR. File each
   entry in its intended standing (GL-006): when it is being adopted, put
   the create action and the adopting action with its recorded basis in the
   same chain. Keep an entry Proposed only deliberately, and say why.
   Adopting actions with `rebase` need an exact `requires` precondition
   (e.g. status equals Proposed).

No explicit authorization artifact is required for direct filing; POL-001
is Withdrawn and the persistent inbox is being retired
([#120](https://github.com/dmarx/simple-substrate/issues/120)). Files left in
`project-record/submitted/` are unpublished drafts, many authored against
older bases: presence is neither eligibility nor publication. Re-review
them against the current baseline before relying on them.

**Merge hazards:** main has no branch protection or required checks. Local
ref guards do not lock the remote. Do not force-push to repair ancestry,
hand-merge competing successor snapshots, or relax exact-base checks. If
main advances, regenerate against the new baseline (only native
reconciliation may accept a stale authored intent). File the reasons for a
code change in the same PR as the code by default (GL-007). Separate them
when the code is on the verification path (`publish_record.py` and its
replay modules, the SDK runtime, the publication workflow), since CI
verifies a PR with that PR's own code, and when `publication.json` changes:
the verifier refuses a config change combined with a native transition.

## Generated documents

`project-record/publication.json` may declare `documents`: named Markdown
files written next to `CONTEXT.md` on every publication and hashed in
`index.json`. Each document has a `path` (`UPPER.md`), `title`, optional
`intro`, optional `mirror` and ordered `sections`. A `mirror` is a
repository path (relative to the directory holding the record, e.g.
`README.md`) that must hold an exact copy of the document: publication
verification refuses any PR whose mirror differs, and
`scripts/refresh_projections.py` writes it.

| Kind | Fields | Renders |
| --- | --- | --- |
| `descriptor` | `label` | Generation, head, digests, entry counts by scheme and standing |
| `entries` | `label`, optional `status`, `schemes`, `empty` | Table of matching index rows (label, scheme, standing, title, UUID) |
| `view` | `name`, `parameters`, optional `preferred_views`, `optional`, `label` | An installed native view, exactly as `luria-record preview` renders it |

To change what is generated, edit `publication.json` (or the projection
code), run `python -I scripts/refresh_projections.py --record project-record`
with the SDK installed, and open a PR containing only that change. CI
verifies it as a *projection refresh*: the native snapshot must be
unchanged and every derived file must equal what the new configuration
produces. To change *content*, file native knowledge instead; the
documents follow at the next publication.

The repository README is such a document. Its text is native `SECTION`
entries (`document` README, four-digit `position`, `source`, optional
`verification`, `grounds` links to the knowledge each part relies on),
rendered in order by the `readme` view; each part's footer lists its
grounds with their current standing and flags any that are Withdrawn or
Superseded. Change it with `add-section`, `revise-section`, `move-section`,
`retire-section`, `ground-section` and `unground-section`.
`tests/test_readme.py` runs its Python examples in order, resolves its
relative links and refuses a stale-ground flag.

## Contracts to preserve

- UUIDs identify objects, assertions, references and material. Display
  labels are properties, not identity. Native actions can allocate
  serial labels within the candidate; projects must constrain uniqueness
  and reuse. <!-- cite immutable-labels: evidence OBS-007 #dda112c67080, executed-by contribution:5ba28774-cdb0-4cf9-b6bd-f88d7a84df41 #b0d3f5b7d6df — The live label amendment retained original bytes; Native amendment introduced no-code label allocation. -->Never rewrite historical material to concretize a label.<!-- /cite immutable-labels -->
- Assertions are individually addressable (parallel and meta-assertions
  allowed); retiring changes the live structural type, not its historical
  descriptor. Queries must select live types explicitly.
- Fragments are immutable attributed text; selections use Unicode code
  points; compositions preserve ordered occurrences and exact origins.
  SDK whole-body correction is not character-level provenance-preserving
  composition editing. Capture selected material and rendered text
  separately.
- Graph, material, commit metadata and net add/remove history commit in
  one native update. <!-- cite native-checks: evidence OBS-003 #06971dd2ed78, specified-by tests/test_checks.py::StockBoundary::test_missing_capability_poisons_transaction #1a6609350a25 — Native checked-update capability verification; the test asserts that a check without checked_update raises CapabilityUnavailable and commits nothing. -->Missing checked-update capability fails closed.<!-- /cite native-checks -->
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
  bounded reconciliation contract. A changed review must be re-inspected;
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
per-requirement evidence index (E1–E17 at its last update). Newer verified
slices worth reusing:

| Evidence | What to reuse / limits |
| --- | --- |
| [Nucleation migration](nucleation-migration.md), [49498331526](https://github.com/dmarx/simple-substrate/actions/runs/49498331526) | Exact held/support and 13 pattern witness sets on 14,096 entries; assertion-first query 1.974s versus prior 1,149.55s. No persisted derived graph or general incrementality. |
| [Storage and maintenance](../experiments/nucleation-storage/README.md), [49498724018](https://github.com/dmarx/simple-substrate/actions/runs/49498724018) | 913,602 quads, verified full reconstruction (~207 MB versus ~820 MB original), historical readback, 200 revisions and flush cadence. Trusted closed-replica maintenance, not crash-safe authority transfer. |
| [Profile reconciliation](profile-reconciliation.md), [OBS-007/008](../project-record/baseline/CONTEXT.md) | Live G17–G19 additive and G24–G26 opt-in create reconciliation, unchanged original envelopes, fresh authorization. Not independent multi-user acceptance. |
| [Temporal observability](../experiments/workflow-observability/README.md), [federation](../experiments/workflow-observability/FEDERATION.md), [49646762823](https://github.com/dmarx/simple-substrate/actions/runs/49646762823) | 98-event cadence, selective migration and pinned offline remotes. Disposable records; no production collector, cross-record transaction or authority transfer. |
| [Git file sensor](../experiments/git-file-sensor/README.md), [attribution](../experiments/git-file-sensor/ATTRIBUTION.md), [49664236418](https://github.com/dmarx/simple-substrate/actions/runs/49664236418) | Exact metadata-only historical source selections, conservative endpoint correspondence, transitive explicit-reliance findings, typed code-rationale attribution rehearsal. No general dependency inference or automatic sensor admission. |
| [Remote records](../experiments/remotes/README.md) | First slice of WS-020: remotes registered as native `REMOTE` entries, with pins moved by ordinary filings. Material cites a published native record's entries by identity (`[[SDK:<uuid>]]`), resolved offline through a committed lock against the snapshot at the pin. Upstream Luria's file layout (`[[NUC:CODE]]`) is supported as migration machinery. No rendering or native findings yet, and the project record doesn't have the scheme yet. |
| [In-force conversion](../experiments/in-force-conversion/README.md) | First WS-007 conversion slice: imports a designed check, not the legacy linter's in-force findings. Nucleation's working-documents gate becomes a blocking native check over converted citations, successions and a `working-document` role; a mention beside the successor is history. Equal to the legacy gate on nucleation and on planted retired citations; the legacy classes not imported are listed with their volumes. |

For the newer corpus rehearsal use the pinned Nucleation and legacy Luria
versions in [nucleation-migration.md](nucleation-migration.md), not the earlier
pilot's pins. The [original pilot](../experiments/luria_sdk/README.md) retains
its own read-only Luria/Nucleation/Anthology fixture pins. Do not alter
authoritative source records. The scale workflow has a manual 1m option,
not yet verified here; inspect output status for timeout rather than
treating CI success alone as performance evidence.

## Maintaining this page

Update this page only when the way of working changes (install, test,
contribution mechanics, contracts). `tests/test_handoff.py` fails when a
module is missing from the map above or a cited record label no longer
exists; prefer linking the generated documents to restating an entry's
standing here. Record state, priorities and decisions
belong in the native record, where they are generated into the documents
above. Do not merge on behalf of the owner without actual approval.
