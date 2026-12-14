# Experiment 003 — embedded RDF and interceptable query execution

Candidate only: Oxigraph 0.5.14, pySHACL 0.40.2 (direct Oxigraph store
support), spareval 0.2.10 and Salsa 0.28.7. See upstream
[Oxigraph](https://github.com/oxigraph/oxigraph/tree/v0.5.14),
[QueryableDataset](https://docs.rs/spareval/0.2.10/spareval/trait.QueryableDataset.html),
[pySHACL](https://github.com/RDFLib/pySHACL/tree/v0.40.2),
and [Salsa](https://github.com/salsa-rs/salsa/tree/salsa-v0.28.7).

## RDF arm

Same logical 100K-element synthetic workload as experiment 001 (optional
1M dispatch). Distinguish physical RDF quads from logical graph elements.
SPARQL evaluates the existential rule over embedded Oxigraph; direct
pySHACL validates the shared shape. Compare full and local SPARQL on each
mutation, and focused SHACL on the affected subjects. Full SHACL is the
independent reference at initial, nonempty and final checkpoints.
Disk-backed store reopening is checked; record physical file size and
possible system triples added by validation. No direct cross-engine
performance ranking: Neo4j ran as a server on a different worker, and
representation, caches, validation scope and runtime differ.

The active-class projection is part of the test encoding, not an adopted
schema. Direct support triples collapse parallel edges; this is valid only
for the existential rule, not acceptable lossless assertion interchange.
The mutation harness is single writer. No claim of candidate SHACL
enforcement, concurrent snapshots, or automatically inferred dependencies.

## Rust arm

Use spareval's real dataset access interface, the actual Oxigraph in-memory
store (RocksDB disabled for this narrow probe), and actual Salsa tracked
functions. A complete default-graph triple-pattern access, even an empty
one, reads one preallocated generation input. A change bumps all eight
bound/unbound patterns it can match, hashed into 8192 buckets. Collisions
can cause extra reevaluation; no query-specific manually authored
invalidation rule is used. The underlying SPARQL evaluator is unchanged.

Tests compare cached ASK answers against fresh native Oxigraph queries
after insertions/deletions, negation, variable-length paths, changing
target membership and cycles; count execution to distinguish reuse from
recomputation. A downstream tracked computation consumes shared answers.
The prototype is deliberately restricted to deterministic local ASK over
the default graph in a private sequential harness. No arbitrary-query
API or general support for named graphs, SERVICE, nondeterminism,
ordered/duplicate SELECT solutions, partial iterator consumption,
transactional candidates, persistence or concurrency. Pattern results
are collected eagerly; storage errors panic in this test harness.
Production would need snapshot pinning, robust change publication, finer
dependency indexes, cache lifetime/eviction and recovery contracts.
No need to implement a new query language or graph engine.

The two arms are separate experiments. Python SHACL does not yet use
Salsa. RDF4J ShaclSail, SHACL-to-Cypher, actual Nucleation and broader
concurrency/scale remain independent gates.

## First verification correction

CI run 49383738607 failed the nested qualified-shape focus-only test and
Rust compilation. The latter exposed the actual unit-returning mutation
API and reference-returning Salsa macros. For pySHACL 0.40.2, source
inspection of shape.py and validator.py shows focus-only filtering
also applies to nested shape calls. Use explicit shape + focus selection,
with target membership checked separately, and retain the nonconforming
evidence fixture as a regression control. This correction is not a
general automatic focus-selection strategy.

The explicit shape + focus attempt also failed in run 49383985775.
The next correction uses standard sh:targetNode declarations in a fresh
copy of the shape graph, replacing only the top-level targetClass with
the independently verified affected active claims. Nested shapes are
evaluated normally without the focus filter. This is a bounded equivalent
retargeting of this single shape, not a general SHACL incremental API.
Both earlier failures remain part of the experiment history.

## Separate full-SHACL budget (follow-up)

The original 100K run (49384184737) had not returned a scale result when
the next experiment began, although its small fixtures passed. Do not
infer a successful full validation or any particular latency. The
follow-up CI independently measures disk-backed local/full SPARQL and
retargeted SHACL, with per-edit logs, and runs one full SHACL nonempty
checkpoint in a separate invocation with a 180-second wall budget
(including setup). The original three-checkpoint mode remains available
and is exercised by small semantic tests. A budget timeout is explicitly
recorded as a timeout, not a successful validation. The retargeted
large workload checks against full SPARQL every edit, not full SHACL.
No general performance or validation claim follows from the budget.
