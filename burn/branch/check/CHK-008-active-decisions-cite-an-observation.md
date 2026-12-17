# Added: CHK-008 — Active decisions cite an observation

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 2ae5cbb5-3241-53ea-acee-f9d710c3f54c

## After

    {
      "assertions": [],
      "body_references": [
        "caa88a45-9b0a-5c1c-9e72-624a0353fecf"
      ],
      "fields": {
        "basis": "Already in force as profile check `active-evidence`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-008",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme \"DECISION\" ; <urn:luria:surface:v1:field/status> \"Active\" . FILTER NOT EXISTS { ?a a ss:Assertion ; ss:source ?id ; ss:predicate <urn:luria:surface:v1:relation/evidence> ; ss:target ?e . ?e sf:scheme \"OBSERVATION\" } }",
        "severity": "blocking",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Active decisions cite an observation"
    }

### Body (caa88a45-9b0a-5c1c-9e72-624a0353fecf)

Rejects an Active decision with no `evidence` link to an observation.

Converted unchanged from the profile check `active-evidence`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
