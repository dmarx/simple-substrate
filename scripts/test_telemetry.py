# scripts/test_telemetry.py
"""The telemetry record (DEC-010): provider records become create-only workflow events.

Normalisation needs no native binding. Publishing does (the record's checks run
in candidate transactions), so those cases skip without it. The telemetry-record
workflow runs this file with the patched binding installed.
"""
import copy
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
sys.path.insert(0, str(ROOT))
import telemetry_collect as tc  # noqa: E402
from pyoxigraph import Store as NativeStore  # noqa: E402

HAS_NATIVE = hasattr(NativeStore, "checked_update")
REPO = "dmarx/simple-substrate"


def run(id=101, attempt=1, conclusion="success", event="pull_request", **extra):
    base = f"https://github.com/{REPO}/actions/runs/{id}"
    return {"id": id, "run_attempt": attempt, "name": "Verify things", "event": event, "head_branch": "claude/x",
            "head_sha": "a" * 40, "status": "completed", "conclusion": conclusion,
            "run_started_at": "2026-12-17T10:00:00Z", "updated_at": "2026-12-17T10:05:00Z",
            "html_url": base + (f"/attempts/{attempt}" if attempt > 1 else ""), "pull_requests": [], **extra}


def job(id=201, run_id=101, attempt=1, conclusion="success", name="build"):
    return {"id": id, "run_id": run_id, "run_attempt": attempt, "name": name, "status": "completed",
            "conclusion": conclusion, "created_at": "2026-12-17T10:00:01Z", "started_at": "2026-12-17T10:00:05Z",
            "completed_at": "2026-12-17T10:04:00Z", "head_sha": "a" * 40, "workflow_name": "Verify things",
            "head_branch": "claude/x", "html_url": f"https://github.com/{REPO}/actions/runs/{run_id}/job/{id}"}


def payload(runs=None, jobs=None):
    return {"format": 1, "repository": REPO, "runs": runs if runs is not None else [run()],
            "jobs": jobs if jobs is not None else [job()], "missing": []}


_GENESIS = None


def genesis():
    """The record as its genesis inputs bootstrap it, without any imported events (built once)."""
    global _GENESIS
    if _GENESIS is None:
        import telemetry_record
        tmp = TemporaryDirectory()
        src = Path(tmp.name)/"record"
        src.mkdir()
        for name in ("record.json", "genesis-profile.json", "seed.json", "publication.json"):
            (src/name).write_bytes((ROOT/"telemetry-record"/name).read_bytes())
        telemetry_record.bootstrap(src, Path(tmp.name)/"out")
        (Path(tmp.name)/"out"/"baseline").rename(src/"baseline")
        _GENESIS = (tmp, src)
    return _GENESIS[1]


class Normalise(unittest.TestCase):
    def test_a_run_attempt_and_its_jobs_become_events(self):
        ev = {e["event_key"]: e for e in tc.events(payload())}
        self.assertEqual(set(ev), {f"github:{REPO}:run:101:attempt:1", f"github:{REPO}:run:101:attempt:1:job:201"})
        r, j = ev[f"github:{REPO}:run:101:attempt:1"], ev[f"github:{REPO}:run:101:attempt:1:job:201"]
        self.assertEqual((r["event_kind"], j["event_kind"]), ("run-execution", "job-execution"))
        self.assertEqual(j["occurred_epoch_s"] + 235, j["completed_epoch_s"])
        self.assertEqual(j["provider_created_at"], "2026-12-17T10:00:01Z")
        self.assertEqual((j["run_id"], j["job_id"], j["run_attempt"]), ("101", "201", 1))
        self.assertNotIn("pr_number", r)

    def test_volatile_provider_fields_do_not_change_an_event(self):
        # pull_requests empties once a PR merges; updated_at moves on re-runs.
        open_pr = payload(runs=[run(pull_requests=[{"number": 7}], updated_at="2026-12-18T00:00:00Z")])
        self.assertEqual(tc.events(open_pr), tc.events(payload()))

    def test_attempts_are_distinct_events(self):
        p = payload(runs=[run(attempt=1, conclusion="failure"), run(attempt=2)],
                    jobs=[job(attempt=1, conclusion="failure"), job(id=202, attempt=2)])
        keys = {e["event_key"] for e in tc.events(p)}
        self.assertEqual(len(keys), 4)

    def test_the_digest_follows_the_provider_record(self):
        a = tc.events(payload())
        b = tc.events(payload(jobs=[job(conclusion="failure")]))
        self.assertEqual(a[0]["source_payload_sha256"], b[0]["source_payload_sha256"])  # the run is unchanged
        self.assertNotEqual(a[1]["source_payload_sha256"], b[1]["source_payload_sha256"])

    def test_an_incomplete_run_is_refused(self):
        with self.assertRaisesRegex(ValueError, "completed"):
            tc.events(payload(runs=[run(status="in_progress", conclusion=None)], jobs=[]))

    def test_a_job_without_its_run_attempt_is_refused(self):
        with self.assertRaisesRegex(ValueError, "run attempt"):
            tc.events(payload(runs=[], jobs=[job()]))

    def test_the_committed_genesis_profile_is_the_builder_output(self):
        committed = json.loads((ROOT/"telemetry-record"/"genesis-profile.json").read_text())
        self.assertEqual(committed, tc.profile())


