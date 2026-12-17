"""Tests for the disposable projection; no checked-update capability required."""
import json
import shutil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burn_preview import collect, generate, changes, intent_text
from luria_sdk.runtime import digest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/profile-reconciliation/baseline"


class BurnPreviewTests(unittest.TestCase):
    def test_read_native_fixture(self):
        desc, profile, entries = collect(FIXTURE)
        self.assertEqual(desc["generation"], 17)
        self.assertTrue(entries)
        self.assertTrue(profile["checks"])
        self.assertTrue(all(e["bodies"] for e in entries.values()))

    def test_entry_diff_uses_native_identity_and_material(self):
        d = {"generation": 1, "head": "a", "sha256": "a", "profile": "p"}
        e = {"scheme": "OBSERVATION", "title": "A filing", "fields": {"code": "OBS-001"},
             "bodies": {"body-a": "Original material"}, "assertions": []}
        after = {**e, "bodies": {"body-b": "Changed material"}}
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            changes(p, (d, {}, {"id": e, "same": e}), (d, {}, {"id": after, "same": e}), "Candidate")
            text = (p / "id.md").read_text()
            self.assertIn("Original material", text)
            self.assertIn("Changed material", text)
            self.assertFalse((p / "same.md").exists())
            self.assertIn("not publication", text)

    def test_stale_inherited_snapshot_is_not_a_branch_change(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name, generation in (("main", 2), ("fork", 1), ("head", 1)):
                (p / name / "baseline").mkdir(parents=True)
                (p / name / "baseline/base.json").write_text(json.dumps(
                    {"generation": generation, "head": str(generation), "sha256": str(generation), "profile": "p"}))
            generate(p / "main", p / "head", p / "out", authored_base=p / "fork")
            self.assertFalse((p / "out/branch").exists())

    def test_semantic_metadata_uses_authored_grammar(self):
        profile = {"actions": {"opaque": {"scheme": "OBSERVATION", "operation": "create",
                   "fixed": {"status": "Observed"}, "allocate_label": {"field": "code", "prefix": "OBS-"}}},
                   "catalog": {"schemes": {"OBSERVATION": {"fields": {}}}}}
        c = {"id": "00000000-0000-4000-8000-000000000001",
             "base": {"generation": 1, "head": "a", "sha256": "a", "profile": digest(profile)},
             "actor": "Agent", "reason": "Test", "action": {"name": "opaque", "inputs": {"title": "Test"}}}
        text = intent_text(c, profile)
        self.assertIn("**Scheme:** OBSERVATION", text)
        self.assertIn("**Intended standing:** Observed", text)
        self.assertIn("allocated during native review (OBS-…)", text)
        self.assertIn("**Scheme:** unresolved", intent_text(c, None))
        self.assertIn("**Scheme:** unresolved", intent_text(c, {**profile, "actions": {}}))
        c["profile"] = profile
        self.assertIn("proposed profile (not installed or validated)", intent_text(c))

    def test_only_touched_intents_and_no_authority_mutation(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            id = "00000000-0000-4000-8000-000000000001"
            desc = json.loads((FIXTURE / "base.json").read_text())
            c = {"id": id, "base": desc, "actor": "Agent", "reason": "Test",
                 "action": {"name": "observe", "inputs": {"title": "Test", "body": "Authored text"}}}
            for name in ("base", "head"):
                shutil.copytree(FIXTURE, p / name / "baseline")
                (p / name / "submitted").mkdir()
            source = p / "head/submitted" / (id + ".json")
            source.write_text(json.dumps(c))
            original = source.read_bytes()
            generate(p / "base", p / "head", p / "out")
            text = (p / "out/intents" / (id + ".md")).read_text()
            self.assertIn("Authored intent only", text)
            self.assertIn("**Scheme:** OBSERVATION", text)
            self.assertIn("**Intended standing:** Observed", text)
            self.assertEqual(source.read_bytes(), original)
            (p / "base/submitted" / (id + ".json")).write_bytes(original)
            generate(p / "base", p / "head", p / "empty")
            self.assertFalse((p / "empty/intents").exists())
            with self.assertRaises(FileExistsError):
                generate(p / "base", p / "head", p / "out")


if __name__ == "__main__":
    unittest.main(verbosity=2)
