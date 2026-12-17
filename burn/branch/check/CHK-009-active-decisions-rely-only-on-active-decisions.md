# Added: CHK-009 — Active decisions rely only on Active decisions

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 069d7619-7207-5277-be80-f3b99f9ad290

## After

    {
      "assertions": [],
      "body_references": [
        "27fc486f-eeff-5f16-a149-1fd60447cd94"
      ],
      "fields": {
        "basis": "Already in force as profile check `active-reliance`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-009",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id ?p WHERE { ?id sf:scheme \"DECISION\" ; <urn:luria:surface:v1:field/status> \"Active\" . ?a a ss:Assertion ; ss:source ?id ; ss:predicate <urn:luria:surface:v1:relation/depends_on> ; ss:target ?p . FILTER NOT EXISTS { ?p sf:scheme \"DECISION\" ; <urn:luria:surface:v1:field/status> \"Active\" } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Active decisions rely only on Active decisions"
    }

### Body (27fc486f-eeff-5f16-a149-1fd60447cd94)

Rejects an Active decision whose `depends_on` target is not an Active decision.

Converted unchanged from the profile check `active-reliance`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
