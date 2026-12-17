# Added: DEC-002 — Publish the repository README from grounded native sections

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** DECISION
- **Standing (after):** Proposed
- Native identity: ed389756-4c87-5477-a97b-ec0d03b34a2b

## After

    {
      "assertions": [
        [
          "11533ecd-b82d-59e7-beed-24c6a0b4150a",
          "urn:luria:surface:v1:relation/evidence",
          "0477359d-c67a-5a3d-b7ea-15510e98bba8"
        ],
        [
          "a10589bd-1bd5-5519-9324-1804978ae513",
          "urn:luria:surface:v1:relation/evidence",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308"
        ]
      ],
      "body_references": [
        "fde6422b-0372-5f9a-be2f-06a72cba2991"
      ],
      "fields": {
        "code": "DEC-002",
        "condition": "The repository front page (README.md) of the Simple Substrate project; does not change the standing of any entry a section cites.",
        "evidence": [
          "0477359d-c67a-5a3d-b7ea-15510e98bba8",
          "a55b6ec3-9fac-5bf8-9013-e2d04488e308"
        ],
        "status": "Proposed"
      },
      "scheme": "DECISION",
      "title": "Publish the repository README from grounded native sections"
    }

### Body (fde6422b-0372-5f9a-be2f-06a72cba2991)

# Publish the repository README from grounded native sections

## Context

The README drifted from the code and the record (see the linked observations), as other
hand-maintained orientation documents had. The owner asked for the README to live on the
substrate and be published by the Luria SDK, decomposed into units tied to the knowledge that
justifies them. DEC-001 (Proposed) already generates STATE.md and ROADMAP.md as publication
projections.

## Proposed decision

1. A project-local SECTION scheme holds published text as units with a document name, a
   four-digit position, a source address, an optional verification note and typed `grounds`
   links to the decisions, concepts, requirements, observations and other entries the text
   relies on. Sections are Current or Retired; lifecycle actions add, revise, move, retire,
   restore, ground and unground them.
2. The `readme` view renders Current README sections in position order. Each section ends with
   its label and its grounds with their current standing; a ground that is Withdrawn or
   Superseded is flagged in the rendered page itself.
3. Publication configuration renders README.md from that view and mirrors it to the repository
   root. Publication verification refuses any pull request whose root README.md differs from the
   verified projection, so the README changes only through a native filing (or a projection
   refresh), and `scripts/refresh_projections.py` writes the mirror.
4. tests/test_readme.py runs the README's Python examples in order and resolves its relative
   links, so text that is correctly published but no longer true of the code fails CI.

## Alternatives considered

- A CI check that compares a hand-written README with fragments: keeps two copies of the text.
- Generating only a "current state" README block: leaves most claims unexamined.
- One native entry for the whole README: one ground list for every claim, and any edit
  revises everything.
- A blocking native check on stale grounds: profile checks cannot be added by an additive
  amendment, and blocking a withdrawal on documentation is a separate policy question; the
  rendered flag and review make the dependency visible instead.

## Consequences and limits

The README states its native generation and changes on every publication. Relative links are
written for the repository root, so they do not resolve in the baseline copy. Grounding is a
claim of reliance, not of verification: a section can cite an Active decision and still be
wrong, which is why concrete claims also have an automated check. Standing of this decision is
Proposed.
