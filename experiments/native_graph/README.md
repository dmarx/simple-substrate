# Experiment 008 — native Oxigraph versus Neo4j, without Salsa or SHACL

Independent main-targeted experiment. No incremental engine, shape engine,
or per-subject computation cache. Pin PyOxigraph 0.5.14 and Neo4j Community
5.26.0 / Python driver 5.28.1 as in earlier probes. Compare committed-state
native graph operations on the same logical data and edit sequence, on the
same CI worker for the primary comparison.

## Query formulation

The earlier correlated FILTER NOT EXISTS over 190K quads took hundreds
of seconds per full query. That is a query-specific observation, not a
database-wide throughput result. Test the equivalent set-oriented SPARQL
MINUS (active domain minus qualifying support) and an independent two-query
set difference. Each must equal a plain Python adjacency oracle. The
localized query still uses VALUES + NOT EXISTS for exactly the roots
affected by a known evidence mutation. No general invalidator.

Primary arm: 100K logical nodes+edges (40K claims, 10K evidence, 50K links),
20 committed evidence toggles, same fixture as experiment 001. Neo4j and
disk-backed Oxigraph are both measured on the same worker in sequence,
including fully consumed query results and commit acknowledgement. An
in-memory Oxigraph arm isolates disk vs memory effects. Full and local
validation order alternates; raw samples include mutation, root discovery,
full and local query time, load, and disk-backed reopen. Reference
Python recomputation is untimed. Separate runs are not perfect paired
engine benchmarks (process, driver/network, encoding, caches and durability
differ). RDF is 190K quads; the shape encoding and graph topology are unchanged.
No lossless parallel assertion representation or concurrent enforcement
claim. All results must match the oracle; timings do not include enforcement.

Diagnostic arm: one nonempty full query at 1K, 10K and 100K logical
elements, using original correlated NOT EXISTS, MINUS and two independent
queries with Python set subtraction. Each invocation has a 45-second
wall limit including setup; primary arms have a 180-second wall limit.
A timeout is explicitly recorded, not counted as completed validation.
The 1M primary run is optional via workflow dispatch. No Salsa, pySHACL,
RDFLib or RDF4J dependency.

The prior pinned-corpus experiment already compared native Cypher/SPARQL
on actual Nucleation with nonempty status mutations; this experiment
isolates the synthetic pathological query and matches the earlier scale
fixture. No production backend selection is made.

## Follow-up: million-element and bounded local query

The first 100K run completed with zero mismatches. See the preserved
[report](../../reports/experiment-008.md). The follow-up uses both 100K
(20 edits) and 1M (six edits) primary jobs, with a 420-second per-arm
budget including setup. It also measures a native local MINUS query with
the affected root VALUES on both sides; the original local NOT EXISTS
query remains for comparison. Each result must agree with the independent
adjacency oracle. No Salsa or SHACL dependency added. The million-element
graph contains 1.9M quads in the RDF encoding. This tests one rule,
single-writer, regular topology, not concurrent capacity or arbitrary
query performance.
