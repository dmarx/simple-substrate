# MVP consolidation

Use the configurable surface as the candidate shared SDK, not the
hardcoded project_record.py as another public API. The old corpus and
native-record examples remain tests/fixtures; no second production
authority. Consolidation is incomplete until a supported package and
CLI replace the experimental paths. Requirements are a proposed native
contribution (mvp_requirements.json and requirements_probe.py); CI
exports a baseline, contribution and review for inspection. CI acceptance
of a fixture proves mechanics only, not human approval or a live record.

New operations declared in profiles: retire-link, replace-link, revise-body,
set-field. Relation corrections keep the previous assertion descriptor and
occurrence index, mint a new assertion and a metadata replaces assertion.
Withdrawal retires the selected assertion, not every parallel assertion.
Body correction requires the exact currently live body reference and
introduces a new whole-body fragment, with a replaces relation; old text
and captures are intact. This is not a character-level provenance
preserving edit (the kernel's composition range edits remain available).
set-field accepts declared scalar/list field values, optional from/to
transition guards, and action-local conditional requirements. All use
the same plan/stage path for direct and reviewed portable invocation.
No automatic cascade, unrestricted deletion, full semantic migration,
complete legacy validation, general batch contributions, or authority
claim. Existing live queries must use explicit structural type.
Native meta-assertions about retired statements remain live unless
explicitly retired themselves.

Installation: the verified fork revision is
19d3e5d2908b543a12af334c7ef4b2972479588c. Use the wheel from the
[verified build](https://github.com/dmarx/oxigraph/actions/runs/49411438785)
on a matching Linux platform, or reproduce the locked-source build:
checkout that revision with recursive submodules; in an isolated Python
environment install maturin 1.x; run
`maturin build --manifest-path python/Cargo.toml --interpreter python --out wheels --locked --features abi3`;
install the resulting wheel explicitly and assert
`hasattr(pyoxigraph.Store, "checked_update")`. Then install the substrate
and Luria fixture dependencies. The package version alone does not
distinguish the fork. This is a pinned-source recipe, not a reproducible
bit-for-bit release, macOS/Windows support, published package or supported
installation workflow. Release packaging and actual collaborative Git
dogfooding remain MVP gates.
