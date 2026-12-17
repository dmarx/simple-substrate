# Roadmap

**The roadmap is generated.** Working priorities are native WORKSTREAM
entries in the project record, rendered by priority into
[ROADMAP.md](../project-record/baseline/ROADMAP.md) on every publication
and verified in CI. For current state and standing see the generated
[record state](../project-record/baseline/STATE.md). Workstreams are filed
Proposed: sequencing is a working plan, not adoption, and a requirement's
importance does not depend on its workstream's priority.

This page keeps only the product direction that frames the workstreams.
The hand-maintained sequencing it previously held (last reconciled at
native G28) was transcribed into WS-001 to WS-014 at G84; see the
[Git history of this file](https://github.com/dmarx/simple-substrate/commits/main/docs/roadmap.md)
for the original text.

## Product direction

Build a small, embedded, trustworthy substrate for knowledge work and a
configurable Luria interaction layer over it. People and agents should be
able to inspect governing context, introduce knowledge and attributed
material, challenge or correct existing knowledge, adapt the representational
grammar, and collaborate without maintaining their own invalidation machinery.

Identity is allocated locally; knowledge is authored concurrently;
integration is authorized and serialized; ordering is assigned at publication.
<!-- cite transport: governed-by ADR-003 #ecdb6a1add88, evidence OBS-004 #b1e355a77314, evidence OBS-005 #1466bc5266ca — Pilot uses the native substrate rather than importing the old custom journal; Legacy collaboration workflows informed the boundary; First actual reviewed Git-mediated native contribution. -->Use Git as a transport and review surface, not as the knowledge transaction
model.<!-- /cite transport --> Luria's shipping implementation and actual Nucleation/Anthology
workflows are evidence of user needs, not a mandate to preserve old mechanics.

Keep these boundaries:

<!-- cite native-kernel: governed-by ADR-001 #d97371c9c699, governed-by ADR-002 #5a59efc7403d, evidence OBS-003 #06971dd2ed78 — Native graph engine; Native material; Checked native candidate verification. -->- **Substrate:** independent identity, attributed material, native graph
  inquiry, atomic transactions, history and generic candidate validation.<!-- /cite native-kernel -->
- **Luria SDK:** configurable schemes, fields, relationships, actions, views,
  standing, review, intent and preconditions. <!-- cite sdk-boundary: governed-by ADR-003 #ecdb6a1add88 — The SDK pilot is configured per project. -->No universal knowledge ontology.<!-- /cite sdk-boundary -->
- **Publication adapter:** authorized transition of a named authoritative
  head, receipts, independent review, reproducible replicas.
- **Computation:** sound incremental evaluation and freshness over graph
  state, separate from domain-specific interpretation.

## Changing the roadmap

File native knowledge rather than editing Markdown (see the
[developer handoff](developer-handoff.md#contributing-knowledge)):

| Change | Configured action |
| --- | --- |
| New line of work | `propose-workstream` (priority, exit criteria, source, optional tracking and typed links to requirements, goals and observations) |
| Adopt as current work | `record-workstream-basis`, then `adopt-workstream` |
| Reprioritize or restate | `set-workstream-priority`, `set-workstream-exit`, `set-workstream-tracking`, `correct-workstream` |
| Close | `complete-workstream` (record evidence separately), `defer-workstream`, `withdraw-workstream` |
| Relate | `link-`/`retire-workstream-requirement`, `-goal`, `-evidence` |

Use `luria-record discover` on a restored replica for the exact action
contracts. The generated roadmap follows at the next publication. <!-- cite proposed-gates: governed-by PROP-003 #73a837892f70 — Preserve the proposed general requirements when evaluating a bounded pilot; proposal is not adopted. PROP-003 was adopted after this pin; re-pinned as governing. -->Do not
silently drop the incremental (I1–I5) or scale (S1–S2) requirements to
declare an MVP;<!-- /cite proposed-gates --> withdrawing a workstream is an explicit, reviewable action.
