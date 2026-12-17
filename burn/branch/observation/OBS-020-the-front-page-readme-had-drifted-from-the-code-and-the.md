# Added: OBS-020 — The front-page README had drifted from the code and the record

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: 0477359d-c67a-5a3d-b7ea-15510e98bba8

## After

    {
      "assertions": [],
      "body_references": [
        "6f95d391-da15-5279-87b3-2fddf88059d4"
      ],
      "fields": {
        "code": "OBS-020",
        "source": "https://github.com/dmarx/simple-substrate/blob/f2f4a00/README.md (main f2f4a00, native generation 101); tests/test_readme.py run in a Claude Code session, 2026-12-17; owner request in the same session.",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "The front-page README had drifted from the code and the record"
    }

### Body (6f95d391-da15-5279-87b3-2fddf88059d4)

# The front-page README had drifted from the code and the record

At main f2f4a00 (native generation 101) the repository README was hand-maintained prose and
nothing exercised it:

- Run in order, its second and third Python examples fail with "store closed": the first
  example opens the store in a `with` block that has closed before the later examples reuse
  `store`. Each block is plausible alone; the sequence the page presents does not work.
- It sends readers to docs/roadmap.md to see work ordered and to docs/acceptance.md for evidence
  against each requirement. The roadmap is now a generated projection (ROADMAP.md) and the
  acceptance ledger was last reconciled at native generation 28.
- It names no source for its claims, so a reader cannot tell which still rest on adopted
  decisions (ADR-001, ADR-002, ADR-003, PROP-003) and which are unexamined.

The owner asked that the README "live on the substrate and be published via the luria sdk",
decomposed into logical units associated with the knowledge and justifications they rely on,
"to make it harder for the README to go stale on us." This observation records the drift;
it does not adopt a remedy.
