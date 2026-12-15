# tests/test_record_publication.py
"""End-to-end record verification; needs the checked_update binding and luria-record.

Skipped on the stock binding. The publication workflow runs it with the
patched wheel installed.
"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts"/"record_publication.py"
LURIA=Path(sys.executable).parent/"luria-record"
try:
    from pyoxigraph import Store
    READY=hasattr(Store,"checked_update") and LURIA.exists()
except ImportError:
    READY=False


def run(*args:object,ok:bool=True)->subprocess.CompletedProcess:
    r=subprocess.run([sys.executable,"-I",str(SCRIPT),*map(str,args)],text=True,capture_output=True)
    if ok and r.returncode:raise AssertionError(r.stderr)
    if not ok and not r.returncode:raise AssertionError("expected RECORD_INVALID:\n"+r.stdout)
    return r


def report(r:subprocess.CompletedProcess)->dict:
    line=[l for l in r.stdout.splitlines() if l.startswith("RECORD_VERIFIED ")][0]
    return json.loads(line.removeprefix("RECORD_VERIFIED "))


def luria(cwd:Path,*args:object)->dict:
    r=subprocess.run([str(LURIA),*map(str,args)],cwd=cwd,text=True,capture_output=True)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)


@unittest.skipUnless(READY,"needs pyoxigraph with checked_update and the luria-record command")
class RecordPublication(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.dir=Path(self.tmp.name)
        self.record=self.dir/"record"
        shutil.copytree(ROOT/"project-record",self.record)

    def tearDown(self):self.tmp.cleanup()

    def file_pending(self,record:Path,code:str)->None:
        """Draft and review a proposal against the record's baseline, as a contributor would."""
        work=self.dir/("work-"+code);work.mkdir()
        base=record/"baseline"
        desc=json.loads((base/"base.json").read_text())
        luria(work,"restore","--db",work/"db","--snapshot",base/"base.nq","--descriptor",base/"base.json",
              "--trusted-sha256",desc["sha256"])
        ids=json.loads((base/"index.json").read_text())["identities"]
        inputs=work/"in.json"
        inputs.write_text(json.dumps({"code":code,"title":"Test "+code,"body":"Test proposal.",
                                      "condition":"Test only.","evidence":[ids["OBS-001"]]}))
        c=luria(work,"draft","--base",base/"base.json","--actor","tester","--reason","test "+code,
                "--action","propose","--inputs",inputs)
        pending=record/"pending";pending.mkdir()
        (pending/"contribution.json").write_text(json.dumps(c))
        review=luria(work,"review","--db",work/"db","--contribution",pending/"contribution.json")
        (pending/"review.json").write_text(json.dumps(review))

    def integrate(self,record:Path,code:str)->None:
        """Commit the candidate the verifier prepares, as an owner would."""
        self.file_pending(record,code)
        out=self.dir/("out-"+code)
        self.assertEqual(report(run("--record",record,"--output",out))["pending"]["archive"],code)
        shutil.rmtree(record/"pending");shutil.rmtree(record/"baseline")
        shutil.copytree(out/"baseline",record/"baseline")
        shutil.copytree(out/"contributions"/code,record/"contributions"/code)

    def test_published_record_verifies(self):
        # Genesis (generation 14) and the first contribution never change;
        # later contributions only lengthen the chain.
        r=report(run("--record",ROOT/"project-record","--target",ROOT/"project-record"))
        self.assertEqual(r["replayed"][0],"PROP-003")
        self.assertEqual(r["generation"],14+len(r["replayed"]))

    def test_record_extends_over_two_contributions(self):
        before=self.dir/"before";shutil.copytree(self.record,before)
        self.integrate(self.record,"PROP-901")
        self.integrate(self.record,"PROP-902")
        r=report(run("--record",self.record,"--target",before))
        self.assertEqual((r["generation"],r["replayed"]),(17,["PROP-003","PROP-901","PROP-902"]))

    def test_target_that_moved_ahead_is_rejected(self):
        ahead=self.dir/"ahead";shutil.copytree(self.record,ahead)
        self.integrate(ahead,"PROP-901")
        self.assertIn("not on this record's chain",run("--record",self.record,"--target",ahead,ok=False).stderr)

    def test_fork_is_rejected(self):
        a=self.dir/"a";shutil.copytree(self.record,a);self.integrate(a,"PROP-901")
        self.integrate(self.record,"PROP-902")
        shutil.copytree(a/"contributions"/"PROP-901",self.record/"contributions"/"PROP-901")
        self.assertIn("fork",run("--record",self.record,ok=False).stderr)

    def test_missing_archive_is_rejected(self):
        self.integrate(self.record,"PROP-901")
        shutil.rmtree(self.record/"contributions"/"PROP-901")
        self.assertIn("not the chain head",run("--record",self.record,ok=False).stderr)

    def test_edited_derived_file_is_rejected(self):
        ctx=self.record/"baseline"/"CONTEXT.md";ctx.write_text(ctx.read_text()+"\nedited\n")
        self.assertIn("CONTEXT.md differs",run("--record",self.record,ok=False).stderr)

    def test_pending_must_not_change_baseline_against_target(self):
        before=self.dir/"before";shutil.copytree(self.record,before)
        self.integrate(self.record,"PROP-901")
        self.file_pending(self.record,"PROP-902")
        self.assertIn("must not change the baseline",run("--record",self.record,"--target",before,ok=False).stderr)


if __name__=="__main__":unittest.main()
