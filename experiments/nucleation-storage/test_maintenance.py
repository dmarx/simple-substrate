"""Native rebuild preserves exact history, retired material, and identities."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from simple_substrate import Store
from luria_sdk.runtime import BODY
from maintenance import rebuild,experiment

class MaintenanceTests(unittest.TestCase):
    def test_native(self):
        with TemporaryDirectory() as t:
            root=Path(t);source=root/"source"
            with Store(source) as db:
                with db.transaction() as tx:
                    for i in range(12):
                        owner=tx.create();a=tx.introduce(f"Source {i}","fixture");tx.attach(owner,BODY,a)
                with db.read() as r:head={"generation":r.generation,"head":str(r.commit(r.generation).id)}
            with self.assertRaises(ValueError):rebuild(source,root/"bad",{**head,"generation":99})
            self.assertFalse((root/"bad").exists())
            report=rebuild(source,root/"rebuilt",head)
            self.assertEqual(report["head"],head)
            with self.assertRaises(ValueError):rebuild(source,root/"rebuilt",head)
            result=experiment(source,root/"report.json",12)
            self.assertEqual(result["revision_arms"]["10"]["flushes"],1)
            self.assertEqual(result["revision_arms"]["none"]["exact_quads"],result["revision_arms"]["10"]["exact_quads"])

if __name__=="__main__":unittest.main(verbosity=2)
