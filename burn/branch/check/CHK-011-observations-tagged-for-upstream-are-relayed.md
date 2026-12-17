# Added: CHK-011 — Observations tagged for upstream are relayed

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** CHECK
- **Standing (after):** Active
- Native identity: e1af09a0-d174-53d1-974a-ee90ee2a219f

## After

    {
      "assertions": [],
      "body_references": [
        "18596139-fcfb-5577-bcc2-f604ff33f99e"
      ],
      "fields": {
        "basis": "Owner direction: \"mechanise ensuring that consequential information like this makes it back upstream to the nucleation inquiry. some kind of tag at least.\"",
        "code": "CHK-011",
        "expect": "empty",
        "query": "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?id WHERE { ?id sf:scheme \"OBSERVATION\" ; <urn:luria:surface:v1:field/upstream> ?u . FILTER NOT EXISTS { ?id <urn:luria:surface:v1:field/relayed> ?r } }",
        "severity": "advisory",
        "status": "Active"
      },
      "scheme": "CHECK",
      "title": "Observations tagged for upstream are relayed"
    }

### Body (18596139-fcfb-5577-bcc2-f604ff33f99e)

Reports, without blocking, any observation tagged with an upstream relay target but no record of where the relay landed. Advisory by design: relaying happens outside this record, so the check keeps the debt visible on every review rather than blocking unrelated work.
