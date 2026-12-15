# Code attributed to motivating knowledge

Owner request, 2026-12-15: attribute the recently written code to the
rationale about sensors that we preserved as knowledge. This distinguishes
design provenance from textual authorship, epistemic reliance, validation,
and authority. We reuse the Git sensor's metadata-only pins.

attribution.json names the actual repository by stable provider ID,
with a project-local deterministic UUID, and pins six selections in the
merged Git sensor implementation and test at
8a1b2ce29756e0a13c8d0e7e39fb3ce20bfe1a66. Each has an explicit role,
path, blob, Unicode codepoint interval, SHA-256 and human display line
range. No code bytes in the manifest. It names the permanent target entry
UUIDs confirmed by the authoritative G27 review, not mutable labels.
The owner formulated the rationale; the code is assistant-mediated.
The verified Git sensor CI run is recorded separately from theoretical
motivation. The hypothesis is not proved or adopted by implementation.

The proposed project-local IMPLEMENTATION_ATTRIBUTION scheme has
structured (canonical JSON text) source selections and typed native
motivated_by reference occurrences to rationale knowledge. These links
are not the sensor's relies-on edges. Design motivation is historical;
a changed implementation does not automatically refute its rationale.
A project view can traverse the inverse reference direction to discover
code motivated by a hypothesis. This does not change the substrate's
material addressing or introduce a generic SDK external material type.

The exact native attribution is prepared only after both rationale
contributions are published. Their entries are currently pending; do
not fabricate references or use the output of the disposable rehearsal as
an authoritative candidate. The script verifies each actual pinned Git
slice and checks native target identity and scheme. On a disposable G27
replica it applies the two original pending rationale drafts, prepares
and applies the attribution with an additive profile amendment, verifies
both actual native reference occurrences and all selected metadata, and
checks that source text was not ingested. No authorization implied.

    python -I experiments/git-file-sensor/attribution.py rehearse

After the actual rationale entries are published, run against the actual
current baseline to generate the contribution for normal submission and
fresh review:

    python -I experiments/git-file-sensor/attribution.py prepare > /tmp/attribution.json

The contribution UUID is recorded in the manifest. Do not publish a
generated contribution twice or stage it against a stale base. The
experiment runs only in the path-filtered Git file sensor workflow.
The manifest, script and rehearsal are not an adopted ontology, a native
publication or a grant of write authority to a sensor.
