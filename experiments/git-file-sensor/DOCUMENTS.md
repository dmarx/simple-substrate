# Git document sensor: selected clause justifications

[Citation spans](SPANS.md) tag a clause in the document itself, with a
stamp per citation instead of one anchor for the whole manifest. Clauses
move there one at a time; three have moved, and the rest are still here.

The Markdown remains authoritative *as external text in Git*; this is not
a decision to manage it as native material or derive published documents
from the record. The native record remains the authority for adopted
knowledge. The adapter is a first operational use of the existing
[Git source sensor](README.md), not a second change detector.

## Attribution

[document-justifications.json](document-justifications.json) binds 26
selected clauses across the acceptance ledger, developer handoff and
roadmap to 20 sources at Git commit
`ea82008b0ca8564171982b99e995d8c47aa0ab1f` / native G28.
Each clause has a local identifier, repository-relative path, half-open
Unicode codepoint range and human line range in a pinned Git blob. The
adapter reconstructs and verifies the existing sensor's full metadata-only
pin (including slice digest). No document text is copied into the manifest
or observation record. The whole documents are monitored separately so
changes to unselected text cannot imply freshness.

Justification relations are deliberately distinct:

| Relation | Source / interpretation |
| --- | --- |
| governed-by | An Active native decision, verified at the pinned record |
| evidence | Native observation or specific historical CI execution, with stated scope |
| proposed-scope | A Proposed entry, not governing authority |
| standing-of | Native entry whose standing is reported |
| interpreted-by | Native concept grounding the interpretation |
| executed-by | Actual archived contribution and native commit, with receipt generation and exact action name (null for a profile-only amendment) |

Native entry UUIDs identify the sources; labels are display hints only.
The exact pinned native descriptor and historical Git objects, not the
generated index or current mutable labels, establish what was cited.
For executed actions the adapter verifies the immutable contribution and
receipt blobs, action name, native commit identity and generation.
CI pointers name the actual run/job/markers used in the assessment;
the scan does **not** re-fetch logs or prove that historical CI evidence
remains available. A historical link is not a published native observation.

These are proposed, human-reviewable clause-to-source mappings, not proof
that each clause follows from its sources, exhaustive coverage, textual
authorship or a native adoption. Their sidecar representation avoids
requiring a new primary-record grammar before demonstrating the need.
A later native justification scheme could preserve these same exact pins
and distinguish evidence, governing basis, motivation and current reliance
as typed assertion occurrences.

## Observe

The [Git document sensor workflow](../../.github/workflows/document-sensor.yml)
runs on main pushes, pull requests to main and manual dispatch. PR scans
observe the exact candidate merge commit, not published main. The report
records the event, ref and exact observed commit and native descriptor;
an old report must not be reused as a claim about a later head. The sensor
does not fetch, push, alter Markdown, repin, approve, or publish any primary
record transition. CI has read-only permissions.

In a trusted full local clone with the SDK installed:

    python -I experiments/git-file-sensor/document_sensor.py \
      --head "$(git rev-parse HEAD)" --ref refs/heads/main \
      --event local-review --output /tmp/document-report

The ref label in this local example is caller-attested; supply the actual
observed branch/event. The scanner records the explicit commit as such.
The native snapshots are restored to disposable stores; the primary
record is never opened for mutation. For a persistent local observation
record, also supply a new/nonexistent or previously initialized
`--sensor-db` and its explicit UUID `--sensor-record-id`. The
existing sensor writer requires the pinned checked-update binding.

The report includes:

- Full-document change findings and selected clause correspondence using
  the existing Git sensor. Slice scope concerns exact endpoint text only;
  file changes require review of context and unselected material even
  if the clause itself relocated or remained unchanged.
- Exact historical native evidence fingerprints compared with the
  observed native snapshot (direct subject, owned material references
  and text hashes, outgoing assertions and scheme declaration). Changes
  or missing sources flag their dependent clauses. A changed native
  descriptor separately calls for review of the current-state overview.
