# Actual substrate scale baseline

[CI run 49415210707](https://github.com/dmarx/simple-substrate/actions/runs/49415210707), source 2b1f3cb639e60f54bbd6b13f6b475eba31fc230c.
Both smoke and 100K workloads completed with zero mismatches.

| Measurement | 100K |
|---|---:|
| Objects / assertions | 50000 / 50000 |
| Total graph load (s) | 11.226 |
| Median full query (ms) | 461.332 |
| Median bounded local query (ms) | 0.449 |
| Median affected discovery (ms) | 91.073 |
| Median mutation (ms) | 0.943 |
| Median historical read (ms) | 0.185 |
| Material introduction / revision (s) | 0.320 / 0.390 |
| Current triples / named quads | 362803 / 364080 |
| Nonempty named graphs | 171 |
| Disk bytes after reopen | 172072876 |
| Peak Python process RSS (KiB) | 605092 |

Public API with history; stock wheel, committed queries only. Full and local
query timing excludes affected-root discovery, which is a substantial cost
here. This is not a complete localized transaction benchmark. Synthetic
regular topology, one worker, no real corpus, no concurrent writers, no
strict candidate checks, no isolated history-overhead control. Named quads
include metadata; physical size includes database internals. Million-scale
optional arm not run. Raw [results](implementation-scale.json).
