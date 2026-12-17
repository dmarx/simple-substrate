# Added: CHK-003 — Every labelled entry has a body

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 870f966d-da5b-56b2-b4a2-d7f83f010a49

## After

    {
      "assertions": [],
      "body_references": [
        "1748d7f1-ea6b-5c48-b047-1bf85aa57727"
      ],
      "fields": {
        "basis": "Already in force as profile check `missing-body`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-003",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme ?scheme ; <urn:luria:surface:v1:field/code> ?code . FILTER NOT EXISTS { ?r a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Every labelled entry has a body"
    }

### Body (1748d7f1-ea6b-5c48-b047-1bf85aa57727)

Rejects a labelled entry with no body material reference.

Converted unchanged from the profile check `missing-body`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
