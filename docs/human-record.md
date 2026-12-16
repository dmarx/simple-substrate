# Human record publication

The static human record is a disposable, read-only projection of the
accepted native baseline. It borrows the overview, UUID permalinks,
configured context, backlinks and exact source revision from the
[earlier Luria Substrate publication experiment](https://github.com/dmarx/luria-substrate/blob/9ec678caaf147fa4e20f800e3269ad236cb091f9/project/site.py),
without importing its journal, topology renderer or publication framework.

The overview links to configured context views, entries grouped by scheme
and standing, native commit history, captures and the current interaction
grammar. Entry pages show stored material, attributed leaf ranges, live
and retired relations with independent assertion IDs, backlinks and prior
material references. The UUID permalink survives a display-label change.
Configured views preserve exact selected reference order and link to
the corresponding material. Captures report the existing freshness
comparison; a historical capture is not asserted to be current. Every
page identifies the source Git revision and native snapshot/profile
digests. The site omits the submission inbox and candidate artifacts.

## Review published knowledge

The Review page provides an advisory work surface from installed native
views: open proposals, inquiries, hypotheses, requirements and evaluation
evidence, where the corresponding view exists. Links resolve to attributed
native material rather than unpublished mutation envelopes. The selected
views are project-specific presentation choices, not SDK semantics. An
empty view is shown as empty; a missing view is not synthesized. Inclusion
does not imply required action, endorsement, deficiency or fulfillment.
The page does not inspect submissions, generate candidates, or create
another durable queue. Review of recent changes links to native history.

## Local preview

From a clean trusted checkout with the SDK extra installed (stock
PyOxigraph suffices; this is committed-state inquiry, not native
candidate enforcement):

    python -m pip install '.[sdk]'
    python -I scripts/test_record_site.py
    python -I scripts/record_site.py --source-ref "$(git rev-parse HEAD)" --output _site --preview
    python -m http.server --directory _site 8000

Open http://localhost:8000/. Output must be a new directory. The script
restores the verified native snapshot into a disposable replica and
checks the existing projections, then renders deterministic escaped HTML.
The manifest records exact source, native head, membership and file
hashes; internal links and material anchors are checked. This is not a
general-purpose Markdown engine, complete historical per-entry browser,
intrinsic receipt-chain audit or authorization system.

## GitHub Pages

The [Human record Pages workflow](../.github/workflows/record-pages.yml)
builds and tests on PRs, pushes to main and manual runs. Download the
`human-record` artifact for an offline/PR preview. Only main builds can
deploy to the `github-pages` environment. The workflow uses GitHub
Actions Pages artifacts, not a mutable gh-pages knowledge branch.
Build permissions are read-only; the isolated deployment job has Pages
and OIDC permissions, not repository write access. It checks main still
points to the built source before deployment.

In repository Settings > Pages, select **GitHub Actions** as the
publication source (if necessary). Review environment protection and
visibility before the first deploy. The repository is public: treat
the projected accepted material as public; no private data should be
introduced into it. The workflow does not authenticate viewers, publish
unmerged submissions, approve contributions, or advance the native head.
If deployment fails, the downloadable artifact still permits human review.

## Scheme, standing and view

Scheme is the kind of entry; standing is a field such as Proposed or
Active. The Browse page includes every installed scheme, even empty ones.
The Schema page lists scheme fields, vocabulary terms, reference targets,
actions and views separately. The Views navigation identifies query
projections rather than suggesting new object types.

A publication view slot can specify a label and an explicitly named
`preferred_view`, or an ordered `preferred_views` list (not both). The
publisher selects the first installed preference, otherwise the original
slot name. An empty or ambiguous preference list is invalid. No native view definition is changed.
Both CONTEXT and Pages resolve the same slot. The original name remains
available to historical captures; their freshness compares the actual
selected view name and parameters. The proposed-knowledge slot switches
from the decision-only legacy view to a standing-based cross-scheme view
when the grammar extension is published. The governing slot prefers the combined commitment view when installed,
then the principles-aware view, then governing-knowledge, then its
legacy name. Only installed views are selected; at the current G35
baseline the effective governing view is unchanged. This preserves active
policies during independent scheme publication and includes adopted
principles, goals and requirements as their views become available,
without treating advisory guidelines or satisfaction assessments as
governing obligations.
