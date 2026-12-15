# Simple Substrate project record

The accepted `baseline/base.nq` is the published native record and history.
Local databases are replicas. The original profile and seed are bootstrap
inputs only; the current profile is inside the native snapshot. Never
regenerate the baseline from those inputs. No RocksDB files are committed.
The first contribution, PROP-003, was integrated in PR #18 as Proposed
at generation 15; its exact artifacts are retained in contributions/PROP-003.
The record is accepted on this branch, not necessarily present on main.

## Repeated collaboration

1. Orient using baseline/CONTEXT.md and index.json. Read the actual native
   profile with luria-record profile/discover after restoring if necessary.
2. Draft against baseline/base.json; put the JSON in pending/contribution.json
   on a branch (optionally include pending/review.json). Do not change the
   baseline. Open a PR against the accepted publication branch.
3. The read-only workflow restores the actual PR base, runs native review,
   applies in an isolated database and emits the candidate successor files.
   Policy rejection, stale bases or mismatched reviews fail closed.
4. Replace baseline with those exact generated artifacts, copy the new
   contributions/<contribution UUID> directory, and remove pending files.
   The workflow independently replays from the actual PR base and verifies
   every resulting byte, including context/index and receipt. Existing
   contribution archives must remain unchanged.
5. An authorized reviewer may merge. Integrating a Proposed entry does
   not endorse it. Standing changes are separate configured actions.

Publication config (publication.json) defines the read-only index query,
view selection and historical capture pointers. It is separate from the
native profile's action and policy definitions. Changes to publication
config must be separate from integration. Existing historical capture
identities are retained; the index explicitly reports whether their
selection, rendered text, profile and view still match the current view.
The wrapper supports any currently supported portable action or additive
profile amendment, one per PR. No automatic merge, signature, general
schema migration, conflict resolution or service. The Git PR base is a
trusted artifact; the workflow does not authorize a contributor.
The original bootstrap and first-integration scripts remain historical
fixtures, not alternate publication commands.
