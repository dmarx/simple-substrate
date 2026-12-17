# tests/test_handoff.py
"""Onboarding material stays in step with the code and the record.

The handoff's module map is maintained by hand, so every SDK module and
support script must appear in it. Record labels cited in onboarding prose
must still exist: labels are data and can be reallocated.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDOFF = ROOT / "docs" / "developer-handoff.md"
ONBOARDING = (HANDOFF, ROOT / "project-record" / "README.md")
LABEL = re.compile(r"\b[A-Z]{2,5}-\d{3}\b")


class HandoffTests(unittest.TestCase):
    def test_module_map_lists_every_module(self):
        text = HANDOFF.read_text(encoding="utf-8")
        modules = [p for p in (ROOT / "luria_sdk").glob("*.py") if p.stem not in ("__init__", "__main__")]
        modules += [p for p in (ROOT / "scripts").glob("*.py") if not p.stem.startswith("test_")]
        missing = sorted(p.name for p in modules if p.name not in text)
        self.assertEqual(missing, [], "add these to the handoff's module map")

    def test_cited_labels_exist(self):
        index = json.loads((ROOT / "project-record" / "baseline" / "index.json").read_text(encoding="utf-8"))
        labels = {e["code"].strip('"') for e in index["entries"]}
        for doc in ONBOARDING:
            stale = sorted(set(LABEL.findall(doc.read_text(encoding="utf-8"))) - labels)
            self.assertEqual(stale, [], f"{doc.relative_to(ROOT)} cites labels the record does not have")


if __name__ == "__main__":
    unittest.main()
