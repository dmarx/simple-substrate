# Experiment 007 — nonempty real-topology counterfactuals

The source of topology and rule meaning is the same pinned Nucleation/Luria
pair as experiment 002. All nine actual standing-sensitive constraint
patterns are initially empty. For each, choose an existing held edge whose
endpoints have the required schemes, preferring the fewest changed statuses
and then the highest combined degree of changed subjects. Change one or
two statuses to create a witness; add a compound multi-rule candidate. These
are deliberately hypothetical status-fact changes, not authorized Luria
authoring operations or edits to the corpus. Re-run original clingo over
substituted status facts and verify held topology remains unchanged. Also
compare against an independent direct Python fixed-pattern oracle.

## Scope and transaction policy

Neo4j: in a single explicit transaction, stage status changes, evaluate
local witness deltas using indexed endpoint anchors at both positions, and
compare against a fresh full native Cypher result and the source oracle.
Reject invalid candidate and verify rollback; commit the same change in
advisory mode and verify all findings; repair in strict mode and verify
the original state. This is a single-writer experimental policy around
native graph transactions, not native SHACL or concurrent enforcement.

Oxigraph: same native SPARQL queries with VALUES anchors at both endpoint
positions, atomic SPARQL Update, committed-state advisory evaluation and
repair. No precommit veto claim. Both arms maintain witness tuples rather
than just counts or distinct focus nodes; a status update can introduce
findings in previously empty query results. Locality proof is limited to
fixed two-node patterns with immutable schemes and topology. All nine rules
are evaluated locally per change, not a general query dependency index.
An untouched source fact, relation, or other field is not silently changed.

Compare exact match sets, including cross-rule and multi-witness results.
Report counts, digests, changed subject counts, full/local query times and
transaction timings. The full oracle runs after local validation; timings
are diagnostic and exclude source solve time. Each candidate and repair
is separately checked; no equal-work end-to-end speed claim or broad
source-language translation. A general RDF4J SHACL mapping over actual
inquiry constraints, assertion and history encoding, graph edits,
recursive paths and concurrent authoring remain separate gates.
