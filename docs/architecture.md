# Native graph and material

Oxigraph 0.5.14 is the only runtime dependency. The standalone FancyDoc
repository is a set-aside draft, not an upstream specification or runtime
dependency. Material is implemented inside Simple Substrate. No separate
material service, standalone store, generalized material algebra, external
bundle protocol, edit proposal API, Salsa or application ontology.

Current state in default graph; reserved urn:simple-substrate:v3: vocabulary. Objects,
assertions and material references are independent UUID-addressed entities.
Assertions have immutable source, predicate and target and can themselves
be endpoints. Application properties are RDF sets. No duplicate direct-edge
projection or entity deletion yet.

## UUIDs as a local source of conditioned randomness

A permanent UUID is more than a coordination-free identity: it can also
serve as a local anchor for **conditioned randomness** wherever a project
or implementation convention calls for an arbitrary but reproducible
choice. Condition on the identity (and on the purpose of the choice),
rather than drawing fresh randomness each time a choice is evaluated.
Independent collaborators holding the same identity can then derive the
same choice without communicating, consulting a central allocator, or
depending on publication order. Distinct identities will generally
produce different choices, not necessarily unique ones.

The kernel normally allocates UUIDv4 identities; portable contributions
also allocate UUIDv5 identities deterministically from the contribution
UUID and operation name. Both can anchor this convention, as can explicit
UUIDs. The useful property is stable identity, not an assumption that
every UUID is independently or uniformly random. In particular, given
the UUID and convention, the derived result is deterministic; the UUID
does not supply fresh entropy on subsequent evaluations.

Where a convention merits such a choice, specify its purpose, version,
input encoding and mapping to the desired range. A simple illustrative
derivation is:

```python
from hashlib import sha256
from uuid import UUID

def conditioned_bytes(identity: UUID, purpose: str) -> bytes:
    return sha256(
        b"simple-substrate/conditioned/v1\x00"
        + identity.bytes
        + purpose.encode("utf-8")
    ).digest()
```

For example, a convention for display-label collision suffixes could use
the first four hexadecimal digits of
`conditioned_bytes(entry_id, "display-label-suffix").hex()`, extending
the suffix if a candidate still collides. Preserve published labels;
check actual uniqueness in the relevant namespace and handle exhaustion
or further collisions explicitly. A new label may depend on the occupied
label set even though its suffix candidates are identity-conditioned.
The full UUID remains the identity and the target of references. A short
suffix is not an identifier or a uniqueness guarantee.

Other possible uses include stable presentation variation, reproducible
sampling and arbitrary tie-breaking where no semantic ordering is
intended. These are examples, not universal rules. Specify the mapping
and any required distribution or tie handling separately. Domain-separate
unrelated purposes; include additional stable context if the convention
requires it. Avoid process-dependent hashes, mutable display labels,
wall-clock time, or unrecorded draws for choices that must reproduce.
A changed convention must not silently reinterpret published artifacts.

This is a source of deterministic, random-like variation, not a source of
secrets, cryptographic unpredictability, authorization, semantic truth
or independently sampled evidence. UUIDs may be public or caller-chosen;
hashing them does not remove adversarial control or create entropy.
Do not use this convention to allocate permissions, establish fair
lotteries against adversarial participants, resolve competing knowledge
claims, or replace explicit policy and review.

The convention is optional and does not change UUID allocation, the
existing sequential label allocator, the native storage format, or the
publication contract. Implement a particular use only where justified.

## Material

Introduce a fragment directly, without composition. Text, ordered asserted
authors and optional source locator are immutable. UUID identity is independent
of text equality; repeated equal explicit identity is idempotent, conflicting
content fails. All textual fields reject NUL and lone surrogates. A composition
is an ordered list of exact leaf ranges; its linear revision number is scoped
to the owning store/history, not a distributed merge identity. A reference
pins a fragment, composition revision or ordered discontinuous selection.
Empty material is valid; missing material raises Missing.

Compose accepts existing exact addresses and selections, not externally
fabricated placement descriptors. Each copied range receives a fresh occurrence
identity. Replace requires the exact current base, retains whole unaffected
occurrences and allocates fresh occurrences for split pieces and inserted
material. Immediate origin links point to the exact earlier revision,
occurrence and interval when copied or split; no duplicated transitive trace
lists. Origins are generated by the host from existing material, including
earlier staged compositions. Origins are not epistemic provenance or author
authentication. No writable import, arbitrary historical descriptor injection,
distributed branching, fuzzy reanchoring, live transclusion or annotation
migration. Read resolution yields detached text and leaf/occurrence spans;
following an occurrence's stored origin is possible via historical reads.
No full transitive trace traversal API yet.

Fragments store text once; revisions store ordered placement IDs and
queryable membership. Placement descriptors store exact fragment bounds
and optional immediate origin (with queryable revision/placement links).
Retained placement descriptors are not duplicated. Material references
point to exact revision or fragment IRIs. Offsets are Unicode code points.
The schema is provisional v3; earlier unmerged draft stores are intentionally unsupported, not silently migrated.

## Transactions and limits

