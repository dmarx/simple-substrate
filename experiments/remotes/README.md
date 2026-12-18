# Remote records: first slice (WS-020)

A record cites entries of another record by remote and identity, pinned to a
commit, and resolves those citations offline from a committed lock. This is
the first slice of WS-020 ("Remote records cited by identity, pinned and
resolved offline"). It addresses OBS-033's first gap: this record could cite
dmarx/nucleation only as free text. The relay of OBS-026, OBS-029 and OBS-031
(dmarx/nucleation#1121) had to cite by commit and spell a colliding label out
in words.

Remotes are registered natively, as entries in the citing record. The model
for a remote is a published native record, like this repository's own
`project-record/`, `sdk-record/` and the sensor batch records, treated as if
it lived in another repository. Upstream Luria's file layout is supported only
as migration machinery, so this record can cite nucleation while nucleation is
still file-based.

## Pieces

| Piece | What it holds |
| --- | --- |
| `REMOTE` entry (`remote-scheme.json`) | A native entry per remote: name, repository, layout, path (the record's directory there), pin, standing (Active or Retired). Actions `register-remote`, `move-remote-pin`, `retire-remote`. |
| Token | `[[SDK:<uuid>]]` cites a native remote's entry by identity. `[[NUC:QUESTION-285]]` cites a file-based remote's entry by its code. |
| `remotes.lock.json` (lock) | Per remote, the commit (and for a native remote the snapshot's generation and sha256); per cited entry, what was found at the pin. |
| `remotes.py lock` | Resolve every cited entry from a local mirror at the pin, and write the lock. |
| `remotes.py check` | Offline. Findings: `unlocked` (cited, not in the lock), `pin-moved` (the record's pin and the lock disagree), `not-in-force`. `--enforce` exits 1 on any finding. |
| `remotes.py refresh --to NAME=COMMIT` | Re-resolve at a new pin that descends from the old one. Report `new`, `moved`, `left-force`, `restood`, `relabelled` and `changed`, and print the `move-remote-pin` inputs to file. Rewrites the lock only with `--acknowledge`. |

Every command takes `--record DIR`, a published record directory. It reads the
Active `REMOTE` entries and the citing text from the record's current state
(`baseline/base.nq`), with no SDK and no database. Moving a pin is an ordinary,
reviewed filing. `check` reports `pin-moved` until the lock and the record
agree. Git is read only through a mirror the caller supplies (`--mirror
SDK=/path`). Nothing here fetches. The adapter lives outside the SDK, which
keeps Git out of the kernel and SDK runtime (B1).

## Layouts

**`luria-native`** (`layout_native.py`). At the pin, `<path>/baseline/base.json`
and `base.nq` are read from the mirror, and the snapshot must match the
descriptor's sha256. An entry is cited by its UUID. The lock holds its scheme,
label, title, status and a fingerprint covering:
- the entry's direct statements;
- its owned material references;
- their fragments' text.

A relabel at the remote is therefore reported as `relabelled`, never a broken
citation. A body revision or field change is reported as `changed`, and a
status change as `restood`.

**`luria-files`** (`layout_files.py`, migration machinery). Each scheme's
`dir` and `active` statuses come from the remote's `luria.yaml` at the pin.
An entry is `<dir>/<CODE>.md`, or the file whose frontmatter lists the code
under `formerly:`. A temporary code cited before a promotion therefore still
resolves after it, reported as `moved`. The content pin is the Git blob.

## Measured

- **`luria-native`.** Against this repository's own `sdk-record/` (generation
  9) and `project-record/` (generation 249) at main `e6c7db6`, as if remote,
  locking three citations took 0.22 s.
- **`luria-files`.** Against a shallow clone of dmarx/nucleation at staging
  `056697d3`, locking four citations took 0.26 s:
  - an Open question;
  - an Active claim;
  - a design principle;
  - a case cited by its temporary code.
- **This record.** One remote, REM-001 (TEL): this repository's own
  `telemetry-record/` (DEC-010), cited as if it lived elsewhere, pinned to
  `9a98ee1`. Seven citations, locked in `project-record/remotes.lock.json`.
  CI runs `check --enforce` against that lock and re-locks from this
  repository's history to confirm the committed lock is what the pin
  resolves to. Moving the pin is a `move-remote-pin` filing plus a
  re-locked file. dmarx/nucleation is cited as an ordinary Git repository
  for now.

## Not done

- **In force, for native remotes.** A native profile has no generic notion of
  standing, so `in_force` is recorded as unknown and no `not-in-force`
  finding is made. The status is still locked and its changes are reported.
  A remote's profile could declare its in-force statuses, and that probably
  belongs with WS-021.
- **The lock is a committed file.** It caches what was observed at the pin
  rather than declaring anything. It could become native material attached to
  the pin filing.
- **No rendering.** Views and publications still show the token, not the
  foreign title at the pin.
- **Findings are printed, not native.** WS-020's exit asks for advisory native
  findings; WS-021 asks for the general citation-status machinery.
- **Few citations use tokens yet.** Three observations cite seven telemetry
  jobs by token; every other cross-record citation is still a URL or free
  text, and `source` fields cannot be revised by any action.

## Tests

Both suites run under pytest or as scripts. The citing record is a disposable
native record built through the SDK with `remote-scheme.json`.

**`test_native.py`.** The remote is a native record published under `rec/` in
a throwaway Git repository. Covered:
- locking by identity, with the snapshot's generation and sha256;
- refresh reporting a relabel, a field change, a status change and a body
  revision, with each pin filing bringing the record and the lock back into
  agreement;
- refusal of a snapshot that does not match its descriptor;
- refusal of a label or an unknown identity.

**`test_remotes.py`.** The remote is a file-based Luria record. Covered:
- reading Active remotes, with a retired one excluded;
- token parsing from the record's state;
- locking from the remote's configuration;
- offline check findings;
- refusal of an unresolvable code;
- refresh across a concretization and a retirement;
- refusal of a pin that does not descend from the old one;
- the pin filing;
- the CLI round trip.

Each of these behaviours was broken once on purpose, and the tests failed every
time:
- the descriptor check;
- relabel reporting;
- the fingerprint's coverage of fields and of owned material;
- the `formerly:` lookup;
- the in-force computation;
- the descent check;
- the Active filter;
- the pin-filing inputs.
