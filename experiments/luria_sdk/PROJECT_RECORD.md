# Dogfooding Simple Substrate

This is a checkout-local working record, not yet a collaborative Git
transport or a replacement for the existing repository documentation.
The reviewed JSON seed is a one-time bootstrap; the initialized local
Oxigraph database is authoritative for subsequent local edits. No
automatic sync, duplicate live authority, replay journal or publication.
To collaborate across checkouts we still need an explicit reviewed
interchange boundary. Do not commit mutable RocksDB directories to Git.

Use the verified patched PyOxigraph build from
[dmarx/oxigraph#1](https://github.com/dmarx/oxigraph/pull/1) and the
stacked candidate check implementation in #9. The CLI refuses writes
on an unpatched binding. Read-only inspection works on stock wheels.
Tests may use a disposable stock-wheel seed to exercise read/capture
semantics; this is not strict candidate enforcement.

From the checkout:

    python experiments/luria_sdk/project_record.py --db /tmp/ss-record init
    python experiments/luria_sdk/project_record.py --db /tmp/ss-record list
    python experiments/luria_sdk/project_record.py --db /tmp/ss-record show ADR-001
    python experiments/luria_sdk/project_record.py --db /tmp/ss-record check
    python experiments/luria_sdk/project_record.py --db /tmp/ss-record context
    python experiments/luria_sdk/project_record.py --db /tmp/ss-record capture --actor collaborator

The seed transcribes three actual owner directions, four observations
with source links and two open proposals. Text is attributed to the
bootstrap recorder, not falsely presented as a verbatim owner quote.
The public links substantiate implementation/experiment observations;
they do not authenticate the private approval conversation.
The owner should review the transcription in the PR. The existing
instructions and user directions remain authoritative.

The context command returns governing material separately from an index
of open proposals. Observation text is inspected via show, never silently
promoted to governing material. Capture freezes governing text using
native material references and records the selected IDs and generation.
There is no automatic freshness or review engine.

Propose uses a body file, a promotion condition, explicit actor and
optional evidence/reliance codes. Approve is a separate explicit operation
with actor and approval basis; it does not authenticate the actor or
determine whether actual owner permission was granted. Only use with
explicit approval. All policy checks are ordinary SPARQL evaluated at
the native commit boundary: duplicate codes, missing/ambiguous body,
missing proposal condition, Active entry without approval basis or
observation evidence, Active entry depending on non-Active premise.
These are scoped structural checks, not complete Luria lint semantics,
authorization, truth checking or proof of human approval.
Capture is non-governing; it uses the SDK expected-generation guard.
No general incremental evaluator or new runtime dependency.
