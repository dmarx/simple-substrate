# Simple Substrate

Generated from native generation 112 (head 4160f486-6944-50b3-93f6-7b0c6663afc0). Derived projection: do not edit; the native record is authoritative.

Simple Substrate is the embedded graph and attributed-material foundation
for a configurable Luria knowledge environment for people and agents.
The intended system supports project-defined knowledge and collaboration,
standard graph inquiry, sound incremental validation and reproducible
history at collaborative scale. The present implementation is an early
working substrate and SDK, not the complete end state.

<sub>SEC-001 · grounded in ADR-001 (Active), ADR-002 (Active), ADR-003 (Active), GOAL-001 (Proposed), PROP-003 (Active)</sub>

## Start here

- [Product vision and requirements](docs/requirements.md) describes what we are building and
  how to judge it. Native transcription of the requirements is in progress.
- [Record state](project-record/baseline/STATE.md) and the [roadmap](project-record/baseline/ROADMAP.md)
  are generated from the native project record on every publication: adopted commitments,
  entries awaiting a standing decision, and open workstreams by priority.
- [Developer handoff](docs/developer-handoff.md) explains how to install, test and file knowledge.
- [Acceptance and implementation gaps](docs/acceptance.md) records evidence against each
  requirement. It is hand-maintained; check the generation it states before relying on it.

<sub>SEC-002 · grounded in DEC-001 (Proposed), OBS-018 (Observed), PROP-003 (Active), WS-004 (Proposed)</sub>

## Records and dependent projects

The [project record](project-record/README.md) is this project's native knowledge: decisions,
requirements, observations and procedures published as an exact Simple Substrate snapshot
and verified in CI. The [independent Luria SDK journal](sdk-record/README.md) records
SDK-specific design rationale and future extraction work.

For projects building on the SDK, see [configuring dependent authoring and composition
guards](docs/dependent-authoring.md) for prerequisite declarations, profile validation and
ordered publication. For a human-readable view of the accepted record, see the
[record publication guide](docs/human-record.md) (GitHub Pages / offline preview).

<sub>SEC-003 · grounded in ADR-003 (Active), PROC-002 (Described), PROT-002 (Described)</sub>

## Current kernel

Embedded graph and attributed material on [Oxigraph](https://github.com/oxigraph/oxigraph).
Python 3.11+. PyOxigraph is the sole runtime dependency of the kernel; the Luria SDK adds
Jinja2. The earlier standalone FancyDoc experiment is set aside.

Install with `pip install -e .` (or `pip install -e '.[sdk]'` for the SDK) and test with
`python -m unittest discover -s tests -v`. The [developer handoff](docs/developer-handoff.md)
covers the patched binding and the full regression loop.

<sub>SEC-004 · grounded in ADR-001 (Active), ADR-002 (Active), ADR-003 (Active)</sub>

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

<sub>SEC-005 · grounded in ADR-002 (Active), CON-001 (Defined)</sub>

A fragment is independently addressable; compositions are optional.
`tx.replace(document, start, end, parts)` revises the current composition,
preserving untouched occurrences and generating exact immediate origins
for split or copied ranges. Pinned references remain unchanged.
Graph and material writes commit together. Native SPARQL reads committed
state; structured reads see staged state. No interactive candidate SPARQL;
final-state native checks are described below.

See [architecture](docs/architecture.md) for the design. API and storage format
are provisional. Prior unmerged draft database formats are not supported by v3.
No code from the independent experimental branches is required.

<sub>SEC-006 · grounded in ADR-001 (Active), ADR-002 (Active), CON-001 (Defined)</sub>

## History

The examples continue from the one above, reopening the same database.

```python
with Store("knowledge.db") as store:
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

<sub>SEC-007 · grounded in ADR-001 (Active), PROP-003 (Active)</sub>

## Experimental checked transactions

With the patched PyOxigraph binding (see
[Oxigraph fork](https://github.com/dmarx/oxigraph/pull/1)):

```python
from simple_substrate import Rejected

with Store("knowledge.db") as store:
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

<sub>SEC-008 · grounded in OBS-003 (Observed), PROP-002 (Proposed), WS-003 (Proposed)</sub>

## About this page

This README is generated. Each part is a native SECTION entry of the project record, published
in position order by the `readme` view and verified byte for byte against the root README.md.
The line under each part names its section and the knowledge it relies on, with that
knowledge's current standing. To change the page, file `revise-section`, `add-section`,
`move-section` or `ground-section` through the record's
[direct filing procedure](docs/developer-handoff.md); editing README.md by hand fails
publication verification.

<sub>SEC-009 · grounded in DEC-001 (Proposed), DEC-002 (Proposed), OBS-020 (Observed)</sub>
