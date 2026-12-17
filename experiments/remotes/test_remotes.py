# experiments/remotes/test_remotes.py
"""Remote records: declare, cite, lock offline, check, refresh with acknowledgement.

Runs under pytest or as `python -I experiments/remotes/test_remotes.py`.
The remote is a throwaway Git repository laid out as a file-based Luria record.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remotes  # noqa: E402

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
        self.manifest = {"remotes": {"NUC": {"repository": "https://github.com/dmarx/nucleation",
                                             "layout": "luria-files", "commit": self.c1}}}
        self.text = ("See [[NUC:QUESTION-285]], [[NUC:CLAIM-tmpabc12]] and [[NUC:CLAIM-342]]; "
                     "not a citation: NUC:CLAIM-342 or [[OTHER:X-1]].")

    def tearDown(self):
        self.tmp.cleanup()

    def mirrors(self):
        return {"NUC": self.repo}

    def test_citations_are_tokens_of_declared_remotes(self):
        cited = remotes.citations([self.text], self.manifest)
        self.assertEqual(cited, {("NUC", "QUESTION-285"), ("NUC", "CLAIM-tmpabc12"), ("NUC", "CLAIM-342")})

    def test_lock_reads_schemes_from_the_remote_at_its_pin(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        nuc = lock["NUC"]
        self.assertEqual(nuc["commit"], self.c1)
        q = nuc["entries"]["QUESTION-285"]
        self.assertEqual(q["path"], "record/questions.d/QUESTION-285.md")
        self.assertEqual(q["blob"], git(self.repo, "rev-parse", f"{self.c1}:{q['path']}"))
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
        moved = json.loads(json.dumps(self.manifest))
        moved["remotes"]["NUC"]["commit"] = "0" * 40
        kinds = {f["kind"] for f in remotes.check(moved, lock, cited)}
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
        self.assertEqual(report["manifest"]["remotes"]["NUC"]["commit"], c2)
        self.assertEqual(report["lock"]["NUC"]["commit"], c2)
        self.assertIsNone(report.get("written"))

    def test_refresh_refuses_a_pin_that_is_not_a_descendant(self):
        cited = remotes.citations([self.text], self.manifest)
        lock = remotes.build_lock(self.mirrors(), self.manifest, cited)
        git(self.repo, "checkout", "-q", "--orphan", "other")
        other = commit(self.repo, {"luria.yaml": CONFIG}, "unrelated")
        with self.assertRaises(remotes.Unresolved):
            remotes.refresh(self.mirrors(), self.manifest, lock, cited, {"NUC": other})

    def test_cli_round_trip(self):
        work = Path(self.tmp.name)
        (work / "remotes.json").write_text(json.dumps(self.manifest))
        (work / "material.md").write_text(self.text)
        args = ["--manifest", str(work / "remotes.json"), "--lock", str(work / "remotes.lock.json"),
                "--text", str(work / "material.md")]
        self.assertEqual(remotes.main(["lock", *args, "--mirror", f"NUC={self.repo}"]), 0)
        self.assertTrue((work / "remotes.lock.json").exists())
        self.assertEqual(remotes.main(["check", *args]), 0)
        (work / "material.md").write_text(self.text + " [[NUC:QUESTION-999]]")
        self.assertEqual(remotes.main(["check", *args]), 0)
        self.assertEqual(remotes.main(["check", *args, "--enforce"]), 1)


if __name__ == "__main__":
    unittest.main()
