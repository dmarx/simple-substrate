# Simple Substrate project record

The accepted `baseline/base.nq` is the published native record and history.
Local databases are replicas. The original profile and seed are bootstrap
inputs only; the current profile is inside the native snapshot. Never
regenerate the baseline from those inputs. No RocksDB files are committed.
The first contribution, PROP-003, was integrated in PR #18 as Proposed
at generation 15; its exact artifacts are retained in contributions/PROP-003.

## Direct filing (experimental default after POL-001 retirement)

Author a portable contribution against the native baseline as before. A new
publication no longer requires either a submission already on main or an
explicit authorization artifact. The exact authored contribution, native
review and native receipt are archived together; historical authorization
archives remain immutable. Git repository permissions and merge controls
still determine who can advance main. Filing a proposal does not adopt it.

From an up-to-date trusted checkout with the checked-update SDK:

    python -I scripts/direct_publication.py --record project-record --output /tmp/filing --contribution /tmp/intent.json

Repeat `--contribution` in the intended dependency order for a related chain.
The output is a complete checked candidate project-record directory. Each
native transition checks its committed effects and serialized successor.
The final publication PR independently replays against actual main; there
is no extra full chain replay during preparation unless requested with
`--replay` for diagnostics. The input checkout is unchanged. Copy the
candidate record into a contribution branch and open one PR to main. Do not
merge candidate snapshots by hand: CI replays against the actual target
native baseline. If the record advances, regenerate against the new baseline;
only native reconciliation may accept a stale authored intent. Unrelated Git
changes that leave the native baseline and configuration unchanged do not
invalidate the native review. No automatic push or merge is performed.

For GitHub-only contributors, temporarily add the authored file under
`submitted/<id>.json` on the contribution PR branch and use that PR's
candidate-integration artifact. Before merging, replace that temporary draft
with its generated baseline and three archive files **on the same PR**.
Do not merge the draft into main first. The final PR will independently replay the publication. Open the PR early
for navigation. Draft denotes that the author does not endorse the intended
content yet, not that CI is pending; content-ready PRs may still have
technical integration blockers. If a newly authored dependency closure
covers all the new intents and has one terminal intent, ordinary CI emits
one complete direct candidate under that terminal UUID, including all
native archives and the final baseline. No temporary workflow change is
needed. Unrelated drafts retain individual review. The existing explicit
local ordered-chain command remains available.

Existing submitted intents may be filed directly using their exact original
bytes and removing only the integrated submissions. Incompatible or blocked
intents remain untouched. There is no automatic sweep of the backlog.
The older authorization-based path remains available for compatibility, not
as an additional prerequisite. The sections below describe that legacy path.

## Disposable filing previews (`burn/`)

For readable filing PRs, use **Burn filing previews** from main (Actions →
Run workflow). Select a same-repository filing branch and `populate`.
This regenerates the root `burn/` folder with one Markdown page per new or
changed authored intent and, when the branch contains native database
changes, before/after pages for changed entries. Pages are grouped in one folder per
scheme and named by display label and title (for example
`branch/workstream/WS-001-enforce-authoritative-publication-on-the-repository-host.md`;
authored intents have no label yet, so `intents/<scheme>/<title>.md`). The
native UUID is stated inside each page; an identity prefix is appended only
when two titles would collide. Optionally supply the
successful Verify project publication run ID for the exact filing branch
head: the workflow downloads its existing candidate-integration artifact
and projects the checked candidate snapshots without running native
publication again. The Git fork base identifies branch-authored changes;
current main is the comparison base for native candidate effects. An old
inherited baseline or submission is not itself a new filing. Candidates are separate, not a fabricated combined
state. A changed base or mismatched run is refused.

The projection uses the installed SDK to resolve native body material,
effective fields, live outgoing assertions and profile differences. It is
not a second publication format, a complete RDF delta, a validation result,
or approval. Intent-only pages are explicitly identified as such. Their headers resolve
scheme, operation, intended standing and code allocation from the matching
authored profile (or label an accompanying proposed profile as unvalidated).
An unavailable authored grammar is shown as unresolved, never guessed
from an action name. Native snapshot pages expose actual scheme and standing. Source
envelopes, native checks and archive receipts remain authoritative. Markdown
is derived and must not be used to reconstruct the database.

