# Configurable collaboration surface — bounded pilot

Stacked on #12 (which depends on #11 and #9). No kernel changes. The
hardcoded project-record CLI remains an example, not the canonical model.
Use the same runtime for three independently configured projects.

The adapter uses Luria's pinned normalizing config reader, including shared
field/relation registry expansion. Discover actual local schemes, field
and reference metadata (label, blurb, vocabulary, cardinality, conditions,
derived/converse, invariants), existing view names, patterns and chains.
Do not execute legacy templates or claim equivalent legacy lint semantics.
The portable normalized catalog is a **projection**, not a lossless
replacement for luria.yaml. Keep original source config and its digest.

Each project supplies separate JSON action/view definitions. Generic
operations in this pilot: create an entry with material and declared
fields/references, or link existing entries using a declared relation.
No hardcoded domain scheme, status vocabulary or action names in the
runtime. Discover action contracts and view parameters before invocation.
Actions explicitly list input fields and fixed values. Validate selected
inputs, scalar/list shape, closed vocabulary, integer bounds, reference
scheme, derived-side prohibition and relation cardinality. Ordered plural
field values use one JSON literal; ordered reference occurrences use
explicit index on assertion nodes. This preserves order without claiming
the legacy derived primary-topic or converse behavior. No remote writes,
implicit inverse assertions, or full legacy validator. Metadata for
conditional requirements, field/tag groups, derived fields, uniqueness,
reference invariants/explanations and other rules is discoverable but not
automatically enforced. Action-local requirements are explicit. Do not
present this as a complete Luria migration or bypass existing record lint.

Views use trusted authored SPARQL and composable Jinja templates in a
restricted in-memory template loader, with declared literal parameters
serialized by PyOxigraph. Return ordered selected reference IDs and text;
rendered instructions and source text are separate. No automatic authority
or authorization, arbitrary user-provided executable templates, or silent
context truncation. Read-only preview by default. Capture saves rendered
output as a new attributed fragment and exact selected source composition
separately, including profile digest, parameters, generation and membership.
Generated template output is not asserted as exact source lineage.

Profile is a versioned native entity, current JSON literal + digest, history
via ordinary substrate reads. An additive amendment retains all prior
definitions byte-equivalent under canonical JSON, adds only fields/actions/
views, and requires actor, rationale and expected generation/digest. Review
returns structural additions and affected scheme counts (not a general
semantic migration plan). Nonadditive amendments fail; no automatic
reinterpretation, schema branching, migration or adoption authority.
Candidate checks are profile-defined native SPARQL expectations; a profile
that requires them fails closed without the patched binding. Capture and
amendment enforce these checks too. Policy authoring is trusted; no sandbox
for SPARQL or security boundary.

Tests use the three real pinned configs (Luria, Anthology, Nucleation)
with small synthetic entries, not changes to their real records. Verify
distinct actions, vocabulary/target enforcement, ordered source references,
parameterized role briefs, capture, and an additive amendment using
Nucleation's actual corroborates declaration. The pre-amendment profile
omits that one field intentionally: not an exact historical replay of
CASE-131. Demonstrate no fabricated rests_on dependency, unchanged old
capture and historical profile. The patched arm also tests strict
profile-defined check rejection; stock arm checks fail-closed capability.
No new runtime dependency in Simple Substrate.

## CLI example

Assemble a portable profile from the actual normalized catalog and the
project's declared actions, queries and templates. These are trusted local
configuration artifacts; do not install unreviewed profiles.

    python experiments/luria_sdk/surface/cli.py assemble --root /path/to/luria --definitions experiments/luria_sdk/surface/profiles.json --project luria > /tmp/profile.json
    python experiments/luria_sdk/surface/cli.py init --db /tmp/surface-db --profile /tmp/profile.json --actor collaborator
    python experiments/luria_sdk/surface/cli.py discover --db /tmp/surface-db

Use `invoke NAME --inputs input.json --actor NAME --reason REASON` for
a declared action, `preview NAME --inputs parameters.json` for a
read-only brief, `capture NAME --inputs parameters.json --actor NAME`
for an exact capture, or `review-amendment --profile candidate.json`
followed by `amend --profile candidate.json --review reviewed.json
--actor NAME --reason REASON` after explicit review. All database
commands take `--db`. JSON files are explicit input values, not a new
query language. The CLI does not claim authorization, portable
contribution exchange or complete schema validation.
