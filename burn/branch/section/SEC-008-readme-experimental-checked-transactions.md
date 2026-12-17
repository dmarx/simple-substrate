# Added: SEC-008 — README: experimental checked transactions

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: 5d88732e-2626-5410-858e-7b163bc76cd7

## After

    {
      "assertions": [
        [
          "372df99f-b978-5b42-b99c-3672d8c63494",
          "urn:luria:surface:v1:relation/grounds",
          "6b033051-22ab-52f4-b667-cc36b61edd02"
        ],
        [
          "81ce2e65-208a-51b0-ac39-c92674394481",
          "urn:luria:surface:v1:relation/grounds",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13"
        ],
        [
          "fd6b519c-831c-5aab-af42-765cea6ba859",
          "urn:luria:surface:v1:relation/grounds",
          "20c11162-4a13-4b86-91ee-bf6d054cb161"
        ]
      ],
      "body_references": [
        "28ea9249-9bd5-5cb1-90c0-13c5d5ccdf49"
      ],
      "fields": {
        "code": "SEC-008",
        "document": "README",
        "grounds": [
          "20c11162-4a13-4b86-91ee-bf6d054cb161",
          "56e7a5e2-c6c2-4bde-9439-7df2186f3c13",
          "6b033051-22ab-52f4-b667-cc36b61edd02"
        ],
        "position": "0800",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: experimental checked transactions"
    }

### Body (28ea9249-9bd5-5cb1-90c0-13c5d5ccdf49)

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
