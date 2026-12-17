# Simple Substrate

Simple Substrate is the embedded graph and attributed-material foundation
for a configurable Luria knowledge environment for people and agents.
The intended system supports project-defined knowledge and collaboration,
standard graph inquiry, sound incremental validation and reproducible
history at collaborative scale. The present implementation is an early
working substrate and SDK, not the complete end state.

**Start here:** [Product vision and requirements](docs/requirements.md) describes
what we are building and how to judge it. [Acceptance and implementation
gaps](docs/acceptance.md) tracks evidence against each requirement.
[Roadmap](docs/roadmap.md) orders the work; [developer handoff](docs/developer-handoff.md)
explains the current implementation and how to operate it.

For SDK-specific design rationale and future extraction work, see the
[independent Luria SDK journal](sdk-record/README.md).

For projects building on the SDK, see [configuring dependent authoring and
composition guards](docs/dependent-authoring.md) for prerequisite declarations,
profile validation and ordered publication.

For a human-readable view of the accepted record, see the
[record publication guide](docs/human-record.md) (GitHub Pages / offline preview).

## Current kernel

Embedded graph and attributed material on [Oxigraph](https://github.com/oxigraph/oxigraph).
Python 3.11+. Install with `pip install -e .`; test with
`python -m unittest discover -s tests -v`. PyOxigraph is the sole runtime
dependency. The earlier standalone FancyDoc experiment is set aside.

```python
from simple_substrate import Store, Selection, Interval

with Store("knowledge.db") as store:
    with store.transaction() as tx:
        claim = tx.create()
        evidence = tx.create()
        assertion = tx.connect(claim, "urn:example:supportedBy", evidence)
        fragment = tx.introduce("A supporting passage.", "Alice")
        quotation = Selection(fragment, (Interval(2, 12),))
        reference = tx.attach(assertion, "urn:example:quotation", quotation)
        document = tx.compose([fragment, fragment])
    with store.read() as view:
        result = view.material(reference)
        print(result.text)
        print(result.spans)
        print(view.query("""
            PREFIX ss: <urn:simple-substrate:v3:>
            SELECT ?claim ?evidence WHERE {
                ?assertion a ss:Assertion ;
                    ss:source ?claim ;
                    ss:predicate <urn:example:supportedBy> ;
                    ss:target ?evidence .
            }
        """))
```

A fragment is independently addressable; compositions are optional.
`tx.replace(document, start, end, parts)` revises the current composition,
preserving untouched occurrences and generating exact immediate origins
for split or copied ranges. Pinned references remain unchanged.
Graph and material writes commit together. Native SPARQL reads committed
state; structured reads see staged state. No interactive candidate SPARQL;
final-state native checks are described below.

See [architecture](docs/architecture.md), the [roadmap](docs/roadmap.md),
and the [developer handoff](docs/developer-handoff.md) for current priorities,
setup, verification and collaboration instructions. API and storage format are
provisional. Prior unmerged draft database formats are not supported by v3. No code from the independent experimental
branches is required.

## History

```python
with store.transaction(actor="Alice", message="Update title") as tx:
    tx.set_values(claim, "urn:example:title", ["Updated title"])

with store.read() as view:
    print(view.commit(view.generation))
    print(view.changes(view.generation))

with store.read(at=1) as view:
    print(view.entity(claim))
    print(view.material(reference).text)
```

Commit descriptors and exact net domain changes are retained atomically
in the same Oxigraph database. Historical structured reads are supported;
historical arbitrary SPARQL is not. Current-state SPARQL still uses the
default graph unless an explicit alternative dataset is requested.

## Experimental checked transactions

With the patched PyOxigraph binding (see
[Oxigraph fork](https://github.com/dmarx/oxigraph/pull/1)):

```python
from simple_substrate import Rejected

try:
    with store.transaction() as tx:
        tx.set_values(claim, "urn:example:title", ["Updated"])
        tx.check("ASK { ?s <urn:example:title> \"Updated\" }", expect="true")
except Rejected as error:
    print(error.results)  # actual rejected candidate results
```

Checks run on the final native candidate; no commit on veto.
Without the patched binding, registering a check raises
CapabilityUnavailable, rather than silently skipping it.
Ordinary transactions work on the released wheel.
