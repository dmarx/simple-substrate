# experiments/remotes/test_native.py
"""Native remotes: a published native record in another repository, cited by identity.

The remote is a throwaway Git repository holding a native record published the
way this repository publishes its own (`<path>/baseline/base.json` and
`base.nq`), built through the SDK. The citing record registers it as a
`luria-native` REMOTE entry. Runs under pytest or as a script.
"""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remotes  # noqa: E402
from test_remotes import ACTOR, PROFILE, commit, git  # noqa: E402
from luria_sdk import install, invoke, snapshot  # noqa: E402
from luria_sdk.runtime import PREFIX, uid  # noqa: E402
from simple_substrate import Store  # noqa: E402

REMOTE_PROFILE = {"format": 1, "checks": [],
    "catalog": {"schemes": {"NOTE": {"title": "Note", "fields": {
        "code": {"kind": "text", "many": False},
        "status": {"kind": "vocabulary", "many": False, "closed": True, "terms": {"Open": {}, "Closed": {}}},
        "topic": {"kind": "text", "many": False}}}}},
    "actions": {
        "add-note": {"operation": "create", "scheme": "NOTE", "fixed": {"status": "Open"}, "inputs": ["topic"],
                     "allocate_label": {"field": "code", "prefix": "NOTE-", "width": 3}},
        "relabel-note": {"operation": "set-field", "scheme": "NOTE", "field": "code"},
        "set-topic": {"operation": "set-field", "scheme": "NOTE", "field": "topic"},
        "revise-note": {"operation": "revise-body", "scheme": "NOTE"},
        "close-note": {"operation": "set-field", "scheme": "NOTE", "field": "status", "from": ["Open"], "to": "Closed"}},
    "views": {}, "templates": {}}


def act(db, name, inputs):
    return str(invoke(db, name, inputs, actor=ACTOR, reason="fixture"))


def publish(db, directory):
    with db.read() as r:
        descriptor, data = snapshot(r)
    base = Path(directory) / "baseline"
    base.mkdir(parents=True, exist_ok=True)
    (base / "base.nq").write_bytes(data)
    (base / "base.json").write_text(json.dumps(descriptor))
    return descriptor


class NativeRemoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        # The remote: a native record published under rec/ in its own repository.
        self.repo = root / "remote"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        self.rdb = Store(root / "remote-db").__enter__()
        install(self.rdb, REMOTE_PROFILE, actor=ACTOR)
        self.note = act(self.rdb, "add-note", {"title": "Pins are explicit", "body": "Never the newest.", "topic": "pins"})
        self.c1 = self.publish_remote("first")
        # The citing record.
        self.record = root / "record"
        self.db = Store(root / "db").__enter__()
        install(self.db, PROFILE, actor=ACTOR)
        self.remote = act(self.db, "register-remote", {"title": "Remote journal", "body": "b", "name": "SDK",
                                                       "repository": "https://example.invalid/remote", "path": "rec",
                                                       "layout": "luria-native", "pin": self.c1})
        act(self.db, "add", {"title": "Citing", "body": f"As [[SDK:{self.note}]] says."})
        self.manifest = self.publish_citing()
        self.cited = remotes.citations(remotes.record_texts(self.record), self.manifest)

    def tearDown(self):
        self.rdb.__exit__(None, None, None)
        self.db.__exit__(None, None, None)
        self.tmp.cleanup()

    def publish_remote(self, message):
        self.descriptor = publish(self.rdb, self.repo / "rec")
        return commit(self.repo, {}, message)

    def publish_citing(self):
        publish(self.db, self.record)
        return remotes.declared(self.record)

    def lock(self):
        return remotes.build_lock({"SDK": self.repo}, self.manifest, self.cited)

    def test_lock_pins_the_snapshot_and_resolves_by_identity(self):
        self.assertEqual(self.cited, {("SDK", self.note)})
        held = self.lock()["SDK"]
        self.assertEqual((held["commit"], held["generation"], held["sha256"]),
                         (self.c1, self.descriptor["generation"], self.descriptor["sha256"]))
        e = held["entries"][self.note]
        self.assertEqual((e["scheme"], e["label"], e["title"], e["status"], e["in_force"]),
                         ("NOTE", "NOTE-001", "Pins are explicit", "Open", None))
        self.assertEqual(remotes.check(self.manifest, {"SDK": held}, self.cited), [])

    def test_refresh_reports_relabel_standing_and_content(self):
        lock = self.lock()
        act(self.rdb, "relabel-note", {"entry": self.note, "value": "NOTE-100"})
        c2 = self.publish_remote("relabel")
        act(self.rdb, "set-topic", {"entry": self.note, "value": "pinning"})
        c3 = self.publish_remote("content")
        act(self.rdb, "close-note", {"entry": self.note})
        c4 = self.publish_remote("close")
        kinds = []
        for c in (c2, c3, c4):
            report = remotes.refresh({"SDK": self.repo}, self.manifest, lock, self.cited, {"SDK": c})
            kinds.append([x["kind"] for x in report["changes"]])
            act(self.db, "move-remote-pin", report["filings"][0]["inputs"])
            self.manifest, lock = self.publish_citing(), report["lock"]
        self.assertEqual(kinds, [["relabelled"], ["changed"], ["restood"]])
        # A closed note is reported, never judged: native standing has no generic in-force meaning.
        self.assertEqual(remotes.check(self.manifest, lock, self.cited), [])

    def test_a_body_revision_is_a_content_change(self):
        lock = self.lock()
        with self.rdb.read() as r:
            rows = r.query(PREFIX + "SELECT ?ref WHERE { ?ref ss:owner <urn:simple-substrate:v3:entity/" + self.note
                           + "> ; ss:role sf:body }")
        act(self.rdb, "revise-note", {"entry": self.note, "reference": str(uid(rows[0]["ref"])), "body": "Never latest."})
        c2 = self.publish_remote("revise body")
        report = remotes.refresh({"SDK": self.repo}, self.manifest, lock, self.cited, {"SDK": c2})
        self.assertEqual([x["kind"] for x in report["changes"]], ["changed"])

    def test_refuses_a_snapshot_that_does_not_match_its_descriptor(self):
        path = self.repo / "rec" / "baseline" / "base.nq"
        path.write_bytes(path.read_bytes() + b"\n")
        bad = commit(self.repo, {}, "tamper")
        act(self.db, "move-remote-pin", {"entry": self.remote, "value": bad})
        self.manifest = self.publish_citing()
        with self.assertRaisesRegex(remotes.Unresolved, "does not match its descriptor"):
            self.lock()

    def test_refuses_labels_and_unknown_identities(self):
        with self.assertRaisesRegex(remotes.Unresolved, "cited by entry identity"):
            remotes.build_lock({"SDK": self.repo}, self.manifest, {("SDK", "NOTE-001")})
        with self.assertRaisesRegex(remotes.Unresolved, "no entry in the pinned snapshot"):
            remotes.build_lock({"SDK": self.repo}, self.manifest, {("SDK", "00000000-0000-0000-0000-000000000000")})


if __name__ == "__main__":
    unittest.main()
