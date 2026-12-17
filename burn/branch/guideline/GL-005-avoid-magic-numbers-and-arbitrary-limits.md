# Changed: GL-005 — Avoid magic numbers and arbitrary limits

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** GUIDELINE
- **Standing (after):** Active
- Native identity: d009886f-4f14-5901-b14f-7eeede232fd9

## Before

    {
      "assertions": [
        [
          "43902f83-750a-5d60-aa6d-e150b0ab7983",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        [
          "ce78e99f-1b11-53d0-a958-816012f611a7",
          "urn:luria:surface:v1:relation/evidence",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ]
      ],
      "body_references": [
        "62d995bd-b84b-59e7-ae01-3e7486b3b099"
      ],
      "fields": {
        "code": "GL-005",
        "condition": "When introducing, reviewing or changing a meaningful numeric threshold, bound or policy; excludes ordinary arithmetic and transparent protocol literals. Adoption review should inspect #101/#102 and relevant exceptions.",
        "evidence": [
          "2ccd53c7-c647-5640-b728-70e7b56954ce",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Proposed"
      },
      "scheme": "GUIDELINE",
      "title": "Avoid magic numbers and arbitrary limits"
    }

### Body (62d995bd-b84b-59e7-ae01-3e7486b3b099)

# Avoid magic numbers and arbitrary limits

## Local interpretation and scope

For #101: distinguish staging/approval scope from physical transaction cost. The owner clarified that batching was intended to limit physical writes/WAL, not how many prospective changes can be staged or approved. MAX_BATCH=8 was documented but no numerical rationale located; #102 removes the misplaced ceiling pending verification. No universal numerical lint or new fixed bound. Measure actual transaction cost and justify any later resource limit.

## Retained predecessor material (verbatim composition)


## Avoid magic numbers and arbitrary limits

A number that encodes policy, a resource bound, a threshold or a non-obvious invariant needs an explanation of what it means, where it comes from and why that value is appropriate. Prefer deriving it from the relevant constraint, standard, measurement or authored configuration. Do not replace an unjustified literal with a named constant and call the problem solved: if the bound has no real requirement, remove it. Use a named constant when a justified value needs shared meaning, not merely because it is numeric.

Ordinary arithmetic identities, obvious indices and protocol/schema literals whose meaning is clear do not need gratuitous names. Keep units explicit for meaningful limits; distinguish author-chosen semantic budgets, measured resource limits and model-specific constraints. Test the behavior at the real boundary and invalid values. Review context and purpose rather than enforcing a blanket numeric-literal lint. The PR #50 byte-budget ceiling was removed because it had no supporting requirement; max_bytes remains a positive integer chosen by the publication author.


## Provenance and limits

Luria Substrate GL-006@2, permanent source UUID 48e7cdff-c723-4860-ba15-6b1ccd78f107, last revision transaction 54, journal head 127, Git 9ec678caaf147fa4e20f800e3269ad236cb091f9; source material author(s): ChatGPT; revision actor: ChatGPT; predecessor standing Active. Source publication artifact 16718935034, https://github.com/dmarx/luria-substrate/actions/runs/49214851100; entry https://dmarx.github.io/luria-substrate/entry-48e7cdff-c723-4860-ba15-6b1ccd78f107.html.

Source fragments and occurrence identifiers: aa7bdb73-a739-4a8d-9d66-faefdb69bf5d / 4871651a-a48f-425a-bdf9-7840327dfab9 [0, 1134). Retained text is stored in this local native item's body, not remote-only. The historical source standing and original authorship are distinct from the contributor and local standing. The original fragment/occurrence IDs are recorded as provenance text; this is not a lossless native identity or relation migration.

Local standing Proposed; no adoption or assessment of satisfaction is asserted. The typed evidence links motivate review and are not authority.

## After

    {
      "assertions": [
        [
          "43902f83-750a-5d60-aa6d-e150b0ab7983",
          "urn:luria:surface:v1:relation/evidence",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        [
          "ce78e99f-1b11-53d0-a958-816012f611a7",
          "urn:luria:surface:v1:relation/evidence",
          "2ccd53c7-c647-5640-b728-70e7b56954ce"
        ]
      ],
      "body_references": [
        "62d995bd-b84b-59e7-ae01-3e7486b3b099"
      ],
      "fields": {
        "basis": "Batch adoption under GL-006. On 2026-12-17 the assistant gave the owner an overview of all 40 Proposed entries at native generation 117, with a recommended standing for each and six points flagged for the owner's judgement (the overview is reproduced in this filing's pull request description). The owner approved adopting the uncontested recommendations (\"let's adopt the stuff that's easy\") and kept the flagged entries for discussion. Adopted as published, without revision. The condition's review of #101/#102 is satisfied: #102 merged on 2026-12-16.",
        "code": "GL-005",
        "condition": "When introducing, reviewing or changing a meaningful numeric threshold, bound or policy; excludes ordinary arithmetic and transparent protocol literals. Adoption review should inspect #101/#102 and relevant exceptions.",
        "evidence": [
          "2ccd53c7-c647-5640-b728-70e7b56954ce",
          "0e597808-3332-5fef-912b-1ee30dabf73b"
        ],
        "status": "Active"
      },
      "scheme": "GUIDELINE",
      "title": "Avoid magic numbers and arbitrary limits"
    }

Body unchanged.
