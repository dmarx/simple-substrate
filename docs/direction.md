# Direction and experimental commitments

Status: initial working requirements, subject to owner review. Do not import
the experimental predecessor's commitment portfolio as binding requirements.

## Motivating references

- [Luria](https://github.com/dmarx/luria): implemented inquiry and existing users.
  Actual user workflows are evidence, not a mandate to preserve its mechanics.
- [Nucleation](https://github.com/dmarx/nucleation/tree/09e09f9ec8296e8e714388e2cd042505d6a5990a):
  owner reports roughly 100K nodes and edges after periodic single-user inquiry.
  That estimate is not an independently measured corpus inventory.
- [Experimental Luria Substrate](https://github.com/dmarx/luria-substrate):
  design experiments, not production compatibility requirements.
- [FancyDoc](https://github.com/dmarx/fancydoc/tree/bf38871ba6cbe5fa833b94ebb4416b72812db3f8):
  candidate attributed-material library, independently usable. Its storage
  adapter is not a reason to choose SQLite or introduce two authorities.

## Requirements to investigate

| ID | Requirement |
|---|---|
| Q1 | Make graph inquiry and constraint authoring simple and standardized. Prefer GQL/Cypher and evaluate SHACL; no bespoke query DSL. |
| Q2 | Exercise real inquiry patterns, including variable-length traversal, negation, composition, aggregation and multiple witnesses. |
| Q3 | Prefer mature storage and execution infrastructure rather than recreate it. |
| I1 | Localized changes should normally require localized validation, not global reevaluation. Genuine global effects are permitted. |
| I2 | Incremental results must agree with fresh evaluation at the same graph state, including absence, deletions and dynamic domains. |
| I3 | Constraint authors should not have to invent or manually guarantee invalidation algorithms. Unproven dependency cases require conservative fallback. |
| I4 | Separate transactional enforcement from advisory findings; both need coherent state and explicit freshness. |
| I5 | Derived computation state must be reconstructible, and missed changes or unknown evaluation state must not imply validity. |
| S1 | Treat 100K graph elements as a motivating floor, 1M as a collaborative-growth test, and 10M as an exploratory scale target; these are test sizes, not capacity claims. |
| S2 | Evaluate concurrency, contention, graph degree distribution, localized edits, imports, history and memory/storage costs. |
| M1 | Preserve independently addressable attributed material and exact provenance through composition; investigate FancyDoc integration without a second authoritative store. |
| G1 | Evaluate independent assertion identity, parallel support and relationships about assertions; do not silently collapse them into one edge. |
| B1 | Keep storage/querying, computation, material and Luria-specific interpretation separable. |

## Candidate boundaries

- Graph substrate: durable graph, standardized queries, transactions, change
  capture, generic identity/history and material integration where justified.
- FancyDoc: material identity, addressability, attribution and composition.
- Incremental computation: sound dependence on graph state, reusable evaluation
  and change propagation; not the semantics of knowledge relationships.
- Luria SDK: interpretation of query results, findings, authority, review,
  reliance and domain-specific knowledge operations. Not implemented here.

## Open decisions

Property graph vs RDF physical representation; direct edge vs addressable
assertion node encoding; native graph history vs external history; deployment
and concurrency; shape dialect and expressiveness; advisory report maintenance;
Salsa integration vs existing native incremental validation; transaction
boundaries for material. Do not treat any experiment as an adopted backend.

Candidate portfolio: Neo4j, embedded LadybugDB, other suitable GQL/Cypher
engines; RDF4J ShaclSail as an actual incremental SHACL implementation;
pySHACL as an independent full-validation oracle; SHACL-to-Cypher compilation;
Salsa for keyed reusable computations, provided a sound dependency bridge is
demonstrated. See [RDF4J SHACL](https://rdf4j.org/documentation/programming/shacl/),
[Salsa](https://salsa-rs.github.io/salsa/),
[SHACL](https://www.w3.org/TR/shacl/) and
[Neo4j driver transactions](https://neo4j.com/docs/python-manual/current/transactions/).
