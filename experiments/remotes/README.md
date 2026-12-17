# Remote records: first slice (WS-020)

A record cites entries of another record by remote and code, pinned to a
commit, and resolves those citations offline from a committed lock. This is
the first slice of WS-020 ("Remote records cited by identity, pinned and
resolved offline"), motivated by OBS-033's first gap: this record could
cite dmarx/nucleation only as free text, and the relay of OBS-026, OBS-029
and OBS-031 (dmarx/nucleation#1121) had to cite by commit and spell a
colliding label out in words.

It follows upstream Luria's remote model (`luria remotes`, its lockfile and
content pins): a remote's identity is distinct from its pin, discovery is an
explicit command whose output is committed, and checks never open a socket.
It differs in reading the remote's own configuration and frontmatter at the
pin, so it can say whether a cited entry is in force, which Luria cannot.

## Pieces

| Piece | What it holds |
| --- | --- |
| `remotes.json` (manifest) | Each remote: name, repository, layout, pinned commit. |
| `[[NUC:QUESTION-285]]` (token) | A citation in material or a field value: remote name, then the remote's own code. |
| `remotes.lock.json` (lock) | Per remote, the commit; per cited entry, path, Git blob, title, status and whether the status is in force at the pin. |
| `remotes.py lock` | Resolve every cited entry from a local mirror at the pin, and write the lock. |
| `remotes.py check` | Offline. Findings: `unlocked` (cited, not in the lock), `pin-moved` (manifest and lock disagree), `not-in-force`. `--enforce` exits 1 on any finding. |
| `remotes.py refresh --to NAME=COMMIT` | Re-resolve at a new pin that descends from the old one, and report `new`, `moved`, `left-force` and `changed`. Writes the manifest and lock only with `--acknowledge`. |

Layout `luria-files` is a file-based Luria record: each scheme's `dir` and
`active` statuses come from the remote's `luria.yaml` at the pin. An entry is
`<dir>/<CODE>.md`, or the file whose frontmatter lists the code under
`formerly:`, so a temporary code cited before a promotion still resolves after
it, reported as `moved`.

Git is read only through a mirror the caller supplies (`--mirror
NUC=/path`). Nothing here fetches. The adapter lives outside the SDK, which
keeps Git out of the kernel and SDK runtime (B1).

## Measured

Against a shallow clone of dmarx/nucleation at staging `056697d3`, locking
four citations (an Open question, an Active claim, a design principle and a
case cited by its temporary code) took 0.26 s. `check --record
project-record` over this record's current state finds no citations yet.

## Not done

- **Declarations are a committed file, not native entries.** Moving them into
  the record (a scheme with standing), like checks under DEC-003, is a later
  decision.
- **No rendering.** Views and publications still show the token, not the
  foreign title at the pin.
- **Findings are printed, not native.** WS-020's exit asks for advisory native
  findings; WS-021 asks for the general citation-status machinery.
- **Only `luria-files`.** A native remote (another simple-substrate record,
  addressed by UUID and snapshot descriptor) is the experiment in
  `workflow-observability/FEDERATION.md` and is not yet joined to this.
- **The record does not cite with tokens yet.** OBSERVATION's `upstream` field
  holds free text; converting it is a filing, after this code lands.
- **Content pins only by Git blob.** A change of formatting reads as
  `changed`; that is reported, never blocked.

## Tests

`python -I experiments/remotes/test_remotes.py` (also runs under pytest):
token parsing, locking from the remote's configuration, offline check
findings, refusal of an unresolvable code, refresh across a concretization and
a retirement, refusal of a pin that does not descend from the old one, and the
CLI round trip. The `formerly:` lookup, the in-force computation and the
descent check were each sabotaged once and the tests failed.
