# experiments/remotes/test_remotes.py
"""Remote records: register natively, cite, lock offline, check, refresh.

Runs under pytest or as `python -I experiments/remotes/test_remotes.py`.
The remote is a throwaway Git repository laid out as a file-based Luria
record. The citing record is a disposable native record built through the SDK,
with the REMOTE scheme from remote-scheme.json; the adapter reads it only from
its published state (baseline/base.nq).
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remotes  # noqa: E402
from luria_sdk import install, invoke, snapshot  # noqa: E402
from simple_substrate import Store  # noqa: E402

HERE = Path(__file__).resolve().parent
FRAGMENT = json.loads((HERE / "remote-scheme.json").read_text())
PROFILE = {"format": 1, "checks": [],
           "catalog": {"schemes": {"ITEM": {"title": "Item", "fields": {}}, **FRAGMENT["schemes"]}},
           "actions": {"add": {"operation": "create", "scheme": "ITEM", "inputs": []}, **FRAGMENT["actions"]},
           "views": {}, "templates": {}}
ACTOR = "Test fixture"

CONFIG = """\
schemes:
  QUESTION:
    dir: record/questions.d
    active: Open
  CLAIM:
    dir: record/claims.d
    active: [Active]
"""


def entry(code, title, status, formerly=()):
    lines = ["---", f"title: '{title}'", f"status: {status}"]
    if formerly:
        lines += ["formerly:"] + [f"- {c}" for c in formerly]
    return "\n".join(lines + ["---", "", f"# {code}: {title}", "", "Body."]) + "\n"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(repo, files, message):
    for path, text in files.items():
        p = repo / path
        if text is None:
            p.unlink()
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


class RemotesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "nucleation"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        self.c1 = commit(self.repo, {
            "luria.yaml": CONFIG,
            "record/questions.d/QUESTION-285.md": entry("QUESTION-285", "What turns an interaction into a measurement?", "Open"),
            "record/claims.d/CLAIM-tmpabc12.md": entry("CLAIM-tmpabc12", "A new claim", "Proposed"),
            "record/claims.d/CLAIM-342.md": entry("CLAIM-342", "Unselected evidence stops lock-in", "Active"),
        }, "first")
        self.text = ("See [[NUC:QUESTION-285]], [[NUC:CLAIM-tmpabc12]] and [[NUC:CLAIM-342]]; "
                     "not a citation: NUC:CLAIM-342 or [[OTHER:X-1]].")
        self.record = Path(self.tmp.name) / "record"
        self.db = Store(Path(self.tmp.name) / "db").__enter__()
        install(self.db, PROFILE, actor=ACTOR)
        self.nuc = self.act("register-remote", {"title": "Nucleation", "body": "The nucleation inquiry.",
                                                "name": "NUC", "repository": "https://github.com/dmarx/nucleation",
                                                "layout": "luria-files", "pin": self.c1})
        self.act("add", {"title": "Citing", "body": self.text})
        self.manifest = self.publish()

    def act(self, name, inputs):
        return str(invoke(self.db, name, inputs, actor=ACTOR, reason="fixture"))

    def publish(self):
        """Write the record's current state where the adapter reads it, and read its remotes back."""
        with self.db.read() as r:
            _, data = snapshot(r)
        (self.record / "baseline").mkdir(parents=True, exist_ok=True)
        (self.record / "baseline" / "base.nq").write_bytes(data)
        return remotes.declared(self.record)

    def tearDown(self):
        self.db.__exit__(None, None, None)
        self.tmp.cleanup()

    def mirrors(self):
        return {"NUC": self.repo}

    def test_remotes_are_read_from_native_entries(self):
        nuc = self.manifest["remotes"]["NUC"]
        self.assertEqual((nuc["entry"], nuc["commit"], nuc["layout"]), (self.nuc, self.c1, "luria-files"))
        other = self.act("register-remote", {"title": "Other", "body": "b", "name": "OTH",
                                             "repository": "https://example.invalid/oth", "layout": "luria-files",
                                             "pin": self.c1})
        self.act("retire-remote", {"entry": other})
        self.assertEqual(set(self.publish()["remotes"]), {"NUC"})

    def test_citations_are_tokens_of_declared_remotes(self):
        cited = remotes.citations(remotes.record_texts(self.record), self.manifest)
        self.assertEqual(cited, {("NUC", "QUESTION-285"), ("NUC", "CLAIM-tmpabc12"), ("NUC", "CLAIM-342")})

    def test_lock_reads_schemes_from_the_remote_at_its_pin(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        nuc = lock["NUC"]
        self.assertEqual(nuc["commit"], self.c1)
        q = nuc["entries"]["QUESTION-285"]
        self.assertEqual(q["path"], "record/questions.d/QUESTION-285.md")
        self.assertEqual(q["content"], git(self.repo, "rev-parse", f"{self.c1}:{q['path']}"))
        self.assertEqual((q["title"], q["status"], q["in_force"]),
                         ("What turns an interaction into a measurement?", "Open", True))
        self.assertFalse(nuc["entries"]["CLAIM-tmpabc12"]["in_force"])

    def test_check_is_offline_and_reports_each_kind_of_finding(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        kinds = {(f["kind"], f["code"]) for f in remotes.check(self.manifest, lock, cited)}
        self.assertEqual(kinds, {("not-in-force", "CLAIM-tmpabc12")})
        more = cited | {("NUC", "QUESTION-999")}
        kinds = {(f["kind"], f["code"]) for f in remotes.check(self.manifest, lock, more)}
        self.assertIn(("unlocked", "QUESTION-999"), kinds)
        # Moving the pin is an ordinary filing; until the lock follows, check says so.
        self.act("move-remote-pin", {"entry": self.nuc, "value": "0" * 40})
        kinds = {f["kind"] for f in remotes.check(self.publish(), lock, cited)}
        self.assertIn("pin-moved", kinds)

    def test_missing_entry_refuses_to_lock(self):
        with self.assertRaises(remotes.Unresolved):
            remotes.build_lock(self.mirrors(), self.manifest, {("NUC", "QUESTION-999")})

    def test_refresh_reports_drift_and_writes_only_when_acknowledged(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        c2 = commit(self.repo, {
            # concretized: the temporary code survives under formerly
            "record/claims.d/CLAIM-tmpabc12.md": None,
            "record/claims.d/CLAIM-2100.md": entry("CLAIM-2100", "A new claim", "Proposed", formerly=["CLAIM-tmpabc12"]),
            # retired
            "record/claims.d/CLAIM-342.md": entry("CLAIM-342", "Unselected evidence stops lock-in", "Superseded"),
        }, "second")
        report = remotes.refresh(self.mirrors(), self.manifest, lock, cited, {"NUC": c2})
        by = {r["code"]: r for r in report["changes"]}
        self.assertEqual(by["CLAIM-tmpabc12"]["kind"], "moved")
        self.assertEqual(by["CLAIM-tmpabc12"]["path"], "record/claims.d/CLAIM-2100.md")
        self.assertEqual(by["CLAIM-342"]["kind"], "left-force")
        self.assertNotIn("QUESTION-285", by)
        self.assertEqual(report["filings"], [{"action": "move-remote-pin", "inputs": {"entry": self.nuc, "value": c2}}])
        self.assertEqual(report["lock"]["NUC"]["commit"], c2)
        # Filing the pin move brings the record and the refreshed lock back into agreement.
        self.act("move-remote-pin", report["filings"][0]["inputs"])
        self.assertEqual(remotes.check(self.publish(), report["lock"], cited),
                         [{"kind": "not-in-force", "remote": "NUC", "code": "CLAIM-342",
                           "detail": "Superseded: Unselected evidence stops lock-in"},
                          {"kind": "not-in-force", "remote": "NUC", "code": "CLAIM-tmpabc12",
                           "detail": "Proposed: A new claim"}])

    def test_refresh_refuses_a_pin_that_is_not_a_descendant(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        git(self.repo, "checkout", "-q", "--orphan", "other")
        other = commit(self.repo, {"luria.yaml": CONFIG}, "unrelated")
        with self.assertRaises(remotes.Unresolved):
            remotes.refresh(self.mirrors(), self.manifest, lock, cited, {"NUC": other})

    def test_cli_round_trip(self):
        work = Path(self.tmp.name)
        args = ["--record", str(self.record), "--lock", str(work / "remotes.lock.json")]
        self.assertEqual(remotes.main(["lock", *args, "--mirror", f"NUC={self.repo}"]), 0)
        self.assertTrue((work / "remotes.lock.json").exists())
        self.assertEqual(remotes.main(["check", *args]), 0)
        (work / "material.md").write_text("[[NUC:QUESTION-999]]")
        more = [*args, "--text", str(work / "material.md")]
        self.assertEqual(remotes.main(["check", *more]), 0)
        self.assertEqual(remotes.main(["check", *more, "--enforce"]), 1)


if __name__ == "__main__":
    unittest.main()
