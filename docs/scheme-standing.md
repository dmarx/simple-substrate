# Project grammar: scheme, standing and view

A scheme identifies what knowledge is. Standing is a project-defined
field, not another scheme. A configured view is a query and rendering
over native entries, not a separate kind of entry.

| Scheme | Interpretation | Labels for new entries |
| --- | --- | --- |
| OBSERVATION | Something observed | OBS- |
| CONCEPT | Project-local interpretation | CON- |
| DECISION | Choice or determination | DEC- via propose-decision |
| GUIDELINE | Recommended practice or convention | GL- |
| POLICY | Governing rule or obligation | POL- |

For decisions, guidelines and policies, Proposed, Active, Withdrawn and
Superseded describe standing. Only Active policies and decisions are
selected by governing-knowledge. Active guidelines are adopted
recommendations, not unconditional obligations. The proposed-knowledge
view selects Proposed entries across schemes. Existing native views
are retained for historical captures and legacy readers. Publication
slots explicitly prefer the new views when installed. Existing
published ADR-/PROP- labels and old actions are retained for
compatibility; new decisions use propose-decision rather than
propose-auto. Labels never determine scheme or standing.

New guideline/policy creates require scope/condition and observation
evidence; explicit adoption requires a recorded basis (action-local
conditional field requirement). Publication of a Proposed object is
not adoption. Policy material is not automatically executable SPARQL:
native candidate checks remain a separately configured enforcement
mechanism. Existing policy checks and the old decisions are unchanged.

The unintegrated fixture convention was revised explicitly by its
author at the owner's request from DECISION to GUIDELINE. Its original
submission remains inspectable at [G20's Git head](https://github.com/dmarx/simple-substrate/blob/cf5c2d8a3d0a5e9b6403c463f708d234dba263a6/project-record/submitted/621d6f1f-7adb-47a7-a6fe-7ef510e9a2b6.json); the
current submission keeps the same contribution UUID and hence same
first allocated entry UUID. No previously published record is
reclassified. The change is not an assertion of general scheme
migration capability.

Publish the other three G19 intents first: they do not contain the
cross-profile extension opt-in. The new additive amendment with first
use may be reviewed against the later native head with its authored
G20 descriptor intact. Review/authorize each transition separately.


## Display label normalization

Permanent UUIDs, not display labels, preserve historical continuity.
The bounded reallocation migration reuses the existing scheme-based
allocator, clears noncanonical or missing labels in the candidate
plan, and allocates by native object-creation generation then UUID.
See [schema revision](schema-revision.md#reallocate-display-labels).
Legacy decision creators can be explicitly retired in the same
reviewed transition. Historical labels and action definitions remain
recoverable; the review records the old-to-new mapping by UUID.
Until that transition is published, the legacy labels and actions
remain current. Historical prose is not silently rewritten.
