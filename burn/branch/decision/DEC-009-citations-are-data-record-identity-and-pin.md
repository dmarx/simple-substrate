# Added: DEC-009 — Citations are data: record, identity and pin

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Proposed
- Native identity: 106f7d01-30f6-5f8e-80f0-81339109b95f

## After

    {
      "assertions": [
        [
          "081518d5-e196-5f04-8efe-b236056663fa",
          "urn:luria:surface:v1:relation/evidence",
          "118046a3-53fe-5552-8990-f6174ee7f2ff"
        ],
        [
          "5c1c4c72-4b63-550e-9ffd-979706dddb79",
          "urn:luria:surface:v1:relation/evidence",
          "a917381c-69c5-5672-9678-d570805fb165"
        ]
      ],
      "body_references": [
        "fa83edc8-fd19-5c08-a50a-03cf3c7d851f"
      ],
      "fields": {
        "code": "DEC-009",
        "condition": "Wherever material or text fields cite an entry, in this record or another.",
        "evidence": [
          "118046a3-53fe-5552-8990-f6174ee7f2ff",
          "a917381c-69c5-5672-9678-d570805fb165"
        ],
        "status": "Proposed"
      },
      "scheme": "DECISION",
      "title": "Citations are data: record, identity and pin"
    }

### Body (fa83edc8-fd19-5c08-a50a-03cf3c7d851f)

Citations inside material are opaque strings today, so the record cannot tell a local citation from a foreign one, resolve or render it, or notice it breaking. Three broke at once: workstream prose citing PROP-001 after its relabel; DP-004's grounding citing the predecessor journal's "GL-008@2", which now reads as this record's unrelated GL-008; and the `upstream` field, which names a nucleation entry as free text.

Make a citation a primitive: (record, identity, pin). Record is a stable record identity (the federation experiment already carries source record identity and refuses the wrong record). Identity is the cited entry's UUID, or its code where that record uses codes as identity. A pin (generation or commit) fixes what a foreign citation read; local citations follow the live entry unless they cite an exact revision. Views render local citations with the current label and foreign ones with the label at the pin, linked to the pinned publication, so relabels break nothing in either record. Advisory checks report unresolvable citations and reliance on Withdrawn or Superseded entries. One primitive serves WS-016 (labels in prose), WS-018 (relay targets), the handoff guard and cross-record grounding; legacy prose converts by explicit body revision, never by silent rewrite.

Nucleation already solves part of this, and its form should be reused rather than reinvented. Its luria.yaml declares remotes (ANTH: a repository, a ref and a directory per scheme; arXiv and DOI: a uid pattern and a URL template), and cites across records with a prefixed code (ANTH-LIT-123): "the prefix is what keeps LIT-001 here from being LIT-001 there". A declared remote is the light form of the record part: a namespace plus a resolver. Its remotes follow `ref: main`; a per-citation ref allows either live (where it stands now, for relays) or pinned (what was read, for grounding). Within its own record nucleation keeps prose citations correct by rewriting them mechanically at one serialization point (`luria concretize`, recording `formerly:`), because its codes are identity; citing by identity token makes that rewrite unnecessary here.
