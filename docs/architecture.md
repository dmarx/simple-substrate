# First implementation slice

## Boundaries

User selected Oxigraph + FancyDoc. Pin Oxigraph 0.5.14 and FancyDoc
bf38871ba6cbe5fa833b94ebb4416b72812db3f8. The initial language is Python,
using their existing APIs. No SQLite, Salsa, RDFLib, SHACL or application
semantics dependency. Standard RDF/SPARQL is the read interface; no
Cypher translation or proprietary query language. Future validation
policy and knowledge interpretation belong outside this slice.

## Representation (provisional v1)

Default graph only. A reserved urn:simple-substrate:v1: namespace holds
structural predicates and deterministic resource IRIs. Application
properties use other IRIs and RDF literals/named nodes, as multivalued sets.
Object, Assertion and MaterialReference have UUIDs in one graph-entity
identity space. An assertion has immutable source, predicate IRI and
target, and is itself a valid endpoint. This avoids RDF set semantics
collapsing separate intellectual contributions. Do not also maintain
direct shortcut edges; query the assertion representation. No deletion
or endpoint rewrites yet. Application properties are mutable current
values, not a historical graph revision system.

FancyDoc identities have separate typed namespaces, using original UUIDs.
Fragments store text once, ordered attribution and optional source.
Composition revisions hold ordered occurrence IDs (JSON) and queryable
placement membership. Immutable placement descriptors hold exact fragment
intervals and lineage; descriptors are shared across revisions.
Composition heads are explicit. No rendered text copies, SQL mirror or
independent material authority. JSON encodes ordered values only; no
general-purpose object payload or custom query engine. Reference nodes
link owners to exact fragment/revision IRIs and optional ordered intervals.
Whole empty material is distinguishable from unavailable; selections
retain exact Unicode code-point coordinates. FancyDoc's own validator
checks head expectations, immutable identities, bounds and historical
lineage. Its resolver works over committed or staged values.

## Commit boundary

One owning Store, one synchronous scope at a time. A write scope stages
only touched subjects and reads the overlay. Failure of a write operation
poisons the transaction even if caught by the caller. An escaping exception
discards staging. On successful exit compute exact per-subject quad
differences and submit DELETE DATA / INSERT DATA in one atomic Oxigraph
SPARQL Update. A monotonically increasing generation is included in that
same update; no-op scopes do not advance it. There is no material sidecar
or publication step. No entire-store copy or replay. Update string and
staged data are bounded by the host transaction size, not graph size;
large streaming imports need another design. On ambiguous update error,
disable further access until reopening (in-memory state cannot be
reopened). Explicit flush and reopen tests are not crash-durability proofs.

Public read scopes hold the same host lock and fully consume native SPARQL
results before release. Native queries are committed-state only; arbitrary
candidate SPARQL is deliberately rejected. Write scopes can read staged
material, properties, entity and reference descriptors. No reentrant scopes; a scope cannot be transferred to another thread.
No promise of multiple independent process writers, cross-process read
snapshots, concurrent throughput or crash recovery beyond Oxigraph's own
contract. The lock is not an authorization mechanism. Use trusted query
text; external SERVICE calls and custom functions are not sandboxed.
Direct external manipulation of the reserved RDF vocabulary is unsupported.
Do not treat this as a secure multi-tenant service.

## Next gates

- Test actual workload with assertion-node representation (earlier probes
  used direct edges; they do not establish this encoding's performance).
- Verify transaction/candidate SPARQL support in Rust Oxigraph, or another
  sound candidate execution boundary, before claiming strict arbitrary
  graph constraints. Keep advisory findings separate from enforcement.
- Decide graph history/change capture/lifecycle and graph object revisions
  from requirements, not by reimporting the predecessor model.
- Expand adapter conformance, portable graph/material export, efficient
  batch queries, concurrency and million-scale representative workloads.
- Assess standardized SHACL integration on the selected representation.
  No new constraint language; no general incremental computation engine.
