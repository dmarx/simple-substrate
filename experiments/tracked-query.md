# Experiment 004 — complete tracked query results and scale

Extends the Rust arm of experiment 003, not the Python SHACL engine.
Named-graph existence is tracked separately from quad-pattern membership:
the catalog includes explicitly created empty graphs, and dropping a graph
invalidates both the catalog and all removed quad patterns. Wildcard named
scope is distinct from default scope. A catalog change conservatively
invalidates all catalog readers. Tests include graph creation, last-triple
deletion (graph remains), graph drop and same triple in distinct scopes.

SELECT results are consumed completely, preserving column names, unbound
cells and duplicate rows. Unordered queries use a canonical bag; ordered
tests preserve sequence and specify a deterministic total order. This is
not a general SPARQL result-equivalence or query-admission API. LIMIT/OFFSET
without deterministic order, nondeterminism, federation, custom functions,
blank-node isomorphism across stores and candidate/concurrent mutation remain
out of scope. Result terms are rendered for the bounded in-process comparison.

The scale workload measures a 100K-element graph (40K claims, 10K evidence,
50K logical support links) at two bucket counts, comparing fresh full SELECT
with a memoized dynamic target domain and one ASK per target. The test visits
all current subjects on every edit: counts of query executions and wall time
are different measurements. It does not yet implement a dirty-root queue or
incremental aggregate result maintenance. All fresh results are independent
native Oxigraph queries over the same state. The Rust store is in-memory,
distinct from the disk-backed Python experiment.
