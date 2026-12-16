# Experiment 005 — reverse dependency index

Extend experiment 004 with a derived reverse index over the same conservative
Salsa generation keys. Actual dataset accesses record a set of keys per
completed direct query. A successful evaluation replaces the old read set;
cached results keep the registered set. Empty reads and graph catalog reads
are included. Mutation returns the exact bucket IDs bumped, including the
catalog sentinel. Index lookup schedules only registered roots reading those
keys. Hash collisions conservatively add work.

The example maintains a dynamic target SELECT and a parameterized ASK per
subject, plus the current finding set. A dirty target query is refreshed,
new subjects are registered and departed subjects removed from the reverse
index and findings. Unchanged target membership avoids visiting all subjects.
A genuinely dirty domain query may itself scan/return its entire domain;
no incremental membership deltas are claimed. The driver only schedules
direct query instances; Salsa remains responsible for tracked computations
and memoization. It does not infer a sound scheduler for arbitrary downstream
Salsa functions. Query inputs are immutable in this harness. Retired query
inputs/memos may remain inside Salsa; production lifecycle/eviction is open.

Small counterexamples exercise negative reads, dependency replacement,
graph catalog, insertion/removal/re-entry of a subject and forced collisions
(one bucket). The 100K logical element (190K quad) test uses 131072 buckets,
same data and edit sequence as experiment 004. Reports actual query executions,
subject visits, domain query visits and rows, index memberships, initialization,
mutation, incremental and fresh-query wall times. Full fresh native SPARQL is
the correctness oracle on every state. No memory byte measurement or
end-to-end speed claim; full-domain versus indexed timings are diagnostic
separate runs. Single writer, immutable query definitions, no candidate
transactions, concurrent reads, crash recovery, arbitrary query admission,
or production cache scheduling. The observed read registry is an experiment
side effect, not an authoritative event log.