Select `burn` to delete **all** contents of `burn/` from the filing branch.
Both operations commit only that folder, never main or the native record.
Clear the folder before merging a filing PR. Git history retains past
commits: this is disposable navigation, not secure erasure or a place to
put sensitive data. The workflow uses trusted main code, does not execute
filing-branch code, and does not force-push. GitHub's workflow token does
not trigger new PR CI on its own; finish with normal contributor updates
and obtain fresh required publication verification before merge.

Local equivalent (installed SDK, stock PyOxigraph is sufficient):

    python -I scripts/burn_preview.py --base /path/to/main/project-record --record project-record --out /tmp/burn-preview

Add `--candidates /path/to/extracted/candidate-integration` for native
candidate projections. Output must be a nonexistent directory; review it
before replacing a branch's burn folder. Neither local generation nor
cleanup changes native knowledge.

## Repeated collaboration (legacy inbox path)

1. Orient using baseline/CONTEXT.md and index.json. Read the actual native
   profile with luria-record profile/discover after restoring if necessary.
2. Draft against baseline/base.json and save the contribution as
   submitted/<contribution id>.json, named by its own `id`. Do not change
   the baseline. Open a PR against main. Any number of submissions can be
   open at once, in one PR or many.
3. The read-only workflow restores the actual PR base and reviews every
   added or changed submission against it. Each must be eligible on the
   current baseline, or the PR fails; each gets its own candidate
   publication (artifact and PUBLICATION_NEXT_CHUNK log lines, under
   <contribution id>/). Untouched submissions are not speculatively
   reviewed by default. Local diagnostics can opt in with
   `publish_record.py --review-unchanged`.
4. An integrator fetches main, obtains a fresh review packet, records an
   explicit authorization attestation and stages a local integration commit
   using the commands below. The exact submitted bytes, review, receipt and
   authorization are archived together; other submissions are unchanged.
5. An authorized reviewer may merge the integration PR into main. Integrating a Proposed entry does
   not endorse it. Standing changes are separate configured actions.

