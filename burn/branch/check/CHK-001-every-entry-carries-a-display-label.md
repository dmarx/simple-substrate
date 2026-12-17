# Added: CHK-001 — Every entry carries a display label

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Superseded
- Native identity: c289e103-dd2f-5744-a450-35ba2e0ae1f6

## After

    {
      "assertions": [],
      "body_references": [
        "69ac9381-d772-5a5d-9331-72ad3feba579"
      ],
      "fields": {
        "basis": "Already in force as profile check `missing-code`; converted unchanged per DEC-003, adopted by the owner (\"yes, file the decision and workstream\"; \"Start check conversion\").",
        "code": "CHK-001",
        "expect": "empty",
        "grounds": "Superseded by an advisory check with the identical query: labels are optional data, so a missing label is a prompt to add one, not a rejection (owner direction; WS-015).",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme ?scheme . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/code> ?code } }",
        "severity": "blocking",
        "status": "Superseded"
      },
      "scheme": "CHECK",
      "title": "Every entry carries a display label"
    }

### Body (69ac9381-d772-5a5d-9331-72ad3feba579)

Rejects any schemed entry without a `code` field (display label).

Converted unchanged from the profile check `missing-code`, which governed every filing before this conversion. The query is identical, so the constraint is unchanged; only where it lives changes (DEC-003).
