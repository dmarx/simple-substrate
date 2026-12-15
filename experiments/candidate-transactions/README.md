# Native candidate transactions — boundary probe

The released PyOxigraph 0.5.14 Store exposes atomic update and committed
queries, but not a public transaction object. The pinned Rust Oxigraph
0.5.14 API exposes Store::start_transaction and SparqlEvaluator::on_transaction,
including read-your-writes queries before Transaction::commit. See
[store.rs](https://github.com/oxigraph/oxigraph/blob/v0.5.14/lib/oxigraph/src/store.rs)
and [Python binding](https://github.com/oxigraph/oxigraph/blob/v0.5.14/python/src/store.rs).
Do not implement a Python SPARQL evaluator, shadow graph, reversible public
update, or production fork merely to fill this gap.

This is an isolated feasibility probe, not a runtime dependency. The
Python fixture uses the real Simple Substrate public API to construct
a baseline, then captures its exact generated update at the existing
private commit boundary in a disposable reference instance. It captures
both an invalid candidate and a repair, including actual commit descriptors,
material revisions and delta graphs. Python supplies fresh committed
native query results and N-Quads snapshots for verification.

Rust opens the baseline (in-memory fixture import or, with rocksdb feature,
the very same closed Python disk database), stages the exact SPARQL Update
inside one native transaction, evaluates ordinary queries on that
transaction, fully consumes results, and makes a decision. Drop without
commit on veto or failure; commit on acceptance. The checked-update
function passes detached results to a decision closure, not a native
transaction handle with a borrowed Rust lifetime.

Test candidate query equality with committed Python reference results:
SELECT bags including repeated rows, OPTIONAL unbound values, aggregate,
ASK, CONSTRUCT, named graph history, negation and paths; generation,
graph/material additions and removals. Test rejection, invalid query,
decision error, acceptance in advisory mode, and strict repair. All
states checked against independent expected fixture snapshots; snapshot
scans are test assertions only, not the candidate execution mechanism.
No query rewrites, no copying a graph into a temporary candidate store,
no commit followed by undo. The offline in-memory baseline import is
fixture setup, not a proposed production path. Disk arm opens and reopens
the same native store when no Python handle is live.

## Integration choice still open

A minimal binding capability could expose a checked update with a batch
of SPARQL queries and detached results, invoking a host decision before
committing. It must prevent reentrant operations on the owning Store,
release locks on every error, avoid returning borrowed query iterators,
and preserve fail-stop semantics for ambiguous commit acknowledgement.
The closure here runs in Rust only; Python callback and GIL behavior
are not verified. An alternative is an upstream transaction binding or
a thin native host. No fork or runtime change in this PR. Interactive
arbitrary candidate queries, dataset options, custom functions, SERVICE,
resource limits, performance, concurrency and packaging are open.