@unittest.skipUnless(HAS_NATIVE, "requires native checked_update")
class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.record = Path(self.tmp.name)/"record"
        tc.bootstrap_copy(genesis(), self.record)

    def tearDown(self):
        self.tmp.cleanup()

    def test_events_publish_with_identities_derived_from_provider_keys(self):
        added = tc.import_payload(self.record, payload())
        self.assertEqual(len(added), 2)
        index = json.loads((self.record/"baseline"/"index.json").read_text())
        ids = set(index["identities"].values())
        want = {str(tc.identity(self.record, f"github:{REPO}:run:101:attempt:1:job:201"))}
        self.assertTrue(want <= {str(UUID(i)) for i in ids})

    def test_reimporting_the_same_payload_is_a_no_op(self):
        tc.import_payload(self.record, payload())
        before = sorted(p.name for p in (self.record/"contributions").iterdir())
        self.assertEqual(tc.import_payload(self.record, payload()), [])
        self.assertEqual(sorted(p.name for p in (self.record/"contributions").iterdir()), before)

    def test_a_conflicting_payload_is_refused(self):
        tc.import_payload(self.record, payload())
        changed = payload(jobs=[job(conclusion="failure")])
        with self.assertRaisesRegex(Exception, "conflicting"):
            tc.import_payload(self.record, changed)

    def test_new_events_append(self):
        tc.import_payload(self.record, payload())
        more = payload(runs=[run(), run(id=102)], jobs=[job(), job(id=203, run_id=102)])
        self.assertEqual(len(tc.import_payload(self.record, more)), 2)


@unittest.skipUnless(HAS_NATIVE, "requires native checked_update")
class Verify(unittest.TestCase):
    """CI's check: the record replays from its genesis inputs and from the target's state."""

    def setUp(self):
        import telemetry_record
        self.tr = telemetry_record
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.base = self.root/"base"
        tc.bootstrap_copy(genesis(), self.base)
        self.head = self.root/"head"
        tc.bootstrap_copy(self.base, self.head)
        tc.import_payload(self.head, payload())

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_new_record_with_events_replays_from_genesis(self):
        self.tr.verify(self.root/"absent", self.head, self.root/"out", "0"*40)

    def test_appended_events_replay_onto_the_target(self):
        self.tr.verify(self.base, self.head, self.root/"out", "0"*40)

    def test_an_edited_event_is_refused(self):
        archive = next((self.head/"contributions").iterdir())/"contribution.json"
        c = json.loads(archive.read_text())
        c["action"]["inputs"]["outcome"] = "failure"
        archive.write_text(json.dumps(c))
        with self.assertRaisesRegex(Exception, "differs"):
            self.tr.verify(self.base, self.head, self.root/"out", "0"*40)

    def test_genesis_inputs_cannot_change(self):
        (self.head/"seed.json").write_text((self.head/"seed.json").read_text() + " ")
        with self.assertRaisesRegex(Exception, "genesis input changed"):
            self.tr.verify(self.base, self.head, self.root/"out", "0"*40)


if __name__ == "__main__":
    unittest.main()
