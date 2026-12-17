"""Counterexamples for regression selection, independent of native bindings."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ci_regression_scope import ALL, SCHEME_FIXTURE, changed, classify, scope

SUB = "project-record/submitted/00000000-0000-4000-8000-000000000001.json"
NONE = dict.fromkeys(ALL, False)


class ScopeTests(unittest.TestCase):
    def test_submission_and_prose_only(self):
        self.assertEqual(scope([SUB, "docs/requirements.md", "burn/intents/example.md"]), NONE)
        self.assertEqual(scope([]), NONE)
        self.assertEqual(scope([SCHEME_FIXTURE]), {"mechanism":False,"live":True,"pages":False})

    def test_implementation_and_unknown_inputs(self):
        for path in ("simple_substrate/store.py", "luria_sdk/runtime.py", "scripts/publish_record.py",
                     "scripts/test_ci_regression_scope.py", "tests/fixtures/profile-reconciliation/baseline/base.nq",
                     "pyproject.toml", "README.md", ".github/workflows/project-publication.yml",
                     "new_dependency.lock", "project-record/submitted/unexpected.py", "burn/unexpected.py"):
            with self.subTest(path=path):
                self.assertEqual(scope([SUB, path]), ALL)

    def test_live_inputs(self):
        expected = {"mechanism":False,"live":True,"pages":True}
        for path in ("project-record/baseline/base.nq","project-record/publication.json",
                     "project-record/contributions/a/receipt.json"):
            self.assertEqual(scope([SUB,path]), expected)

    def test_tree_diff(self):
        self.assertEqual(changed({"old":b"a","same":b"b","mode":b"100644"},
                                 {"new":b"a","same":b"b","mode":b"100755"}), ["mode","new","old"])

    def test_actual_git_trees(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/"base";base.mkdir()
            def git(cwd,*args):
                return subprocess.check_output(["git","-C",str(cwd),*args],stderr=subprocess.DEVNULL).decode().strip()
            git(base,"init","-q")
            git(base,"config","user.name","Fixture");git(base,"config","user.email","fixture@example.invalid")
            module=base/"luria_sdk/runtime.py";module.parent.mkdir();module.write_text("old")
            git(base,"add",".");git(base,"commit","-qm","base");b=git(base,"rev-parse","HEAD")
            head=root/"head";git(root,"clone","-q",str(base),str(head))
            git(head,"config","user.name","Fixture");git(head,"config","user.email","fixture@example.invalid")
            sub=head/SUB;sub.parent.mkdir(parents=True);sub.write_text("{}")
            git(head,"add",".");git(head,"commit","-qm","submission");h=git(head,"rev-parse","HEAD")
            self.assertEqual(classify(base,b,head,h)[:2],(NONE,[SUB]))
            (head/"luria_sdk/runtime.py").unlink()
            git(head,"add","-A");git(head,"commit","-qm","delete module");h=git(head,"rev-parse","HEAD")
            self.assertEqual(classify(base,b,head,h)[0],ALL)
            self.assertEqual(classify(base,"0"*40,head,h)[0],ALL)
            self.assertEqual(classify(base,b,head,b)[0],ALL)
            self.assertEqual(classify(root/"absent",b,head,h)[0],ALL)


if __name__=="__main__":unittest.main(verbosity=2)
