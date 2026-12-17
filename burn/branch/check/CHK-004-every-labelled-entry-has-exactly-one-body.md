# Added: CHK-004 — Every labelled entry has exactly one body

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 62d31232-86ab-5f2b-a4b9-a3baf5acdc01

## After

    {
      "assertions": [],
      "body_references": [
        "6f24ab7c-0178-519e-b263-fd224b3dd4a2"
      ],
      "fields": {
        "basis": "Already in force as profile check `ambiguous-body`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-004",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme ?scheme ; <urn:luria:surface:v1:field/code> ?code . ?r a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . ?s a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . FILTER(?r != ?s) }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Every labelled entry has exactly one body"
    }

### Body (6f24ab7c-0178-519e-b263-fd224b3dd4a2)

Rejects a labelled entry with more than one body material reference.

Converted unchanged from the profile check `ambiguous-body`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
