# Luria SDK — independent perspective

This directory is the native design journal for the Luria SDK, currently
co-located with Simple Substrate. Record identity: `928763e1-77aa-49a6-b818-3e52c473db70`.
Its own grammar, entries, standing, history and publication chain are
independent of `project-record/`. The backend journal remains authoritative
for backend decisions. A cross-record source is an explicit pinned citation,
not a same-record assertion, imported governing standing, or automatic
synchronization. The eventual code extraction is a goal, not completed work.

Start with [baseline/CONTEXT.md](baseline/CONTEXT.md) and
[baseline/index.json](baseline/index.json). The authoritative published
snapshot is `baseline/base.nq` with `base.json`; `genesis-profile.json`,
`seed.json` and `record.json` describe the independently replayable
bootstrap, not the mutable current profile or a replacement for history.
The local bootstrap uses a small configured observation / judgement /
goal / decision / principle grammar. Proposed interpretations, goals and
principles are not adopted merely by being filed.

## File SDK knowledge

Use the same SDK and direct-publication tooling, with this record as the
explicit target. Do not copy a primary-record descriptor or invent a
cross-record typed reference.

    python -I scripts/direct_publication.py --record sdk-record --output /tmp/sdk-filing --contribution /tmp/intent.json

The independent SDK journal workflow checks the exact base and candidate.
For GitHub-only authors add temporary `sdk-record/submitted/<id>.json`
on a PR; use the SDK candidate artifact and replace it with the generated
baseline and archive before merging. Never merge a temporary envelope as
a published transition. The independent bootstrap must likewise publish
its verified baseline and contribution archives before merging. File as
you go for SDK design; cross-cutting changes may warrant linked entries
in both records, without duplicating authority. Separate publication
does not provide a cross-record atomic transaction.

## Initial boundary

SDK: profile/action/view interpretation, portable review, typed graph
transformations, authoring and collaboration semantics. Backend: native
graph/material operations, identity, history, transaction and candidate
check contracts. Shared adapters or publication tooling are not presumed
to belong to either future package until reviewed. Source evidence is
pinned to primary G84 / Git `0089abb9f817aa004bc624de7a6d1ae7a840ef9b`; no claim of standalone package
or release readiness.
