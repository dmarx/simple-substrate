# Added: CHK-007 — Active decisions record their basis

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 15fcfc4e-23c6-5f08-b9f1-ab9627785439

## After

    {
      "assertions": [],
      "body_references": [
        "ef1afd67-40ae-5420-a6a0-81325ec263ed"
      ],
      "fields": {
        "basis": "Already in force as profile check `active-basis`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-007",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme \"DECISION\" ; <urn:luria:surface:v1:field/status> \"Active\" . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/basis> ?b . FILTER(STRLEN(STR(?b))>0) } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Active decisions record their basis"
    }

### Body (ef1afd67-40ae-5420-a6a0-81325ec263ed)

Rejects an Active decision without a nonempty `basis`.

Converted unchanged from the profile check `active-basis`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
