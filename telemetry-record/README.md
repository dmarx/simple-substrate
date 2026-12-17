# Workflow telemetry — independent record

Provider-reported GitHub Actions executions of `dmarx/simple-substrate`,
kept as native `WORKFLOW_EVENT` entries (DEC-010). Record identity:
`e55113c1-fbec-5ce6-84f1-3c8447013969`. Its grammar, history and
publication chain are independent of `project-record/`: an event here
carries no standing there, and the project record cites it as a pinned
remote rather than sharing entries with it.

Start with [baseline/index.json](baseline/index.json). The authoritative
published snapshot is `baseline/base.nq` with `base.json`;
`genesis-profile.json`, `seed.json` and `record.json` are the replayable
bootstrap (`scripts/telemetry_record.py`).

## What an event is

One entry per run attempt (`run-execution`) and per job of that attempt
(`job-execution`). The event key names the provider occurrence,
`github:OWNER/REPO:run:RUN:attempt:N[:job:JOB]`, and the entry's identity
derives from it, so:

- importing the same provider record again adds nothing;
- a differing provider record for an imported key is refused, never
  overwritten;
- a re-run is a new attempt, so a new event.

Timestamps are the provider's (`time_basis: provider-reported`), not native
commit time. Runs carry a start but no end: the provider has no stable run
completion, so durations come from jobs. The body keeps the selected
provider record, and `source_payload_sha256` digests it with the imported
inputs. Fields that change after the fact are not kept: `updated_at`, API
links, and `pull_requests`, which GitHub empties once a pull request
merges. No pull-request number is recorded; `branch` is the stable
association.

## Collecting

The collector is run by hand for now. Fetching needs `gh` with read access
to Actions; importing needs the patched native binding.

    python scripts/telemetry_collect.py fetch --repository dmarx/simple-substrate --run RUN_ID [--run RUN_ID ...] --output /tmp/payload.json
    python scripts/telemetry_collect.py import --record telemetry-record --payload /tmp/payload.json

Commit the changed `baseline/` and the new `contributions/`. The telemetry
record workflow replays every new event from the target branch's record and
refuses anything else. Only completed runs are accepted; runs the provider
does not know are listed under `missing` in the payload and not imported.

The first import is the 28 runs of this repository cited by the project
record at generation 280 (61 events). A run cited there that belongs to
another repository (`dmarx/luria-substrate`) is out of this record's scope.
