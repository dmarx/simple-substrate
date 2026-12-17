# Added: GL-009 — Make something an entry when the record must refer to it, give it standing and revise it

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Proposed
- Native identity: f0fd7459-d4da-5b35-9f2f-27ec78c552b9

## After

    {
      "assertions": [
        [
          "bfe08f84-ea0b-508a-8286-7d4e97d1a32f",
          "urn:luria:surface:v1:relation/evidence",
          "478f4f31-fa85-5bcd-8f17-242314eb78af"
        ],
        [
          "d0ef5dae-28c2-530c-a828-a5b08ef752be",
          "urn:luria:surface:v1:relation/evidence",
          "a917381c-69c5-5672-9678-d570805fb165"
        ]
      ],
      "body_references": [
        "267d9524-b9a2-5cd9-9ad6-86ad53d3c0de"
      ],
      "fields": {
        "code": "GL-009",
        "condition": "Deciding whether to represent something as a record entry rather than as mechanism or material.",
        "evidence": [
          "478f4f31-fa85-5bcd-8f17-242314eb78af",
          "a917381c-69c5-5672-9678-d570805fb165"
        ],
        "status": "Proposed"
      },
      "scheme": "GUIDELINE",
      "title": "Make something an entry when the record must refer to it, give it standing and revise it"
    }

### Body (267d9524-b9a2-5cd9-9ad6-86ad53d3c0de)

Everything in the kernel is already addressable (entries, assertions, material references), so addressability alone does not make something knowledge. Represent it as an entry when the record needs to refer to it, give it standing (Proposed, Active, Superseded, Retired), and change it over time with recorded grounds. Checks meet all three, which is why they moved out of the profile (DEC-003).

Commits, delta graphs and the profile digest are addressable but are the mechanism's own bookkeeping: nothing argues with or revises them, so they stay mechanism. Body text stays material, what an entry says; when prose must point at something it cites an identity rather than becoming an entry. Compare nucleation's SYNTHESIS-013, "Addressability, not storage, nucleates argument", where identity criteria are stipulated by the record's decision.
