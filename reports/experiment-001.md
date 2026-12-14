# Experiment 001 — observed results

Source: [CI run 49381917235](https://github.com/dmarx/simple-substrate/actions/runs/49381917235), implementation commit 0b2f293dfff7f7a6c3ffcf68e30d7816188fec8f. The test and benchmark steps passed. Neo4j kernel reported 5.26.0.

| Observable | Result |
|---|---:|
| Nodes | 50000 |
| Relationships | 50000 |
| Controlled evidence mutations | 20 |
| Local/full disagreements | 0 |
| Median affected claim subjects | 5 |
| Median mutation + affected-root discovery | 7.121 ms |
| Median localized validation | 2.273 ms |
| Median full validation | 57.763 ms |
| Graph load + initial full validation | 8.469 s |

Three small semantic tests also passed, including the independent SHACL
oracle, parallel supports, missing-to-present dependencies, dynamic domains,
and rollback/veto. SHACL was not run on the 100K graph.

The ratio of medians for validation calls is 25.4.
This is an exploratory observation, NOT a matched end-to-end speedup claim.
Local queries ran first, full oracle reads second in the same candidate;
mutation/discovery time is separate; no concurrency or cache tracking cost
comparison beyond this controlled workload. The graph is synthetic and
regular. One rule and one engine do not establish general incrementality,
SHACL compilation, Salsa integration, or backend selection.

Raw per-mutation observations: [experiment-001.json](experiment-001.json).
Next real-corpus gate: [issue #2](https://github.com/dmarx/simple-substrate/issues/2).
