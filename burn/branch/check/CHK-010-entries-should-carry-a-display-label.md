# Added: CHK-010 — Entries should carry a display label

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: 77ce9142-895c-529c-97e8-750956f84353

## After

    {
      "assertions": [
        [
          "f94981b7-463a-5d0e-bc0c-4e7a2a8f2288",
          "urn:luria:surface:v1:relation/supersedes",
          "c289e103-dd2f-5744-a450-35ba2e0ae1f6"
        ]
      ],
      "body_references": [
        "7f2a76f1-5f2c-5413-8d84-1b50276e41f5"
      ],
      "fields": {
        "basis": "Owner direction: the label can be null, resolving by configured logic, \"with an easy way to change it to resolve empty or to throw a warning (i.e. to softly encourage the user to add a label) or an error\". WS-015's exit criteria include making the missing-label check advisory.",
        "code": "CHK-010",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme ?scheme . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/code> ?code } }",
        "severity": "advisory",
        "status": "Active",
        "supersedes": [
          "c289e103-dd2f-5744-a450-35ba2e0ae1f6"
        ]
      },
      "scheme": "CHECK",
      "title": "Entries should carry a display label"
    }

### Body (7f2a76f1-5f2c-5413-8d84-1b50276e41f5)

Reports, without blocking, any schemed entry without a `code` field (display label).

Labels are optional data. A missing label is surfaced as a soft prompt to add one rather than a rejection. Supersedes the blocking check with the same query.
