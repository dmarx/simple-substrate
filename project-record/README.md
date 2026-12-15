# Simple Substrate project record

The accepted `baseline/base.nq` is the published native record and history.
Local databases are replicas. The original profile and seed are bootstrap
inputs only; the current profile is inside the native snapshot. Never
regenerate the baseline from those inputs. No RocksDB files are committed.
The first contribution, PROP-003, was integrated in PR #18 as Proposed
at generation 15; its exact artifacts are retained in contributions/PROP-003.

## Repeated collaboration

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
   <contribution id>/). Submissions a PR does not touch are reported as
   SUBMISSION_ELIGIBLE or SUBMISSION_NOT_READY but never fail it.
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
profile amendment, one integration per PR. No automatic merge, signature, general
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
the merge-group check supports one integration transition per group.
No background publisher or privileged CI token is necessary.

## GitHub-only review

On pushes to main (or a manual workflow run on main), the read-only
publication workflow reviews the authoritative inbox. The
`authoritative-review` artifact contains inbox.json and, for each eligible
submission UUID, packet.json plus the candidate baseline and archive.
The same text files are emitted as bounded PUBLICATION_NEXT_CHUNK log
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
