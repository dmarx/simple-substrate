# Project-specific workflow observability experiment

**Question:** can Simple Substrate model and query our development cadence
using its existing kernel and SDK, without adding a universal timestamp
primitive or requiring a reviewed PR for every telemetry event?

This is an isolated experiment, not a modification of the authoritative
project record, not a new permission to bypass authorized integration, and
not an adoption of a timestamp standard. The project-local ontology is
built additively from the current record profile. Run against a disposable
restored snapshot; the original record is read-only.

## Temporal semantics

- Native generation is logical publication order. Imported events have
  native commit generations, but these are *ingestion* order and do not
  assert when the event originally occurred.
- An event has provider-reported UTC occurrence time. For an execution,
  occurrence is start and completion is an independent time. Provider job
  record creation is a third, optional timestamp, not assumed to be queue
  arrival. Store original ISO UTC text plus validated integer epoch seconds
  for numeric queries. This is project-local representation, not an SDK
  timestamp datatype.
- Collector observation time is optional, separate from occurrence time.
  The historical sample does not have reliable observation times; do not
  fill them from Git dates, import time, or guessed chat timestamps.
- A provider-scoped occurrence key includes run ID, attempt, job ID and
  step number where relevant. Distinct attempts must not overwrite each
  other. Correlation identifies a collaboration episode; PR number and
  exact Git SHA identify source context. Source URL and payload digest
  preserve provenance. No claim of independently authenticated events.

The new WORKFLOW_EVENT scheme has Recorded standing, an EVT- display
label, typed event_kind (PR opened/merged, job execution, step execution),
correlation, time fields, external IDs, provenance and independently
addressed body material. An event can be recorded without assigning
temporal fields to every knowledge scheme. Observations of a phenomenon,
policy applicability periods, decision effective times, and material
publication dates should be introduced separately when needed; their
meanings differ from workflow events.

The existing SDK timeline view selects body references in chronological
order. Its renderer only receives material, not arbitrary structured
query rows. The additional cadence query in queries.py uses structured
native fields, joining source events by explicit correlation and PR.
The Python report computes elapsed seconds without parsing material prose.
This exposes a concrete possible future SDK feature: configured views
that project or aggregate structured rows, not just body selections.
No SDK or kernel changes are included.

## Actual source data

github-sample.json contains a retained projection of the GitHub REST PR
and job records for PRs #52, #53, #54, December 15, 2026. Each row carries
its source URL and exact Git head. Six publication jobs, their recorded
creation/start/completion times, run attempts, and 86 executed steps are
retained. Skipped steps are excluded; successful zero-second steps are
retained. This is the three-PR live reconciliation episode, not a full
repository timeline. Pages and chat events are excluded. The data is
provider-reported, with second-level resolution.

Expected native query-derived result:

| Metric | Seconds |
|---|---:|
| PR open to publication verification job complete | 538 |
| Verification complete to merge | 340 |
| Merge to authoritative review job complete | 70 |
| Authoritative review complete to next PR | 662 |
| Total serialized episode | 1610 |
| Candidate verification steps on PRs | 15 |

The elapsed time is not all execution time; publication completion is
not necessarily aggregate merge eligibility. Gap attribution to either
collaborator is not supported. The analysis requires one selected
successful publication job per PR phase; ambiguous retries and overlapping
cycles fail closed instead of silently picking a result or double-counting.
The ontology preserves multiple attempts; the initial analysis does not
yet define a general retry selection or critical-path policy.

## Run

Install the SDK with the same verified patched Oxigraph wheel used for
native publication (see project-publication.yml). Then:

    python -I experiments/workflow-observability/rehearse.py --output /tmp/workflow-observability

The rehearsal restores the current record in a temporary directory,
reviews and applies the additive profile, imports all 98 source events
through SDK action planning and native checks, queries the cadence and
renders the timeline. Import uses deterministic source-key-derived
commit and entry UUIDs, checks exact payload identity on retry and rejects
conflicting payloads. This is trusted local ingestion on a disposable
replica, not authorization for main. It verifies duplicate import leaves
the snapshot unchanged, a changed payload is rejected, and the old
profile remains historically readable. The outputs include report.json,
timeline.md, the profile/review, and a native snapshot of the experiment.
CI has a separate path-filtered rehearsal; this does not add another
regression step to every record-only PR.

## Next experiment

After the in-flight evaluation evidence is published and the decision
label normalization completes, derive the live ontology from the then
current profile and review it separately. Decide how to ingest telemetry
without recursively requiring an authorization PR for each event: a
separate attributed event dataset or purpose-specific append authority,
with explicit source admission, correction, retention and reconciliation
rules. No such authority is granted by this rehearsal. Capture actual
authorization/observation timestamps at the integration boundary, rather
than attempting to reconstruct chat time. Evaluate retry-rich and
concurrent episodes, notifications and a record-only CI fast path against
this baseline. Avoid hardwiring GitHub event semantics or clocks into the
substrate.
