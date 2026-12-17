# Added: SEC-004 — README: current kernel and installation

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** SECTION
- **Standing (after):** Current
- Native identity: 64685779-9c13-5c43-90d0-321d8a8f295c

## After

    {
      "assertions": [
        [
          "40354d92-72ce-5454-a374-073c602bee7d",
          "urn:luria:surface:v1:relation/grounds",
          "cab3b5b0-a685-4405-abe9-387443bd049e"
        ],
        [
          "4b8b04e1-a630-56b7-be07-32caf8172c29",
          "urn:luria:surface:v1:relation/grounds",
          "7ed613b1-57d7-4a2b-ac37-e37b14e29ab7"
        ],
        [
          "7c58fd9b-0773-54f2-9eeb-0217b79f2556",
          "urn:luria:surface:v1:relation/grounds",
          "9671270e-61f1-41af-8de3-57064aa8d288"
        ]
      ],
      "body_references": [
        "2449386c-7758-585d-890a-6eef1c7024b2"
      ],
      "fields": {
        "code": "SEC-004",
        "document": "README",
        "grounds": [
          "9671270e-61f1-41af-8de3-57064aa8d288",
          "cab3b5b0-a685-4405-abe9-387443bd049e",
          "7ed613b1-57d7-4a2b-ac37-e37b14e29ab7"
        ],
        "position": "0400",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md",
        "status": "Current",
        "verification": "tests/test_readme.py: python examples run in order on the installed binding; relative links resolve."
      },
      "scheme": "SECTION",
      "title": "README: current kernel and installation"
    }

### Body (2449386c-7758-585d-890a-6eef1c7024b2)

## Current kernel

Embedded graph and attributed material on [Oxigraph](https://github.com/oxigraph/oxigraph).
Python 3.11+. PyOxigraph is the sole runtime dependency of the kernel; the Luria SDK adds
Jinja2. The earlier standalone FancyDoc experiment is set aside.

Install with `pip install -e .` (or `pip install -e '.[sdk]'` for the SDK) and test with
`python -m unittest discover -s tests -v`. The [developer handoff](docs/developer-handoff.md)
covers the patched binding and the full regression loop.
