"""Tests for the disposable projection; no checked-update capability required."""
import json
import shutil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from burn_preview import collect, generate, changes, intent_text, slug, page_name, change_summary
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
            text = (p / "observation/OBS-001-a-filing.md").read_text()
            self.assertIn("Original material", text)
            self.assertIn("Changed material", text)
            self.assertIn("Native identity: id", text)
            self.assertEqual([x.name for x in p.rglob("*.md")].count("OBS-001-a-filing.md"), 1)
            self.assertIn("not publication", text)
            index = (p / "README.md").read_text()
            self.assertIn("## OBSERVATION", index)
            self.assertIn("(observation/OBS-001-a-filing.md)", index)

    def test_change_summary(self):
        rel = "urn:luria:surface:v1:relation/"
        before = {"scheme": "DECISION", "title": "T", "fields": {"code": "DEC-001", "status": "Proposed",
                  "evidence": ["obs-1", "obs-2"]}, "bodies": {"b1": "x"},
                  "assertions": [["a1", rel + "evidence", "obs-1"], ["a2", rel + "evidence", "obs-2"]]}
        after = {**before, "fields": {"code": "DEC-001", "status": "Active", "basis": "Owner | approved\nit",
                 "evidence": ["obs-1", "obs-3"]},
                 "assertions": [["a1", rel + "evidence", "obs-1"], ["a3", rel + "evidence", "obs-3"]]}
        labels = {"obs-1": "OBS-001", "obs-2": "OBS-002"}
        text = "\n".join(change_summary(before, after, labels))
        self.assertIn("- **status:** Proposed → Active", text)
        self.assertIn("- **basis:** added: Owner | approved it", text)
        # Reference lists are summarized once, from the live assertions, by label.
        self.assertIn("- **evidence link:** added obs-3; removed OBS-002", text)
        self.assertNotIn("**evidence:**", text)
        self.assertNotIn("body", text)
        revised = {**after, "title": "U", "bodies": {"b2": "y"}}
        text = "\n".join(change_summary(after, revised, labels))
        self.assertIn("- **title:** T → U", text)
        self.assertIn("- **body:** revised", text)
        self.assertEqual(change_summary(after, after, labels), ["No field, link or body changes."])
        long = {**after, "fields": {**after["fields"], "basis": "w " * 2000}}
        self.assertLess(len("\n".join(change_summary(after, long, labels))), 1200)
        with TemporaryDirectory() as tmp:
            d = {"generation": 1, "head": "a", "sha256": "a", "profile": "p"}
            obs = {"scheme": "OBSERVATION", "title": "O", "fields": {"code": "OBS-001"}, "bodies": {}, "assertions": []}
            changes(Path(tmp), (d, {}, {"id": before, "obs-1": obs}), (d, {}, {"id": after, "obs-1": obs}), "C")
            page = (Path(tmp) / "decision/DEC-001-t.md").read_text()
            self.assertLess(page.index("## What changed"), page.index("## Before"))
            index = (Path(tmp) / "README.md").read_text()
            self.assertIn("— T (Proposed → Active)", index)
            # Labels come from the compared snapshots; unknown targets keep their identity.
            self.assertIn("- **evidence link:** added obs-3; removed obs-2", page)
            self.assertIn("(OBS-001", "(" + labels["obs-1"])

    def test_readable_names(self):
        self.assertEqual(slug("Separating publication-config changes: no rationale!"),
                         "separating-publication-config-changes-no-rationale")
        self.assertLessEqual(len(slug("word " * 40)), 60)
        self.assertFalse(slug("word " * 40).endswith("-"))
        self.assertEqual(slug("Ünïcode — only"), "unicode-only")
        self.assertEqual(slug("—"), "untitled")
        names = set()
        a = page_name(names, "OBS-001", "Same", "00000000-0000-4000-8000-00000000000a")
        b = page_name(names, None, "Same", "00000000-0000-4000-8000-00000000000b")
        c = page_name(names, None, "Same", "00000000-0000-4000-8000-00000000000c")
        self.assertEqual(a, "OBS-001-same.md")
        self.assertEqual(b, "same.md")
        self.assertEqual(c, "same-00000000.md")
        self.assertEqual(page_name(set(), "../X", "t", "id"), "X-t.md")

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
            text = (p / "out/intents/observation/test.md").read_text()
            self.assertIn("- Contribution: " + id, text)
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
