# Added: SEC-005 — README: graph and material example

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: 63965acc-5b48-5c74-a52c-57fc3bb60799

## After

    {
      "assertions": [
        [
          "0699721f-2a92-5da3-ad0e-d280158fa29a",
          "urn:luria:surface:v1:relation/grounds",
          "082cd110-4d74-5107-9e9b-27243c9dbc90"
        ],
        [
          "70ac61bc-2d4f-5502-a1d2-46573dd58aa8",
          "urn:luria:surface:v1:relation/grounds",
          "cab3b5b0-a685-4405-abe9-387443bd049e"
        ]
      ],
      "body_references": [
        "7edccf81-5aac-5473-af49-712e7f72c411"
      ],
      "fields": {
        "code": "SEC-005",
        "document": "README",
        "grounds": [
          "082cd110-4d74-5107-9e9b-27243c9dbc90",
          "cab3b5b0-a685-4405-abe9-387443bd049e"
        ],
        "position": "0500",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: graph and material example"
    }

### Body (7edccf81-5aac-5473-af49-712e7f72c411)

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
