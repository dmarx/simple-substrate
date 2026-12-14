# Experiment 001 — graph query and shape validation

Initial exploratory choice: Neo4j Community 5.26.0 (Cypher, not a claim of
full GQL conformance), Neo4j Python driver, pySHACL 0.30.1 and RDFLib.
All are pinned direct dependencies for reproducibility; transitive resolution
and container digest are not yet locked. This is not a selected product stack.

## One constraint, three evaluation arms

An active claim must have at least one active evidence object reachable by
a support relationship. Multiple independent support assertions are permitted;
the condition is existential, not a count of assertions.

1. Full native Cypher query over the candidate.
2. Subject-local native Cypher query, using a bounded dependency contract
   implemented by the experiment's controlled mutation operations.
3. Independent SHACL Core validation of a small RDF projection via pySHACL.
   The projection intentionally collapses identical support triples only
   because this rule uses existence, not assertion multiplicity.

The local strategy is a feasibility probe, not an authoring interface or
a general invalidator. Adding/deleting claims changes the target domain;
edge changes affect the source; evidence changes affect all incoming claim
roots in the old and new state. Empty adjacency is handled by recording
affected roots on insertions and not relying on returned finding rows.
Raw mutation through the harness invalidates the cache. Mutations outside
the harness are unsupported; no CDC or production concurrency claim.
Relationship IDs are supplied unique by fixture construction, not enforced
by a production identity registry.

All local comparisons are checked against full evaluation inside the same
candidate transaction. A veto or rollback cannot publish new cached results.
An ambiguous commit invalidates the cache. The optional veto is an experiment
with a single writer, not serializable concurrent constraint enforcement.
The SHACL oracle runs over a stable small committed graph after each test
operation; it is not part of the transaction or scalable projection design.

## Scale

Default synthetic graph: 40K claims, 10K evidence, 50K relationships = 100K
combined elements. A 1M-element run is optional; no 10M run yet.
Mutations toggle shared evidence, preserving actual negative results and
varying target fanout with the input parameters. This workload is regular,
not representative of Nucleation's topology or query mix. It deliberately
measures validation calls separately from mutation/affected-root discovery.
The full oracle always runs after the local query in this first experiment;
warm-cache/order bias is possible. No speedup claim without repeated,
counterbalanced measurements and equivalent observable behavior.

## Subsequent discriminating experiments

- Extract and review a representative actual Luria/Nucleation query and
  constraint portfolio, including cases difficult to formulate in Datalog.
  Pin corpus source and independently characterize size/topology.
- Compare RDF4J ShaclSail transactional incremental validation with fresh
  SHACL, including rejected transactions, advisory findings, and scale.
- Evaluate SHACL-to-Cypher tooling and exact supported shape semantics.
- Prototype Salsa with real tracked inputs (including empty adjacency and
  dynamic domains) and a graph-change bridge. This experiment does not use
  Salsa, and does not establish arbitrary query dependency discovery.
- Evaluate assertion-as-node versus edge encoding and lossless history.
- Integrate FancyDoc through the chosen graph transaction boundary, rather
  than automatically adopting its SQLite storage adapter.
- Compare deployment/concurrency and storage on real graph engines,
  including embedded alternatives. No backend is selected by this run.
