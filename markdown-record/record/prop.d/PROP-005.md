---
status: "Proposed"
title: "Pilot judgement-mediated grounding of guidelines"
condition: "Pilot the typed JUDGEMENT scheme and judgement-only GUIDELINE grounding in a single atomic profile-and-data transition. Validate the original committed state and the complete successor under their respective grammars; preserve old assertions in native history. Review the explicit interpretation and relation changes for the affected population, including the #135 example, and reject incomplete or mistyped candidates. Reuse existing native transaction and reference-typing machinery; extend portable SDK migration expression only as required."
evidence:
- "OBS-017"
---

# PROP-005: Pilot judgement-mediated grounding of guidelines

# Proposed distinction

An observation records experience; a judgement (provisional scheme name JUDGEMENT) articulates what is learned, inferred, evaluated or understood from that experience, in a specified context; a guideline recommends future conduct in light of that judgement. These can disagree independently. A judgement need not be a predictive hypothesis, a decision to act, or an adoption basis. Its epistemic standing and the guideline's normative adoption are distinct. This is the owner's proposed mediation, not an adopted ontology.

Worked example from [#135](https://github.com/dmarx/simple-substrate/issues/135):

- OBSERVATION: the reviewer could not identify the scheme of a Markdown preview without inferring it from its prose.
- JUDGEMENT: material readability does not imply epistemic legibility; omitting classification transfers interpretive work from the substrate to the reviewer. In this entry-oriented review task that undermines the intended attention-saving function of the projection. This is an interpretation, not an additional observed event, and may be challenged or scoped differently.
- GUIDELINE: preserve semantic identity in human-facing knowledge projections.

A reviewer could accept the observation while disputing the interpretation, accept the interpretation but prefer another response, or retain the guideline on other grounds. Preserve these possibilities. An insight can motivate several guidelines and a guideline can rest on several insights. Grounding is not automatic entailment.

# Revised mechanism: type the relations

The owner corrected the assistant's original per-observation path-check proposal. The admissible target of the relation kind grounding a guideline should exclude OBSERVATION. The mediation should emerge from the declared relation grammar, not an additional graph invariant over redundant direct edges.

Nucleation precedent: https://github.com/dmarx/nucleation/blob/85ec15fd678b23957ecc08ab5fdcf3549ea52a7c/luria.yaml. Its relations.rests_on.between maps ARG, CLAIM and DISTINCTION to CLAIM, while grounds.between maps ARG and CLAIM to CASE, LIT and THEORY. The local analogue in that notation is:

```yaml
grounds:
  between:
    GUIDELINE: JUDGEMENT
evidence:
  between:
    JUDGEMENT: OBSERVATION
```

This is scoped to the source scheme, not a universal restriction on every evidence relation. The local SDK already expresses the equivalent in per-scheme field declarations:

```json
{
  "GUIDELINE": {
    "grounds": {"kind": "reference", "many": true, "required": true, "targets": ["JUDGEMENT"]}
  },
  "JUDGEMENT": {
    "evidence": {"kind": "reference", "many": true, "required": true, "targets": ["OBSERVATION"]}
  }
}
```

This is an illustrative field fragment, not a complete profile or an executable amendment. The exact naming is provisional. Prefer grounds for the guideline relation to distinguish its semantics from observation evidence. Require the new grounding field in the new guideline authoring action; use SDK check_target to reject a mistyped target. JUDGEMENT should carry attributed material, scope and initial offered/proposed standing, with a correction path. The pilot concerns experience-grounded judgements; do not invent observations for a judgement with another kind of warrant. Whether further warrant types are needed remains open.

Retain historical direct links as historical evidence, not as the current grounding grammar. If direct observations are independently useful for provenance, a separately named optional provenance relation would be a different semantic role, not a second required grounding edge. The earlier proposal to require a redundant direct link and detect each uncovered observation path is withdrawn in favor of endpoint typing. Structural typing does not establish adequacy, truth or relevance of the interpretation.

# Atomic migration and validation

The owner clarified that multiple schema and data changes can be made in one transaction, with constraints enforced before and after. The desired change is a single transition from a valid committed state under the original profile to a valid committed state under the revised profile. No additive intermediate profile permitting both meanings, temporarily incomplete guideline, or separately committed judgement is required.

At G80 GUIDELINE.evidence is a required OBSERVATION reference and propose-guideline requires it. For the affected population, explicitly author the judgements (or reuse a suitable existing one), link their evidence, retire old guideline grounding assertions, establish judgement-only grounds, and stage the revised scheme/field/action declarations and profile digest together. Preserve guideline identities, existing standing, attributable interpretation and exact history; do not manufacture retrospective rationale to fill a mandatory field. If a legitimate existing case cannot be interpreted responsibly, the proposed complete migration is not ready and its unresolved grounds should be exposed rather than hidden. [#135](https://github.com/dmarx/simple-substrate/issues/135) is still submitted as envelopes at G80; account for pending intents separately from committed state, never silently rewrite their historical authored bytes.

Mechanism: Transaction already stages multiple operations and registers checks against the final candidate; checked_update atomically accepts or vetoes. The existing publication path checks committed base and successor, and transport.stage already combines profile replacement with bounded migration operations. Native review can observe the complete candidate and veto unconditionally, then apply the exact reviewed delta against the inspected generation. The old profile's constraints govern the base; the new profile's constraints govern the successor. Do not require each intermediate staging step to satisfy both. The current portable SDK revision planner lacks this particular composed relation/schema migration, and the action planner validates references against its planning view. Extend the existing migration expression/staging path as needed for explicit authored operations and their dependencies; this is a surface limitation, not a kernel limitation or a reason to split the commit. Where low-level staging bypasses ordinary action validation, register final-state checks for required grounds and correct relation endpoint schemes, not a redundant per-observation path rule.

Discriminating tests: valid original and valid successor under their respective profiles; one native generation advance for the complete change; rejected final candidate for missing grounds, an OBSERVATION target, an invalid judgement evidence target, or unresolved required data; unchanged base/history on rejection; retained retired assertions and original profile through historical access; exact reviewed delta and deterministic replay. Also test ordinary new guideline creation/link validation under the revised profile. No tests have yet been run for this migration.

Related [#132](https://github.com/dmarx/simple-substrate/issues/132)/#135, [#84](https://github.com/dmarx/simple-substrate/issues/84) (profile evolution), [#94](https://github.com/dmarx/simple-substrate/issues/94) (grounds/assessments), [DP-002](../dp.d/DP-002.md), [DP-004](../dp.d/DP-004.md), [DP-005](../dp.d/DP-005.md) and [DP-006](../dp.d/DP-006.md). This decision records a revised proposal, not approval or implementation of a profile amendment.