One owning Store, one synchronous thread-bound scope at a time. Stage
touched subjects only, read staged values, poison a failed mutation even
if caught. A successful exit publishes graph and material differences plus
generation in one atomic SPARQL Update. No-op scopes do not increment
generation. Ambiguous commit acknowledgement disables access until reopening.
No independent material commit. Public native SPARQL consumes committed
results within a read scope; interactive candidate SPARQL is not available. Final-state checked queries require the experimental native binding. No reentrant
scopes, external writers, authorization or query sandbox; trusted queries
and direct internal RDF are assumed. Large transactions buffer updates;
no proven crash durability, million-element performance, or concurrent
multi-process writing. Interactive candidate querying, deletion policy, portable exchange
and representative workload tests are later gates. Consider extraction of
a standalone material library only if real consumers justify it.

## Historical reads and change representation

Each nonempty transaction publishes an immutable descriptor (generation,
caller-supplied or generated UUID, optional asserted actor/message and exact
added/removed triple counts) in the reserved history named graph. The
same atomic update records net added and removed domain triples in
generation-specific named graphs, alongside the current default graph.
Transient staged changes and no-op transactions produce no history.
Generation starts at zero, is local to this store, and advances only
on successful nonempty commits. Expected generation is optional optimistic
checking under the host lock. Commit UUID reuse is rejected; caller can
supply a UUID to reconcile ambiguous acknowledgement after reopening.
No authenticated identity, wall-clock ordering, external replay log,
independent authority or distributed revision claim.

History includes both graph and material changes, including composition heads;
immutable material is not reserialized per revision, but introduced triples
are also retained logically in the addition graph. Physical storage overhead
and named-graph proliferation need measurement. No deletion or pruning yet.
`read(at=N)` resolves exact past structured state by looking up only the
requested RDF subjects across indexed delta graphs and selecting the latest
event at or before N for each predicate/object pair. This is subject-local
history traversal, not whole-graph replay. It can still cost proportional to
a heavily changed subject's history; no temporal complexity promise.
Generation zero contains no domain entities. Historical SPARQL is explicitly
unsupported. Ordinary native SPARQL defaults to current graph; explicit
GRAPH or union-dataset options can see the retained historical statements.
These are not current assertions or automatically a historical snapshot.
Commit and changes reads are bounded by the read scope's generation.
No migration from prior unmerged drafts.

Typed application literals are normalized through Oxigraph's native
constant-query evaluation before delta comparison (e.g. integer 01 and
1, boolean 1 and true). History describes stored RDF terms, not original
lexical spellings of typed values. This adds a native query for a set
containing typed application literals; benchmark this cost before choosing
a bulk-ingestion path. Find committed UUIDs via `find_commit(id)`, bounded
by the selected generation.

## Optional native checked updates

The released PyOxigraph 0.5.14 binding has no candidate-transaction query
interface. The experimental fork exposes Store.checked_update. The host
does not emulate it or fall back to committed-state validation. A call
to tx.check on a binding without the capability raises CapabilityUnavailable
and poisons the staged transaction. Ordinary unchecked transactions remain
available with the stock wheel.

tx.check(query, expect=None) registers a final-state SPARQL query at scope
exit, not an interactive query. Expectations: None (observe only),
empty/nonempty (SELECT or graph result), true/false (ASK). All registered
queries see the same final candidate, including provisional commit/delta
graphs and generation; every query is consumed, even when an earlier
expectation fails. The native binding applies the exact update, executes
queries and commits only if every expectation succeeds. A veto raises
Rejected with detached candidate results and leaves current graph,
material and history unchanged. Observation-only checks can commit an
invalid knowledge state. A checked no-op evaluates existing state without
advancing generation. tx.accepted is None until acknowledgement, True
on success, False on veto; tx.results holds detached ordered results.
SELECT results retain variables, row order, duplicate rows and unbound
values; ASK returns bool, graph queries return triples. Results on veto
are counterexamples, not committed observations. No Python callback
or query iterator crosses the native transaction boundary.

As with normal commit, any exception from the native publish call may
be an ambiguous acknowledgement; fail-stop until reopening. A declared
veto is distinct and does not poison the store. No new runtime package
or storage-format migration; experimental binding build/installation is
a separate gate. Query text is trusted; no resource limits, interactive
candidate queries, automatic invalidation, SHACL compiler or semantic
enforcement policy. Do not use stock wheels as if checks had run.

## Assertion and reference lifecycle (additive v3 extension)

Retire a live Assertion or MaterialReference with tx.retire(id). Its immutable
descriptor, UUID, application properties and assertions about it remain
addressable. The structural RDF type changes to RetiredAssertion or
RetiredMaterialReference; live queries must select ss:Assertion or
ss:MaterialReference explicitly (untyped graph patterns include both).
The structured descriptor's retired flag is false in previous generations,
true after retirement; old material remains resolvable by exact reference.
Retirement and replacement can be staged together with checks and history.
There is no reactivation, cascade, arbitrary object deletion or pruning.
Old clients that read retired types must upgrade (additive v3 extension;
no rewrite of existing stores, older readers reject unknown retired kinds).
No guarantee that retiring one statement invalidates other statements:
that is project policy. Retire does not imply falsehood or revoked consent.
