# Candidate project context

Bootstrap for owner review; the published baseline is not accepted until the review PR is merged.

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Governing decisions

Use Oxigraph as the authoritative embedded graph store. The owner selected Oxigraph after the standalone comparison. This records the owner's direction, not a claim that all performance or concurrency requirements are already met.

Reference: 49dc4aa6-4fe1-4cd7-b4f2-16b178010369

Set aside the standalone FancyDoc experiment. Implement immediate attributed material needs inside Simple Substrate; consider extraction later when useful. Do not depend on the experimental FancyDoc package.

Reference: e95e30e1-9e6b-4bb3-b6e4-493f7b37cc8e

Develop the initial opt-in Luria SDK pilot in Simple Substrate, informed by how the earlier native record was used. Do not change the shipping Markdown record or bring the old experimental engine back as a dependency.

Reference: 44f82a12-747c-458a-b47f-8f424c622937

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Observations (not instructions)

The standalone Oxigraph experiment completed the 100K graph workload with zero mismatches. The set-oriented SPARQL MINUS formulation avoided the correlated negation timeout. These are synthetic workload results, not a general database ranking.

Reference: a0d96c40-5079-4010-8933-09720c662459

The public API benchmark loaded 100,000 graph elements in 11.23 seconds, with zero mismatches. Median full query 461.33 ms, bounded local query 0.45 ms, affected-subject discovery 91.07 ms, committed mutation 0.94 ms. Physical size 172 MB including history. Single writer, synthetic topology, stock wheel.

Reference: 984da414-d3f9-476f-9521-4368748ef93e

The patched Oxigraph wheel passed 3 new tests, 41 existing store tests and 17 substrate tests on Linux Python 3.13. One stock-only test was skipped. Native persistent and memory transaction probes agreed with the nine reference query results. This does not establish cross-platform distribution or production concurrency.

Reference: d59c6c20-fd93-4ad2-92bf-6253a4a986bf

The earlier experimental native record was used to file proposals, inspect evidence and reliance, select governing context, capture material and explicitly review changes. Treat this as usage evidence, not an inherited architecture or governing commitment.

Reference: d203babe-980c-4575-923d-7da3bce8adc4

Role: contributor. Submit portable contributions for review; do not change governing standing without explicit approval.
## Open proposals (not instructions)

Investigate why the measured affected-subject discovery takes much longer than the bounded local query. Compare alternative native SPARQL join formulations on the actual assertion representation before introducing new indexes or caching.

Reference: 8d860dd6-bdff-43f8-bf24-a26c7f6e4461

Evaluate reproducible release artifacts for the patched binding on supported platforms and an upstream-compatible packaging strategy. Do not assume the dev-profile CI wheel is a production release.

Reference: 0ffe892d-4051-4aa0-b679-3ae51962669b
