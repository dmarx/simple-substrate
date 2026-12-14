# Experiment 008 — observed native database comparison

[CI run 49403205132](https://github.com/dmarx/simple-substrate/actions/runs/49403205132),
implementation 6f278c878d599f92a6b4ab5615ef309b0fa25f96. Both jobs passed. All three primary arms completed
20 committed mutations at 100K logical elements with zero mismatches.
[Raw observations](experiment-008.json).

| Engine | Load (s) | Median full (ms) | Median local (ms) | Median discovery (ms) | Median mutation (ms) |
|---|---:|---:|---:|---:|---:|
| neo4j | 15.901 | 34.817 | 2.955 | 6.229 | 3.783 |
| ox-disk | 1.170 | 211.571 | 71.216 | 0.201 | 0.260 |
| ox-memory | 0.667 | 98.589 | 32.305 | 0.053 | 0.154 |

Disk-backed Oxigraph reopened successfully; physical store size
12965961 bytes.

## Formulation diagnosis

| Logical elements | Correlated NOT EXISTS | MINUS | Two-query difference |
|---|---:|---:|---:|
| 1000 | 59.914 ms | 3.419 ms | 6.686 ms |
| 10000 | 5431.996 ms | 27.790 ms | 60.655 ms |
| 100000 | 45 s wall budget exceeded (includes setup) | 293.754 ms | 640.776 ms |

Equivalent query forms agreed with the adjacency oracle wherever completed.
The correlated query timed out at 100K. The set-oriented MINUS completed
in about 294 ms on the diagnostic run. No blanket claim of SPARQL
equivalence or complexity; only these query forms and data. Primary arms
run sequentially on the same worker, but client/server overhead,
representation, loading/index construction, durability and cache state
differ. No end-to-end comparable transaction guarantee. No Salsa, SHACL
or cached query results. The original local query remained relatively
expensive; follow-up checks explicitly bounded MINUS and 1M scale.
