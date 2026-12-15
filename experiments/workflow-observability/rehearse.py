"""Import recorded GitHub events on a disposable replica and query cadence."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ontology import ACTION, SCHEME, VIEW, extend
from queries import EVENTS, CADENCE, scoped
from luria_sdk import contribution, review, apply, restore, snapshot, load, preview
from luria_sdk.runtime import canonical, digest, field, plan_action, stage_action, checks
from simple_substrate import Store, Conflict, Missing
from pyoxigraph import Literal

HERE = Path(__file__).resolve().parent
RECORD = HERE.parents[1] / "project-record"
ACTOR = "Project workflow telemetry importer (disposable replica)"


def epoch(value):
    if not isinstance(value, str):
        raise ValueError("expected source UTC timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset().total_seconds() != 0 or dt.microsecond or dt.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise ValueError("fixture expects canonical UTC seconds")
    return int(dt.timestamp())


def events(fixture):
    if fixture["format"] != 1:
        raise ValueError("unknown fixture")
    repo = fixture["repository"]
    correlation = fixture["correlation"]
    prs = {p["number"]: p for p in fixture["prs"]}
    if len(prs) != len(fixture["prs"]):
        raise ValueError("duplicate PR record")
    result = []

    def add(kind, key, pr, phase, start, source, head, title, raw, **extra):
        values = {"event_kind": kind, "event_key": key, "correlation": correlation,
                  "pr_number": pr, "phase": phase, "occurred_at": start,
                  "occurred_epoch_s": epoch(start), "source_url": source,
                  "head_sha": head, "title": title, **extra}
        for key, numeric in (("completed_at", "completed_epoch_s"),
                             ("provider_created_at", "provider_created_epoch_s"),
                             ("observed_at", "observed_epoch_s")):
            if key in values:
                values[numeric] = epoch(values[key])
        if values.get("completed_epoch_s", values["occurred_epoch_s"]) < values["occurred_epoch_s"]:
            raise ValueError("execution ends before start")
        if values.get("provider_created_epoch_s", values["occurred_epoch_s"]) > values["occurred_epoch_s"]:
            raise ValueError("provider creation after start")
        values["source_payload_sha256"] = digest({"inputs": values, "provider_record": raw})
        values["body"] = ("## " + title + "\n\n" + "Provider occurrence: " + start + "\n"
                          + ("Completion: " + values["completed_at"] + "\n" if "completed_at" in values else "")
                          + "Source: " + source + "\n\n"
                          + "Provider record (normalized):\n" + canonical(raw))
        result.append(values)

    for pr, p in prs.items():
        for kind, stamp, head in (("pr-opened", p["created_at"], p["head_sha"]),
                                  ("pr-merged", p["merged_at"], p["merge_sha"])):
            add(kind, f"github:{repo}:pr:{pr}:{kind}", pr, "pr", stamp,
                p["source_url"], head, f"PR #{pr} {kind}", p)
    for j in fixture["jobs"]:
        pr, phase, attempt = j["pr"], j["phase"], j["attempt"]
        if j["head_sha"] != prs[pr]["head_sha" if phase == "pr" else "merge_sha"]:
            raise ValueError("job head does not match PR phase")
        key = f"github:{repo}:run:{j['run_id']}:attempt:{attempt}:job:{j['job_id']}"
        common = {"run_id": str(j["run_id"]), "job_id": str(j["job_id"]),
                  "run_attempt": attempt}
        raw = {k: v for k, v in j.items() if k != "steps"}
        add("job-execution", key, pr, phase, j["started_at"], j["source_url"],
            j["head_sha"], f"PR #{pr} {phase} publication job (attempt {attempt})", raw,
            completed_at=j["completed_at"], provider_created_at=j["created_at"],
            outcome=j["conclusion"], **common)
        for s in j["steps"]:
            add("step-execution", key + f":step:{s['number']}", pr, phase,
                s["started_at"], j["source_url"], j["head_sha"],
                f"PR #{pr} {phase}: {s['name']}", {"job": raw, "step": s},
                completed_at=s["completed_at"], outcome=s["conclusion"],
                step_number=s["number"], step_name=s["name"], **common)
    if len({v["event_key"] for v in result}) != len(result):
        raise ValueError("duplicate event key")
    return sorted(result, key=lambda v: (v["occurred_epoch_s"], v["event_key"]))


def import_events(db, rows):
    """Trusted local ingestion, not an authoritative integration API.

    Stable source-derived commit/entity IDs. An exact retry is a no-op;
    divergent content for the same occurrence is a conflict, not overwrite.
    Existing SDK action planning and native checks remain in use.
    """
    imported = 0
    for row in rows:
        commit = uuid5(NAMESPACE_URL, "workflow-event/commit/" + row["event_key"])
        identity = uuid5(commit, "surface-operation/1")
        with db.read() as r:
            # Selective migration preserves the event UUID but does not
            # copy the original commit into the destination's history.
            try:
                r.entity(identity)
            except Missing:
                if r.find_commit(commit) is not None:
                    raise Conflict("event commit exists without its identity")
            else:
                if (r.values(identity, field("event_key")) != frozenset([Literal(row["event_key"])])
                    or r.values(identity, field("source_payload_sha256")) != frozenset([Literal(row["source_payload_sha256"])])):
                    raise Conflict("event key already imported with different payload")
                continue
            p = load(r)
            generation = r.generation
            plan = plan_action(r, p, ACTION, row)
        counter = 0
        def allocate():
            nonlocal counter
            counter += 1
            return uuid5(commit, "surface-operation/" + str(counter))
        with db.transaction(id=commit, actor=ACTOR, message="Record " + row["event_key"],
                            expected_generation=generation) as tx:
            actual = stage_action(tx, p, plan, ACTOR, allocate)
            assert actual == identity
            checks(tx, p)
        imported += 1
    return imported


def report(view, correlation):
    def value(row, key):
        return None if row[key] is None else row[key].value
    raw = view.query(scoped(EVENTS, correlation))
    if len({value(row, "key") for row in raw}) != len(raw):
        raise Conflict("duplicate workflow occurrence")
    counts = Counter(value(row, "kind") for row in raw)
    steps = Counter()
    jobs = []
    for row in raw:
        kind = value(row, "kind")
        if kind not in ("job-execution", "step-execution"):
            continue
        elapsed = int(value(row, "end")) - int(value(row, "start"))
        if elapsed < 0:
            raise Conflict("negative execution duration")
        if kind == "step-execution" and value(row, "phase") == "pr":
            steps[value(row, "name")] += elapsed
        if kind == "job-execution":
            jobs.append({"pr": int(value(row, "pr")), "phase": value(row, "phase"),
                         "run_id": value(row, "run"), "job_id": value(row, "job"),
                         "attempt": int(value(row, "attempt")), "execution_s": elapsed,
                         "provider_created_to_start_s": int(value(row, "start")) - int(value(row, "created"))})
    cadence = []
    seen = set()
    for row in view.query(scoped(CADENCE, correlation)):
        pr = int(row["pr"].value)
        if pr in seen:
            raise Conflict("ambiguous successful attempt; select attempts explicitly")
        seen.add(pr)
        o, v, m, a = [int(row[k].value) for k in ("opened", "verified", "merged", "authoritative")]
        if not o <= v <= m <= a:
            raise Conflict("unexpected publication ordering")
        cadence.append({"pr": pr, "opened_epoch_s": o, "verified_epoch_s": v,
                        "merged_epoch_s": m, "authoritative_epoch_s": a,
                        "premerge_s": v-o, "verified_to_merge_s": m-v,
                        "postmerge_s": a-m, "pr_run": row["pr_run"].value,
                        "main_run": row["main_run"].value})
    if len(cadence) != counts["pr-opened"] or len(cadence) != counts["pr-merged"]:
        raise Conflict("missing cadence endpoint")
    # This sample is explicitly a serialized episode; parallel PRs cannot
    # be added this way without double-counting wall-clock time.
    gaps = [b["opened_epoch_s"] - a["authoritative_epoch_s"] for a,b in zip(cadence,cadence[1:])]
    if any(gap < 0 for gap in gaps):
        raise Conflict("overlapping publication cycles need interval-union analysis")
    totals = {k: sum(p[k] for p in cadence) for k in ("premerge_s", "verified_to_merge_s", "postmerge_s")}
    totals["review_to_next_pr_s"] = sum(gaps)
    totals["elapsed_s"] = cadence[-1]["authoritative_epoch_s"] - cadence[0]["opened_epoch_s"]
    assert sum(v for k,v in totals.items() if k != "elapsed_s") == totals["elapsed_s"]
    return {"correlation": correlation, "counts": dict(counts), "cadence": cadence,
            "handoff_gaps_s": gaps, "totals": totals, "jobs": jobs,
            "pr_step_execution_s": dict(steps),
            "limitations": "Publication job completion, not all-check merge eligibility. Pages and chat excluded. Gaps are unattributed. Provider UTC seconds; collector observation time unknown. One successful attempt per PR phase."}


def rehearse(root, record, fixture, output):
    base = json.loads((record/"baseline/base.json").read_text())
    data = (record/"baseline/base.nq").read_bytes()
    rows = events(fixture)
    restore(root/"db", base, data, trusted_sha256=base["sha256"])
    with Store(root/"db") as db:
        with db.read() as r:
            old = load(r)
        new = extend(old)
        c = contribution(base, actor=ACTOR, reason="Install project-local workflow ontology",
                         profile=new, id=uuid5(NAMESPACE_URL, "workflow-ontology/" + base["sha256"] + "/" + digest(new)))
        reviewed = review(db, c)
        assert reviewed["eligible"] and reviewed["amendment"]["added_schemes"] == [SCHEME]
        assert not reviewed["amendment"]["added_fields"]
        assert old["checks"] == new["checks"]
        apply(db, c, reviewed)
        assert import_events(db, rows) == len(rows)
        with db.read() as r:
            state = snapshot(r)
            result = report(r, fixture["correlation"])
            timeline = preview(r, VIEW, {"role": "reader"})
            assert len(timeline["entries"]) == len(rows)
        assert import_events(db, rows) == 0
        # A changed source payload is not an update to an existing event.
        bad = {**rows[0], "source_payload_sha256": "0"*64}
        try:
            import_events(db, [bad])
        except Conflict:
            pass
        else:
            raise AssertionError("divergent event accepted")
        with db.read() as r:
            assert snapshot(r) == state
        with db.read(at=base["generation"]) as r:
            assert load(r) == old
        if fixture["correlation"] == "live-opted-in-create-reconciliation-g24-g26":
            assert result["counts"] == {"pr-opened": 3, "pr-merged": 3, "job-execution": 6, "step-execution": 86}
            assert result["totals"] == {"premerge_s": 538, "verified_to_merge_s": 340,
                                        "postmerge_s": 70, "review_to_next_pr_s": 662, "elapsed_s": 1610}
            assert result["pr_step_execution_s"]["Verify publication or generate candidate"] == 15
        output.mkdir(parents=True, exist_ok=True)
        for name, obj in (("report.json", result), ("candidate-profile.json", new),
                          ("profile-review.json", reviewed), ("base.json", state[0])):
            (output/name).write_text(json.dumps(obj, indent=2, sort_keys=True)+"\n", encoding="utf-8")
        (output/"base.nq").write_bytes(state[1])
        (output/"timeline.md").write_text(timeline["text"], encoding="utf-8")
        print("WORKFLOW_OBSERVABILITY_OK " + json.dumps(result["totals"], sort_keys=True), flush=True)
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path, default=RECORD)
    p.add_argument("--fixture", type=Path, default=HERE/"github-sample.json")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    with TemporaryDirectory() as tmp:
        rehearse(Path(tmp), args.record.resolve(), json.loads(args.fixture.read_text()), args.output.resolve())


if __name__ == "__main__":
    main()
