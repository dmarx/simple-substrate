"""Exact replay preserves initial and later removal history across flush cadences."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from simple_substrate import Store
from import_cadence import run

class CadenceTests(unittest.TestCase):
    def test_replay(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source"
            with Store(source) as db:
                with db.transaction() as tx:
                    id=tx.create();tx.set_values(id,"urn:test:field",["one"])
                    f=tx.introduce("Exact Unicode source — α","fixture")
                    tx.attach(id,"urn:test:body",f)
                for i in range(6):
                    with db.transaction() as tx:tx.set_values(id,"urn:test:field",[str(i)])
            result=run(source,root/"cadence.json",(0,1,5))
            self.assertEqual(result["head"]["generation"],7)
            self.assertEqual(result["arms"]["1"]["periodic_flushes"],7)
            self.assertEqual(result["arms"]["5"]["periodic_flushes"],1)
            self.assertEqual(len({a["exact_quads"] for a in result["arms"].values()}),1)

if __name__=="__main__":unittest.main(verbosity=2)
