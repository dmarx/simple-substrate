# scripts/telemetry_collect.py
"""Manual collector for the telemetry record (DEC-010).

GitHub Actions run attempts and their jobs become create-only WORKFLOW_EVENT
entries in telemetry-record/, a record governed separately from the project
record. Identities derive from the provider key (run, attempt, job), so an
identical re-import is a no-op and a differing provider record for an
imported key is refused, never overwritten.

    fetch:  python scripts/telemetry_collect.py fetch --repository OWNER/REPO --run ID [--run ID ...] --output payload.json
    import: python scripts/telemetry_collect.py import --record telemetry-record --payload payload.json

fetch reads the Actions REST API through `gh api`; import needs the patched
native binding (the record's checks run in candidate transactions).
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luria_sdk import contribution
from luria_sdk.runtime import PREFIX, canonical, digest, field, validate_profile
from luria_sdk.concurrent import first_identity
from publish_record import read, write, require

SCHEME = "WORKFLOW_EVENT"
ACTION = "record-workflow-event"
ACTOR = "Telemetry collector (manual run, DEC-010)"
# Provider fields kept as provenance. Volatile fields are left out so a later
# re-fetch of a completed attempt reproduces the same digest: updated_at, API
# links, and pull_requests, which the provider empties once a PR merges (so no
# PR number is recorded; head_branch is the stable association).
RUN_FIELDS = ("id", "run_attempt", "name", "path", "event", "head_branch", "head_sha", "status",
              "conclusion", "created_at", "run_started_at", "html_url")
JOB_FIELDS = ("id", "run_id", "run_attempt", "name", "workflow_name", "head_branch", "head_sha",
              "status", "conclusion", "created_at", "started_at", "completed_at", "html_url")
STEP_FIELDS = ("number", "name", "status", "conclusion", "started_at", "completed_at")


# --- profile -----------------------------------------------------------------

def text(required=False, blurb=None):
    spec = {"kind": "text", "many": False, "required": required}
    if blurb:
        spec["blurb"] = blurb
    return spec


def integer(required=False):
    return {"kind": "integer", "many": False, "required": required, "min": 0, "max": None}


def vocabulary(terms, required=True):
    return {"kind": "vocabulary", "many": False, "required": required, "closed": True,
            "terms": {t: {} for t in terms}}


def _checks():
    p = PREFIX
    f = "<urn:luria:surface:v1:field/"
    return [
        {"name": "missing-code", "expect": "empty",
         "query": p + "SELECT ?id WHERE { ?id sf:scheme ?scheme . FILTER NOT EXISTS { ?id " + f + "code> ?code } }"},
        {"name": "duplicate-code", "expect": "empty",
         "query": p + "SELECT ?code WHERE { ?a sf:scheme ?sa ; " + f + "code> ?code . ?b sf:scheme ?sb ; "
                  + f + "code> ?code . FILTER(?a != ?b) }"},
        {"name": "missing-body", "expect": "empty",
         "query": p + "SELECT ?id WHERE { ?id sf:scheme ?scheme ; " + f + "code> ?code . FILTER NOT EXISTS { "
                  "?r a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } }"},
        {"name": "ambiguous-body", "expect": "empty",
         "query": p + "SELECT ?id WHERE { ?id sf:scheme ?scheme ; " + f + "code> ?code . ?r a ss:MaterialReference ; "
                  "ss:owner ?id ; ss:role sf:body . ?s a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . "
                  "FILTER(?r != ?s) }"},
        {"name": "duplicate-event-key", "expect": "empty",
         "query": p + "SELECT ?key WHERE { ?a sf:scheme ?sa ; " + f + "event_key> ?key . ?b sf:scheme ?sb ; "
                  + f + "event_key> ?key . FILTER(?a != ?b) }"},
    ]


def profile():
    """The telemetry record's genesis grammar: one create-only scheme, no lifecycle."""
    fields = {
        "code": text(),
        "status": vocabulary(["Recorded"]),
        "event_kind": vocabulary(["run-execution", "job-execution"]),
        "event_key": text(True, "Provider-scoped occurrence key: repository, run, attempt and, for jobs, job."),
        "workflow": text(True, "Workflow name as the provider reported it."),
        "trigger": text(True, "Provider event that started the run (pull_request, push, ...)."),
        "branch": text(False, "Head branch as the provider reported it."),
        "head_sha": text(True),
        "run_id": text(True),
        "run_attempt": integer(True),
        "job_id": text(),
        "job_name": text(),
        "outcome": text(False, "Provider conclusion (success, failure, cancelled, skipped, ...)."),
        "occurred_at": text(True, "Provider-reported UTC start of the run attempt or job; not native commit time."),
        "occurred_epoch_s": integer(True),
        "completed_at": text(False, "Provider-reported UTC job completion. Runs carry none: the provider has no stable run end."),
        "completed_epoch_s": integer(),
        "provider_created_at": text(False, "Provider record creation, not necessarily enqueue time."),
        "provider_created_epoch_s": integer(),
        "time_basis": vocabulary(["provider-reported"]),
        "source_url": text(True, "Provider record URL; not a claim of authentication by the substrate."),
        "source_payload_sha256": text(True, "Digest of the imported inputs and the selected provider record."),
    }
    inputs = [n for n in fields if n not in {"code", "status", "time_basis"}]
    p = {"format": 1,
         "catalog": {"schemes": {SCHEME: {"title": "Workflow event", "fields": fields}}, "views": {}},
         "actions": {ACTION: {"operation": "create", "scheme": SCHEME, "label": "Record workflow event",
                              "inputs": inputs, "required": [n for n in inputs if fields[n]["required"]],
                              "fixed": {"status": "Recorded", "time_basis": "provider-reported"},
                              "allocate_label": {"field": "code", "prefix": "EVT-", "width": 5}}},
         "views": {}, "templates": {}, "checks": _checks()}
    validate_profile(p)
    return p


