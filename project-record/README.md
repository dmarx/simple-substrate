# Simple Substrate project record — candidate publication

This is the first intended Git collaboration exercise using the installed
configurable SDK, not a new generic persistence mechanism. The project
profile declares its own observation/decision schemes, standing, actions,
three role-parameterized briefs and nine native checks. The earlier
project seed is a one-time bootstrap input. The actual record will be the
accepted N-Quads publication; local databases are replicas. Do not use
the seed or profile input to regenerate a published baseline: commit and
object identities would differ. No live database is committed to Git.

The publication job generates a **candidate** baseline containing the
nine previously transcribed entries (three owner directions, four
observations, two proposals), the exact governing context capture and
derived context/index. Owner review of the baseline is required before
it becomes the published authority. The initial profile and seed remain
bootstrap inputs, not competing mutable truth sources. Text describing
owner decisions is attributed to the assistant recorder, not presented
as a verbatim statement or authenticated owner signature.

The first real contribution files PROP-003, the MVP acceptance requirements,
against that exact baseline as a proposal, with evidence and reliance
references. The candidate native review is returned separately; a
disposable restore/apply verifies the mechanics, but the publishable
baseline is unchanged. A successful review is not approval. The actual
contribution will be filed on a separate branch after the baseline is
available; review and integration remain explicit.

The workflow has read-only repository permissions. It emits artifacts
and bounded text chunks so a GitHub-only collaborator can retrieve and
commit the candidate publication for review, without granting CI Git
write access. No automatic merging, synchronization, external service,
or authorized approval is implied. After initial publication, change
the record through reviewed contributions, not by editing seed/profile
or rebuilding them. A new snapshot and derived context/index are
published after review. The profile is a project example, not the
canonical Luria ontology. Trusted local configuration only.

## Layout and verification

```
genesis/base.nq            first published baseline (generation 14); never changes
contributions/<name>/      one archived, integrated contribution:
  contribution.json          the exact contribution
  review.json                its native review
  receipt.json               base and result descriptors, native receipt
baseline/                  current publication
  base.nq                    the record (authoritative)
  base.json, index.json,     derived from base.nq; regenerated and compared
  CONTEXT.md
pending/                   at most one contribution under review (optional)
  contribution.json, review.json
```

`<name>` is the proposal's code, or the contribution id when the action
has no code. The receipts, not the directory names or Git history, give
the order: each receipt's base is the previous receipt's result.

`scripts/record_publication.py` verifies a record from these files
alone:

1. Starting from `genesis/base.nq`, every archived contribution is
   reviewed and applied again, in chain order. Fresh reviews and
   receipts must equal the archived ones.
2. The replayed head must equal `baseline/base.nq` byte-for-byte, and
   `base.json`, `index.json` and `CONTEXT.md` must equal what the record
   derives.
3. On a PR, the baseline on the target branch must be a state of this
   chain. A PR built on an older or different record fails until the
   target branch is merged in and the contribution is reviewed again.
4. A pending contribution must be based on the current baseline, and a PR
   that carries one must not also change the baseline. CI writes the
   candidate next publication as the `candidate-integration` artifact
   (and as `INTEGRATION_CHUNK` log lines).

Contributing: file `pending/contribution.json` and `pending/review.json`
drafted against `baseline/base.json`. After CI, replace `baseline/` with
the candidate's `baseline/`, add its `contributions/<name>/`, delete
`pending/`, and push. The PR merges the integrated publication; merging
is the owner's acceptance. Only one contribution can be pending at a
time, and archived contributions are replayed in full on every run.
