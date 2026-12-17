# tests/test_readme.py
"""The front page's executable claims: its examples run and its links resolve.

README.md is generated from native SECTION entries of the project record;
these checks catch the drift that byte-exact publication cannot: a
correctly published section whose code or links no longer match the code.
"""
import os
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pyoxigraph import Store as OxigraphStore
from simple_substrate import CapabilityUnavailable

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
BLOCK = re.compile(r"^```python\n(.*?)^```", re.S | re.M)
LINK = re.compile(r"\]\(([^)\s]+)\)")


def blocks(text):
    return [m.group(1) for m in BLOCK.finditer(text)]


def local_links(text):
    for target in LINK.findall(text):
        if not re.match(r"[a-z][a-z0-9+.-]*:|#", target):
            yield target.split("#", 1)[0]


class ReadmeTest(unittest.TestCase):
    def test_examples_run_in_order(self):
        code = blocks(README.read_text(encoding="utf-8"))
        self.assertTrue(code, "README has no python examples")
        checked = hasattr(OxigraphStore, "checked_update")
        namespace = {"__name__": "readme_example"}
        cwd = os.getcwd()
        with TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                for i, block in enumerate(code):
                    with self.subTest(block=i):
                        try:
                            exec(compile(block, "README.md block %d" % i, "exec"), namespace)
                        except CapabilityUnavailable:
                            # The README promises this exact refusal on a stock binding.
                            if checked:
                                raise
            finally:
                store = namespace.get("store")
                if store is not None:
                    store.close()
                os.chdir(cwd)

    def test_relative_links_resolve(self):
        links = list(local_links(README.read_text(encoding="utf-8")))
        self.assertTrue(links)
        for target in links:
            with self.subTest(link=target):
                self.assertTrue((ROOT / target).exists(), target)

    def test_no_stale_grounds(self):
        # The readme view flags a section whose ground was withdrawn or
        # superseded; such a filing must also revise or unground the section.
        self.assertNotIn("stale ground", README.read_text(encoding="utf-8"))

    def test_detection(self):
        sample = "x\n```python\nprint(1)\n```\n[a](docs/x.md#y) [b](https://e.org) [c](#top)\n"
        self.assertEqual(blocks(sample), ["print(1)\n"])
        self.assertEqual(list(local_links(sample)), ["docs/x.md"])


if __name__ == "__main__":
    unittest.main()
