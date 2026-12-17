# Added: CHK-002 — Display labels are unique

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 93e7944c-c51d-5a79-a856-e011d70342dd

## After

    {
      "assertions": [],
      "body_references": [
        "a5acc7cf-05b2-5e32-82b0-ed7d1f1ed634"
      ],
      "fields": {
        "basis": "Already in force as profile check `duplicate-code`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-002",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?code WHERE { ?a sf:scheme ?sa ; <urn:luria:surface:v1:field/code> ?code . ?b sf:scheme ?sb ; <urn:luria:surface:v1:field/code> ?code . FILTER(?a != ?b) }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Display labels are unique"
    }

### Body (a5acc7cf-05b2-5e32-82b0-ed7d1f1ed634)

Rejects two distinct entries sharing a display label.

Converted unchanged from the profile check `duplicate-code`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
