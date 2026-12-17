# Added: SEC-007 — README: history

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: c8124da4-df9a-508b-b37d-64c4864e2cdd

## After

    {
      "assertions": [
        [
          "2fa2a49b-d783-5d97-bf06-1d1f01a37a3c",
          "urn:luria:surface:v1:relation/grounds",
          "bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
        ],
        [
          "7f2ddfd3-b3fd-5a36-afbe-fa3d57b56707",
          "urn:luria:surface:v1:relation/grounds",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ]
      ],
      "body_references": [
        "b18cb1af-fcc6-531f-8e4a-304773bc22dc"
      ],
      "fields": {
        "code": "SEC-007",
        "document": "README",
        "grounds": [
          "9671270e-61f1-41af-8de3-57064aa8d288",
          "bbe766ab-85d4-548f-be0f-361e0e1e4bc3"
        ],
        "position": "0700",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: history"
    }

### Body (b18cb1af-fcc6-531f-8e4a-304773bc22dc)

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
