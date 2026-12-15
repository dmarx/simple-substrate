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
4. To integrate one submission: replace baseline with its candidate's
   files, copy its contributions/<contribution id> directory, and delete
   submitted/<contribution id>.json, all in one PR. The workflow replays it
   from the actual PR base and verifies every resulting byte, including
   context/index, receipt, and that the archived contribution is exactly
   what was submitted. An integration PR integrates one contribution and
   cannot add, change or withdraw other submissions. Existing contribution
   archives must remain unchanged.
5. An authorized reviewer may merge. Integrating a Proposed entry does
   not endorse it. Standing changes are separate configured actions.

Formats 1/2 are exact-base. Format 3 supports opt-in bounded semantic
rebase with immutable authorship, explicit guards and dependencies.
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
