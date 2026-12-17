# Added: CHK-005 — Observations record their source

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 50c75c46-7c42-5cea-b168-e428dcc8e5de

## After

    {
      "assertions": [],
      "body_references": [
        "6fbf0e05-152e-5f67-8701-5c8140053ce3"
      ],
      "fields": {
        "basis": "Already in force as profile check `observation-source`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-005",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme \"OBSERVATION\" . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/source> ?s . FILTER(STRLEN(STR(?s))>0) } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Observations record their source"
    }

### Body (6fbf0e05-152e-5f67-8701-5c8140053ce3)

Rejects an observation without a nonempty `source`.

Converted unchanged from the profile check `observation-source`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
