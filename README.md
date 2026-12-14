# Simple Substrate

An embedded graph and attributed-material library, built on
[Oxigraph](https://github.com/oxigraph/oxigraph) and
[FancyDoc](https://github.com/dmarx/fancydoc). No Salsa, custom query engine,
ontology or application-specific knowledge policy.

Status: first implementation slice, experimental API and storage format.
Python 3.11+. Install from this checkout with `pip install -e .`
(FancyDoc is pinned to an exact Git commit). Run `python -m unittest discover -s tests -v`.

```python
from uuid import uuid4
from simple_substrate import Store
from fancydoc import Fragment, from_fragment, materialize

with Store("knowledge.db") as store:
    with store.transaction() as tx:
        claim = tx.create()
        evidence = tx.create()
        assertion = tx.connect(claim, "urn:example:supportedBy", evidence)
        tx.set_values(claim, "urn:example:title", ["A claim"])
        fragment = Fragment.introduce("A supporting passage.", "Alice")
        address = tx.apply(materialize(from_fragment(fragment), uuid4(),
                                       new_fragments=(fragment,)))
        reference = tx.attach(assertion, "urn:example:rationale", address)
    with store.read() as view:
        print(view.material(reference).render(view))
        print(view.query("""
            PREFIX ss: <urn:simple-substrate:v1:>
            SELECT ?claim ?evidence WHERE {
                ?assertion a ss:Assertion ;
                    ss:source ?claim ;
                    ss:predicate <urn:example:supportedBy> ;
                    ss:target ?evidence .
            }
        """))
```

Graph assertions have independent identities, including parallel assertions
and assertions about assertions. Material references are independently
addressable and pinned to exact revisions or selections. Oxigraph stores
both the graph and immutable FancyDoc material; one atomic update publishes
both. Native SPARQL reads the committed graph. Structured transaction reads
see staged values; candidate SPARQL is not implemented.

See [architecture and boundaries](docs/architecture.md) for decisions,
limitations and next gates. This implementation is independent of the
experimental PRs. None of the old experimental runtime is imported.