# --- normalisation -----------------------------------------------------------

def epoch(value):
    if not isinstance(value, str):
        raise ValueError("expected a provider UTC timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None or dt.utcoffset().total_seconds() != 0 or dt.microsecond \
            or dt.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise ValueError("expected canonical UTC seconds: " + value)
    return int(dt.timestamp())


def select_run(raw):
    return {k: raw.get(k) for k in RUN_FIELDS}


def select_job(raw):
    job = {k: raw.get(k) for k in JOB_FIELDS}
    job["steps"] = [{k: s.get(k) for k in STEP_FIELDS} for s in raw.get("steps") or []]
    return job


def _finish(values, raw, title):
    for stamp, numeric in (("occurred_at", "occurred_epoch_s"), ("completed_at", "completed_epoch_s"),
                           ("provider_created_at", "provider_created_epoch_s")):
        if values.get(stamp) is not None:
            values[numeric] = epoch(values[stamp])
        else:
            values.pop(stamp, None)
    if values.get("completed_epoch_s", values["occurred_epoch_s"]) < values["occurred_epoch_s"]:
        raise ValueError("execution ends before it starts: " + values["event_key"])
    values = {k: v for k, v in values.items() if v is not None}
    values["source_payload_sha256"] = digest({"inputs": values, "provider_record": raw})
    lines = [f"- {k}: {values[k]}" for k in ("event_kind", "workflow", "trigger", "branch", "head_sha",
                                               "outcome", "occurred_at", "completed_at", "source_url") if k in values]
    values["title"] = title
    values["body"] = ("Provider-reported workflow execution; timestamps are the provider's, not native commit time.\n\n"
                      + "\n".join(lines) + "\n\nSelected provider record:\n\n" + canonical(raw) + "\n")
    return values


def events(payload):
    """Normalise a collector payload into action inputs, ordered by provider start then key."""
    require(payload.get("format") == 1, "unknown payload format")
    repo = payload["repository"]
    runs, result = {}, []
    for raw in payload["runs"]:
        run = select_run(raw)
        if run["status"] != "completed":
            raise ValueError(f"run {run['id']} attempt {run['run_attempt']} is not completed")
        attempt = (run["id"], run["run_attempt"])
        require(attempt not in runs, "duplicate run attempt")
        key = f"github:{repo}:run:{run['id']}:attempt:{run['run_attempt']}"
        common = {"workflow": run["name"], "trigger": run["event"], "branch": run["head_branch"],
                  "head_sha": run["head_sha"], "run_id": str(run["id"]),
                  "run_attempt": run["run_attempt"]}
        runs[attempt] = (key, common)
        result.append(_finish({"event_kind": "run-execution", "event_key": key, **common,
                               "outcome": run["conclusion"], "occurred_at": run["run_started_at"],
                               "provider_created_at": run["created_at"], "source_url": run["html_url"]},
                              run, f"Run {run['id']} attempt {run['run_attempt']}: {run['name']} ({run['conclusion']})"))
    for raw in payload["jobs"]:
        job = select_job(raw)
        if job["status"] != "completed":
            raise ValueError(f"job {job['id']} is not completed")
        parent = runs.get((job["run_id"], job["run_attempt"]))
        if parent is None:
            raise ValueError(f"job {job['id']} has no run attempt {job['run_id']}/{job['run_attempt']} in the payload")
        key, common = parent
        result.append(_finish({"event_kind": "job-execution", "event_key": f"{key}:job:{job['id']}", **common,
                               "job_id": str(job["id"]), "job_name": job["name"], "outcome": job["conclusion"],
                               "occurred_at": job["started_at"], "completed_at": job["completed_at"],
                               "provider_created_at": job["created_at"], "source_url": job["html_url"]},
                              job, f"Job {job['name']} (run {job['run_id']} attempt {job['run_attempt']}): {job['conclusion']}"))
    require(len({e["event_key"] for e in result}) == len(result), "duplicate event key")
    return sorted(result, key=lambda e: (e["occurred_epoch_s"], e["event_key"]))


# --- record ------------------------------------------------------------------

def identity(record, key):
    """The entity a provider key becomes: first allocation of its derived contribution."""
    return first_identity(contribution_id(record, key))


def contribution_id(record, key):
    return uuid5(UUID(read(Path(record)/"record.json")["id"]), "event/" + key)


def bootstrap_copy(src, dest):
    """Copy a record's committed inputs, baseline and archive (for tests and dry runs)."""
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__"))


def import_payload(record, payload):
    """Publish the payload's new events into record (in place); return their event keys.

    An event whose key is already recorded with the same digest is skipped; with
    a different digest the whole import is refused and nothing is written.
    """
    from chain import Chain
    from simple_substrate import Missing
    from pyoxigraph import Literal
    record = Path(record)
    config = read(record/"publication.json")
    rows = events(payload)
    added = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with Chain(record/"baseline", config) as chain:
            with chain.store.read() as r:
                for row in rows:
                    eid = identity(record, row["event_key"])
                    try:
                        r.entity(eid)
                    except Missing:
                        require(r.find_commit(contribution_id(record, row["event_key"])) is None,
                                "event commit exists without its identity")
                        added.append(row)
                        continue
                    if r.values(eid, field("source_payload_sha256")) != frozenset([Literal(row["source_payload_sha256"])]):
                        raise ValueError("conflicting provider record for imported event " + row["event_key"])
            if not added:
                return []
            for n, row in enumerate(added):
                inputs = {k: v for k, v in row.items()}
                c = contribution(chain.desc, actor=ACTOR, reason="Import " + row["event_key"], action=ACTION,
                                 inputs=inputs, id=contribution_id(record, row["event_key"]))
                draft = root/f"{n:05d}.json"
                write(draft, c)
                chain.step(draft, root/"contributions")
            chain.write_baseline(root/"baseline")
        shutil.rmtree(record/"baseline")
        shutil.copytree(root/"baseline", record/"baseline")
        shutil.copytree(root/"contributions", record/"contributions", dirs_exist_ok=True)
    return [row["event_key"] for row in added]


# --- provider ----------------------------------------------------------------

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode:
        if "Not Found" in r.stderr or "HTTP 404" in r.stderr:
            return None
        raise RuntimeError(f"gh api {path} failed: {r.stderr.strip()}")
    return json.loads(r.stdout)


def jobs_of(repo, run, attempt):
    jobs, page = [], 1
    while True:
        batch = gh(f"repos/{repo}/actions/runs/{run}/attempts/{attempt}/jobs?filter=all&per_page=100&page={page}")
        jobs += batch["jobs"]
        if len(batch["jobs"]) < 100:
            return jobs
        page += 1


def fetch(repo, run_ids):
    """Every attempt of each run and its jobs; runs the provider does not know are listed as missing."""
    runs, jobs, missing = [], [], []
    for run in run_ids:
        latest = gh(f"repos/{repo}/actions/runs/{run}")
        if latest is None:
            missing.append(str(run))
            continue
        for attempt in range(1, latest["run_attempt"] + 1):
            raw = gh(f"repos/{repo}/actions/runs/{run}/attempts/{attempt}")
            if raw is None:
                missing.append(f"{run}/attempts/{attempt}")
                continue
            runs.append(select_run(raw))
            jobs += [select_job(j) for j in jobs_of(repo, run, attempt)]
    return {"format": 1, "repository": repo, "runs": runs, "jobs": jobs, "missing": missing}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--repository", required=True)
    f.add_argument("--run", action="append", required=True)
    f.add_argument("--output", type=Path, required=True)
    i = sub.add_parser("import")
    i.add_argument("--record", type=Path, required=True)
    i.add_argument("--payload", type=Path, required=True)
    sub.add_parser("profile")
    a = p.parse_args()
    if a.command == "fetch":
        payload = fetch(a.repository, a.run)
        write(a.output, payload)
        print(json.dumps({"runs": len(payload["runs"]), "jobs": len(payload["jobs"]), "missing": payload["missing"]}))
    elif a.command == "import":
        added = import_payload(a.record.resolve(), read(a.payload))
        print(json.dumps({"imported": len(added)}))
    else:
        print(canonical(profile()))


if __name__ == "__main__":
    main()
