# Configuring dependent authoring and composition guards

This guide is for projects using the experimental Luria SDK, with or
without Simple Substrate's Git publication wrapper. The goal is to allow
independent objects to be authored together, without permitting a dependent
operation to use nonexistent or incompatible prerequisites.

## Which layer enables what?

| Layer | Configuration / activation | Guarantee |
| --- | --- | --- |
| Portable intent | `depends_on` (CLI: repeatable `--depends-on UUID`) | The named contribution commits must exist in the actual native history before the dependent action is planned. |
| Reconciliation | Format 3: `rebase: true`, optionally `allow_profile_extension: true`; dependent format 1: bounded additive profile plus create action | Explicitly scoped compatibility with the inspected historical base; not arbitrary schema evolution. |
| Project grammar | Typed reference fields, create-action required inputs and lifecycle actions in the installed profile | Targets resolve to allowed schemes; required reference inputs cannot be empty; the SDK refuses retiring the last required link. |
| Project-wide candidate rules | Profile `checks` (SPARQL with expected results) | Additional final-state invariants during reviewed native mutation. |
| Git publication | Use the submission reviewer and ordered-batch verifier in `scripts/` | Check a present dependency closure on disposable candidate snapshots; authorize the exact ordered batch and publish its final snapshot. |

There is no global switch to turn off an explicitly declared dependency.
The guard is opt-in **when drafting an intent**: a nonempty dependency
list declares the prerequisite. Once declared, review and apply must
enforce it. The SDK does not infer contribution dependencies from arbitrary
reference inputs. The project chooses when to declare them and which
actions, field guards, and native checks to expose. A plain transaction
or a direct SDK invocation is not the portable contribution workflow;
projects requiring this guard for authoritative publication must route
writes through reviewed contributions and enforce that boundary.

## Existing grammar: enable the guard per contribution

Allocate a contribution UUID before drafting each constituent. Its
predicted first entry UUID for a create action is

    luria-record identity "$COMPONENT_CONTRIBUTION_UUID"

The JSON result has a `first_allocated_identity` field. Use this entry
UUID in the dependent action's typed reference input file, not the
constituent's contribution UUID. Then draft the dependent intent:

    luria-record draft --base base.json \
      --actor "Contributor" --reason "Compose related entries" \
      --concurrent --allow-rebase \
      --id "$COMPOSITE_CONTRIBUTION_UUID" \
      --action describe-protocol --inputs composite-inputs.json \
      --depends-on "$POLICY_CONTRIBUTION_UUID" \
      --depends-on "$PROCEDURE_CONTRIBUTION_UUID" > composite.json

This example assumes the project's describe-protocol create action
already exists in the inspected profile. The input file must contain
the action's required fields (including title/body and actual predicted
entry UUIDs). The same options work for other configured actions subject
to their rebase/precondition rules. Format-3 dependencies require explicit
rebase opt-in. When a create may cross an unrelated additive profile
extension, explicitly add `--allow-profile-extension`. That option
requires unchanged authored action, source scheme, all allowed target
schemes, guarded schemes and checks. It does not permit newly introduced
actions or arbitrary modifications to grammar.

SDK equivalent:

    from luria_sdk import intent, first_identity

    dependent = intent(
        base, actor="Contributor", reason="Compose related entries",
        id=composite_contribution_uuid,
        action="describe-protocol",
        inputs={
            **other_required_inputs,
            "policies": [str(first_identity(policy_contribution_uuid))],
            "procedures": [str(first_identity(procedure_contribution_uuid))],
        },
        depends_on=[str(policy_contribution_uuid),
                    str(procedure_contribution_uuid)],
        rebase=True,
    )

The UUID prediction alone is not evidence that an entity exists.
The native prerequisite check uses contribution commit identities,
and the typed reference check uses entry identities. Neither substitutes
for the other. To guard specific effective field values as well, use
format-3 `--requires guards.json` (SDK `requires=[...]`), with each
guard shaped as `{"entry": "...", "scheme": "...", "field": "...",
"equals": ...}`. These are exact field-value preconditions, not inferred
semantic dependencies.

## New grammar: additive creation with dependencies

If the constituent introduces new schemes/actions and the composite
creates in one of those schemes, use a format-1 additive contribution
with the same authored additive profile and explicit dependencies.

    luria-record draft --base base.json --profile amended-profile.json \
      --actor "Contributor" --reason "Compose newly introduced objects" \
      --id "$COMPOSITE_CONTRIBUTION_UUID" \
      --action describe-protocol --inputs composite-inputs.json \
      --depends-on "$POLICY_CONTRIBUTION_UUID" \
      --depends-on "$PROCEDURE_CONTRIBUTION_UUID" > composite.json