Format 2 and ordinary format 1 actions are exact-base. A format 1 additive
profile amendment can receive a fresh [bounded reconciliation review](../docs/profile-reconciliation.md)
without rewriting its authored descriptor. Format 3 supports opt-in bounded
semantic rebase with immutable authorship, explicit guards and dependencies.
An additional explicit create-only opt-in permits
[unchanged action grammar across additive profile extensions](../docs/profile-reconciliation.md#opt-in-create-intents-across-additive-profiles).
A blocked dependency may be submitted, but cannot publish. Every changed
review requires fresh explicit authorization. See [concurrent authorship](../docs/concurrent-authorship.md). To withdraw a submission, delete
its file. The retired pending/ slot is rejected.

Publication config (publication.json) defines the read-only index query,
view selection and historical capture pointers. It is separate from the
native profile's action and policy definitions. Changes to publication
config must be separate from integration. Existing historical capture
identities are retained; the index explicitly reports whether their
selection, rendered text, profile and view still match the current view.
The wrapper supports any currently supported portable action or additive
profile amendment, with either a single contribution or a bounded explicitly
reviewed ordered batch per integration PR. No automatic merge, signature, general
schema migration, conflict resolution or service. The Git PR base is a
trusted artifact; the workflow does not authorize a contributor.
The original bootstrap and first-integration scripts remain historical
fixtures, not alternate publication commands.

## Serialized integration (trusted local integrator)

Run from a checkout of the trusted implementation with the SDK extra and
checked-update wheel installed. Fetch the actual authoritative branch first:

    git fetch origin main
    python scripts/integrate_submission.py review UUID --expected-git-head "$(git rev-parse refs/remotes/origin/main)" > packet.json
    # Inspect the full packet before authorizing; this is a separate decision.
    python scripts/integrate_submission.py authorize --packet packet.json --actor "reviewer" --reason "Reviewed exact effects" > authorization.json
    python scripts/integrate_submission.py stage --authorization authorization.json

The last command returns a local integration branch and commit. Push that
branch and open a PR **to main**. No worktree edits, push or merge occur in
the tool. The receipt only becomes published after the actual main
contains it. A retry reuses the same candidate commit if the tree and
parent match, or reports the already published receipt after checking
native history. If fetched main changed, request a fresh review. Re-fetch
before retrying; a local remote-tracking ref is not a live remote lock.

The packet binds the original submitted bytes, exact native review,
integration descriptor and inspected Git commit. The attestation is
caller-asserted, not a signature or authenticated identity. CI checks
its content, requires a preexisting submission, independently replays
the transition, and rejects record changes targeting branches other
than main. Configure main protection requiring the publication check,
up-to-date branches or a merge queue, and appropriate reviewers; the
integrator has no authority to enforce GitHub repository settings.
The publication workflow runs on every PR so it can be a required check;
the merge-group check supports one integration publication (single or batch)
per group. Do not queue competing integrations against the same head.
No background publisher or privileged CI token is necessary.

## Dependent authoring: compose objects in one batch

For SDK consumers and projects configuring their own grammar or transport,
see [configuring dependent authoring and composition guards](../docs/dependent-authoring.md).

An author can submit a set of related creations in the same submission PR,
including objects that refer to other entries created by that set. Assign
contribution UUIDs before drafting and use the SDK's deterministic
`luria-record identity UUID` for each create action's future entry identity.
Put the actual entry UUID in the typed reference input and the predecessor
*contribution* UUID in `depends_on`. A predicted entry is not proof that
it exists: the native review checks that every declared predecessor has
committed and each reference resolves to an allowed scheme.

For unchanged existing grammar, use format-3 intents with explicit
rebase and dependencies. If a dependent create introduces its scheme in
a bounded additive amendment, format 1 also supports optional nonempty
`depends_on`, using `draft --profile ... --action ... --inputs ...
--depends-on UUID` (repeat as needed). Both the grammar-introducing
constituent and the dependent create can carry the same authored additive
profile. The existing reconciliation mechanism checks historical ancestry
and identical declarations; when already installed, the declarations
are accounted for as already present. The dependent action must create in
a scheme introduced relative to the authored profile. This is not a
general schema migration or multi-action native transaction.

Submission PR review checks a blocked submission's present dependency
closure in predecessor-first order in disposable candidates. Missing
external predecessors may remain blocked; cycles, invalid references,
incompatible grammar, or ineligible steps do not become eligible by
mere submission. The authoritative inbox batch reviewer can then
sequence the related creations together. Explicit batch orders may include any finite number of eligible members.
Submission dependency review is not subject to a publication count limit.
The owner reviews the entire exact ordered chain and authorizes it once.
No constituent need be separately published to main before the composite.
No automatic adoption or execution of a composed policy/procedure follows.

The original contribution bytes and each native transaction/receipt remain
independent. Only the final batch snapshot is published to main. A batch
can contain unrelated eligible contributions too; inspect its exact
membership before authorizing. This supports ordered acyclic creation,
not cyclic references between simultaneously new entities.

## Ordered batch integration (two or more contributions)

For several already submitted intents, review and authorize **one ordered
chain** instead of repeating the Git publication cycle for each native
commit. The main inbox workflow proposes a deterministic eligible batch
(ordinary intents before profile amendments, UUID tie break, retry
blocked dependencies after each successful step). This is a suggested
order, not authorization. It considers the entire inbox and stops when
no remaining contribution can be applied. It may leave incompatible or
blocked members in the inbox. For an explicitly chosen order, run:

    git fetch origin main
    python scripts/batch_publication.py --git-head "$(git rev-parse refs/remotes/origin/main)" \
      --id FIRST_UUID --id SECOND_UUID --output /tmp/batch-review

Inspect /tmp/batch-review/packet.json and summary.json, including **every**
intermediate review and result. An explicit order fails if a member cannot
be applied. The batch packet binds the starting Git head, the ordered
original submission digests, complete native reviews and exact successor
descriptors. Each step has its own native generation, identity, checks
and receipt, and is reviewed against the preceding candidate, not the
starting snapshot alone. Rebase and additive reconciliation remain
subject to their existing constraints.

    python scripts/integrate_submission.py authorize --packet /tmp/batch-review/packet.json \
      --actor "reviewer" --reason "Reviewed entire ordered chain" > /tmp/batch-authorization.json
    python scripts/integrate_submission.py stage --authorization /tmp/batch-authorization.json

One explicit authorization covers all and only that ordered chain.
The format-2 batch authorization is archived identically with every
member; existing format-1 single-contribution authorizations are unchanged.
Stage produces one guarded Git candidate branch or recovers the complete
already-published batch. Push the candidate branch and open one PR to
main. A GitHub-only integrator can instead use the main artifact's
batch/baseline and batch/contributions, archive the same explicit
authorization in every selected archive, and remove exactly those
submissions. Never commit the review packet or summary outside the
authorization archive. Do not use a batch authorization for a prefix.

The verifier checks immutable archives and submitted bytes, the actual
target Git head, the entire authorized order and every intermediate
native review, check and result, then verifies the exact final baseline
and projections. No subset, reorder, extra withdrawal, changed intent,
or stale target may publish under that authorization. A failed step
discards the disposable candidate, not a partially advanced primary
record. A different ordered chain or moved main requires a new packet
and explicit authorization. Multiple native transactions become reachable
together in one Git publication; this is not a new native atomic
multi-operation transaction or a relaxed authority contract.
There is no fixed member-count ceiling on staging or authorization.
Each native step is physically committed separately on a disposable
record. If a real WAL, memory, disk, runtime or transport budget warrants
limiting physical work, measure it independently of the number of intents
in the authorized chain. A failed/incomplete replay cannot publish a prefix.
Current CI and artifact transport have finite resources; this is not a
claim of arbitrary-scale execution performance. See issue #101.

This is a bounded workflow improvement, not automatic publication,
authenticated approval, or a grant of standing. The owner must still
review the proposed order and exact effects, and main protection remains
a deployment prerequisite.

## GitHub-only review

On a manual workflow run on main with `review_inbox` enabled (the default
for manual runs), the read-only publication workflow reviews the authoritative
inbox. Ordinary PRs still validate touched submissions and replay actual
integrations; pushes do not automatically regenerate speculative candidates. The
`authoritative-review` artifact contains inbox.json and, for each eligible
submission UUID, packet.json plus the candidate baseline and archive.
When two or more can be sequenced, inbox.json also identifies a suggested
batch, with batch/packet.json, batch/summary.json, one final baseline and
each exact intermediate review/receipt in batch/contributions. The same text files are emitted as bounded PUBLICATION_NEXT_CHUNK log
lines. A blocked or stale submission is reported rather than published.
The packet identifies the exact main Git commit, not the submitting PR.
These artifacts are **reviews**, not authorization or publication.

An authorized integrator can inspect the packet, explicitly attest
authorization and stage the candidate with the local tool, or construct
an equivalent integration PR from the artifacts. Archive authorization.json
and remove the original submission; do not include packet.json in the
record. The publication check verifies that the authorized Git head is
the actual target commit in addition to replaying the exact native delta.
If main moves, request a new packet and authorization. CI has no Git
write token. Required checks and protected-main rules are still needed
to enforce the boundary.

## Human browsing

See the [human record publication guide](../docs/human-record.md) for the
read-only Pages site and downloadable previews. Publication of HTML is a
projection only; it does not authorize or integrate native changes.

## Atomic reference mediation

The exact-base `mediate-reference` v2 migration replaces a required plural
reference with a new typed grounding field and one explicitly authored
intermediary per existing source entry. It requires exact coverage of live
source assertions; preserves source identity, material and standing; retires
old assertions with replacement provenance; and stages profile and data in
one checked transaction. Endpoint and requiredness checks are derived from
the new field types and remain installed. It is not a general schema migration
or an automatic interpretation of observation material. Unrelated profile
changes are rejected. Existing portable intents are not silently rewritten.

## Optional mediation and configured insertion

`offer-reference-mediation` is a bounded exact-base profile transition. Unlike
`mediate-reference`, it preserves all existing direct assertions; both typed
paths are allowed, at least one ground is mandatory, and a named check with
`expect: null` returns exact direct-assertion witnesses without vetoing. Inspect
with `luria-record check` or native review. `insert-intermediary` actions bind
a source scheme/field, incoming field, outgoing field and an installed create
action. Invocation supplies `{assertion, intermediary}`; the outgoing target
is derived from the exact selected live assertion. Retirement, new material,
new typed links and replacement provenance are staged together. Current scope:
one selected indexed assertion, distinct source fields, fresh intermediary;
no invented interpretation, arbitrary rewrite DSL or implicit adoption.
