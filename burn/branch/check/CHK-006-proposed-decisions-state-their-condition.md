# Added: CHK-006 — Proposed decisions state their condition

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 09ef6c09-c436-5fdc-a51b-1b22d879d921

## After

    {
      "assertions": [],
      "body_references": [
        "83fc84cd-f33e-5235-bee0-83a01f1afe67"
      ],
      "fields": {
        "basis": "Already in force as profile check `proposal-condition`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-006",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme \"DECISION\" ; <urn:luria:surface:v1:field/status> \"Proposed\" . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/condition> ?c . FILTER(STRLEN(STR(?c))>0) } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Proposed decisions state their condition"
    }

### Body (83fc84cd-f33e-5235-bee0-83a01f1afe67)

Rejects a Proposed decision without a nonempty `condition`.

Converted unchanged from the profile check `proposal-condition`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