- Metadata-only Git observations, justification links, current source
  states and the separate observation entry IDs, where persistence
  was requested. No automatic semantic equivalence, dependency inference
  for arbitrary SPARQL, or freshness of unselected clauses is claimed.

CI archives report.json, summary.md and a verified native snapshot of
the separate SOURCE_OBSERVATION batch (90-day artifact retention subject
to repository limits). The sensor producer has a stable identity; each
independently initialized CI batch has a distinct record UUID derived
from the run and attempt. These are not forks of a single authoritative
sensor history. Local persistent operation is supported with a caller
managed store; durable cross-run admission, retention beyond artifacts,
missed-event reconciliation, notifications and generic source registration
are separate deployment work. A failed or absent run is unknown, not a
fresh report. Endpoint scans do not establish intermediate-event coverage.

## Review and refresh

If a clause or evidence source changes, a reviewer inspects the old
pin, observed correspondence, source fingerprints and scope. An
unchanged observation is not a verdict of truth. Update or remove
a justification only after reviewing the new exact clause and evidence;
create a new reviewed manifest revision against an actual retained Git
commit and native descriptor. Never silently repin an old mapping.
Use a small PR; publication of this sidecar does not adopt a proposal.
If new material has no attribution, coverage is explicitly incomplete.

Initial pins are on published main before the pending handoff/roadmap
PR #66. They intentionally do not pretend that the draft has published.
When those changes land, the sensor should flag whole-document changes
and changed/ambiguous selections; review the affected mappings rather
than automatically transferring the old justifications.

## Enforcement and re-pinning

Each clause may set `"enforcement"`: `advisory` (the default: report and
artifact only), `warn` (a GitHub annotation at the clause's current line,
or its anchor line when its text is not found again) or `blocking` (an
error annotation, and on pull requests, where the workflow passes
`--enforce`, a failing check). All clauses start at `warn`: at their G28
anchor, 13 of 26 needed review and nothing had surfaced it.

A finding clears only by re-pinning, which is the recorded act of review
(`enforcement.py repin`). It moves the whole manifest's anchor to the
reviewed commit and refuses unless every flagged clause is acknowledged.
Clauses whose text is found again follow it; a changed or unresolved
clause needs an explicit new interval or removal. Alignment is per line,
so an edit beside an untouched clause on the same line leaves it
unresolved too. Native sources' recorded standing and labels are
refreshed at the new anchor, and the result must pass the same manifest
checks (a governing source must still be Active). Promote a clause to
`blocking` only once it is re-pinned and clean, so adoption never fails
on old drift.

### First re-pin (G28 to G234)

All 13 flagged clauses were reviewed and re-pinned at G234. Six cited
observations had byte-identical content; they were flagged only because
the source fingerprint includes the whole scheme declaration, which an
additive OBSERVATION amendment changed. Four clauses had only moved.
PROP-003 and PROP-004 had been adopted, so links naming PROP-003 as
proposed scope now name it as governing. `acceptance/E14-standing`
("PROP-004 remains Proposed") is kept: it records standing at E14 in an
evidence ledger, which is not rewritten. Two clauses re-wrapped or
reworded without changing meaning were located explicitly. The fingerprint
now covers only the scheme parts an entry relies on (the scheme's own
description and the definitions of fields the entry uses), so additive
growth no longer flags it; rescanned from the G28 anchor, only the four
real findings remain (`test_fingerprint.py`).

## Regression

    python -I experiments/git-file-sensor/test_document_sensor.py

The test uses a disposable clone at the pinned commit, verifies the
original mappings, changes unselected text, edits a selected clause,
changes a native evidence entry in a disposable replica without changing
the document, and rejects invalid blob and proposed-as-governing mappings.
The existing Git file sensor rehearsal runs it alongside selection and
implementation attribution tests. The operational workflow separately
observes the actual event commit.
