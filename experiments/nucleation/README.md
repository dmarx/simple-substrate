# Experiment 002 — actual inquiry graph and query portfolio

This is a read-only, pinned-corpus experiment. It does not require the
previous experimental branches or make Luria a runtime dependency.

Source pins:
- [Nucleation 09e09f9](https://github.com/dmarx/nucleation/tree/09e09f9ec8296e8e714388e2cd042505d6a5990a)
- [Luria 6a9d836](https://github.com/dmarx/luria/tree/6a9d836918445dae08bdeeaad90b2daa9b8c6bb8)

Use Luria's actual fact readers and clingo pattern lowering as reference.
Raw `edge` facts and semantic `held` relationships are distinct: the latter
includes converse semantics and valid endpoints. Query both native engines
over the same projected document/held graph; don't mistake it for a lossless
import or a new authoritative record. Neither material, citations, full
frontmatter, historical changes nor independent assertion identity is
imported. Raw edge count, held count, field-value count and node degree
distribution are reported separately from the logical query graph.

The initial portfolio uses all thirteen explicitly pinned path patterns
from the source configuration. Translations are hand-authored standard
Cypher and SPARQL, not a new DSL or a proposed compiler. Compare complete
node-position tuples (including intermediate argument witnesses), as sets
because that is the source clingo pattern result contract. Do not compare
only counts. A source-pattern change fails the pin check. No automatic
Cypher-to-SPARQL or Datalog translation. Path-chain closure, line invariants,
nested dialectic views, updates and incremental validation are later gates.

The source oracle is Luria's own result, not an independently established
semantic truth. Both alternative queries receive the already-computed
held projection; the experiment does not prove ontology interpretation or
converse derivation parity. Timings are one cold/warm-mixed sequential
run, not matched engine speed evidence. The real corpus size is measured,
not assumed from the approximate motivating estimate.

Run through the dedicated workflow (two pinned source checkouts, Neo4j
service, pyoxigraph and a temporary output directory). Outputs contain
aggregate inventory, complete result counts and per-pattern SHA-256
digests; the source corpus is not modified or republished.