Unlike format 3, this does not use `--concurrent` or
`--allow-profile-extension`. The equivalent SDK call is
`contribution(base, actor=..., reason=..., action=..., inputs=...,
profile=amended_profile, id=..., depends_on=[...])`. The optional
nonempty `depends_on` list extends format 1; omission preserves the
existing envelope. The action must create in a scheme newly introduced
relative to the authored profile. Historical ancestry and additive
reconciliation must verify; identical declarations introduced by an
earlier step are accounted for as already present. Profile migrations,
ordinary format-1 mutations without an amendment, and arbitrary
multi-action transactions are not enabled by this option.

Before a prerequisite has committed, standalone review raises
`luria_sdk.Blocked`. After prerequisites commit, review must still
resolve the actual entry references and pass all current checks.
Applying requires the exact fresh review; a successful review is not
authority to publish.

## Configure the composition itself in a profile

The following fragments illustrate the relevant declarations (not a
complete installable profile). For the composite scheme's `fields`:

```json
{
  "policies": {
    "kind": "reference",
    "many": true,
    "required": true,
    "targets": ["POLICY"]
  },
  "procedures": {
    "kind": "reference",
    "many": true,
    "required": true,
    "targets": ["PROCEDURE"]
  }
}
```

The corresponding create action must explicitly expose both inputs:

```json
{
  "operation": "create",
  "scheme": "PROTOCOL",
  "inputs": ["policies", "procedures"],
  "required": ["policies", "procedures"],
  "fixed": {"status": "Described"}
}
```

Supply matching status vocabulary and any project-specific fields,
label allocation, templates and views in the full profile. Required
scheme fields and required create inputs are distinct declarations in
the current action-local SDK. Configure relation lifecycle actions
(`link`, `replace-link`, `retire-link`) for the fields where changes
are allowed. The typed planner enforces allowed target schemes and
nonempty lists; retiring the last required reference is rejected.
These guards do not imply a complete global lint for arbitrary raw
kernel writes. If an invariant must hold across all reviewed actions,
include the corresponding final-state SPARQL check in the project's
installed profile. Changing existing checks is not an additive
format-1 amendment. See [architecture](architecture.md) and
[bounded profile reconciliation](profile-reconciliation.md).

## Enable joint review and publication in a Git-backed project

For the reference implementation, adopt the read-only publication
workflow, the publication configuration appropriate to the project's
own index/views, and the trusted scripts described in the
[project record runbook](../project-record/README.md). Put immutable
envelopes together under `project-record/submitted/<contribution UUID>.json`.
Submission CI rejects cycles, tries a present dependency closure in
predecessor-first order on disposable snapshots, and distinguishes
`SUBMISSION_DEPENDENCY_CHAIN_OK` from individual
`SUBMISSION_CANDIDATE_OK`. A truly unavailable predecessor may leave
the intent blocked. A present chain with invalid references, incompatible
grammar or failed native checks is not eligible.

Fetch the authoritative branch and review the explicit order with
`scripts/batch_publication.py --git-head ... --output ...
--id FIRST --id SECOND --id DEPENDENT`. Inspect every intermediate
review, then authorize once with the existing integrator and publish
one exact integration PR. For GitHub-only collaborators, the main
review artifact contains the suggested ordered batch. Each step retains
its original envelope, own native commit and receipt. Only the final
successor is published to main; a prefix is not authorized by approval
of the complete batch.

The reference wrapper has no fixed member-count ceiling for submission,
review or authorization. A finite chain of eligible intents is reviewed
and replayed in separate native transactions, with a single Git publication
of the complete chain. Physical database transaction and resource budgets
are distinct from the scope of approval (issue #101). Current CI and
artifact transport still have finite resources; failure cannot authorize a
partial chain. Cyclic dependencies are not supported by this path, and
the planner is not a general dependency solver.
The existing separation of submission and integration PRs still applies,
but no separate integration PR is required for each constituent.

Deploy required checks against the actual authoritative target and
protect the branch. A content-bound authorization attestation does not
authenticate a human, and a native guard does not grant publication
authority. For custom transport or authority mechanisms, preserve the
same explicit dependency checks, review/apply equality, typed resolution,
and scope-bound authorization.

## Verification examples

- `scripts/test_concurrent_intents.py`: existing-grammar dependencies
  and guards.
- `scripts/test_profile_extension_intents.py`: cross-profile create
  dependencies using historically pinned fixtures.
- `scripts/test_batch_publication.py`, `dependent_amendment()`: two
  constituent creations and a dependent creation in newly introduced
  grammar, joint review and exact batch replay, plus negative cases.

Run these against the checked-update binding and SDK environment from
the [developer handoff](developer-handoff.md). These tests are examples
of enforcement and integration, not a substitute for a project's own
policy checks, protected publication path, or authorization model.
