import tempfile
import unittest
from pathlib import Path
from simple_substrate import Store, Rejected, Conflict
from project_record import *

class ProjectRecordTests(unittest.TestCase):
    def test_seed_capture_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"record"
            with Store(path) as db:
                ids=initialize(db,strict=NATIVE)
                self.assertEqual(check(db),1)
                with db.read() as r:
                    data=context(r)
                    self.assertEqual([e["code"] for e in data["governing"]],["ADR-001","ADR-002","ADR-003"])
                    self.assertEqual([e["code"] for e in data["open_proposals"]],["PROP-001","PROP-002"])
                    self.assertEqual(show(r,"ADR-002")["relations"][0]["target"],entity_iri(ids["ADR-001"]).value)
                    self.assertTrue(show(r,"OBS-002")["source"])
                _,ref=capture(db,actor="Test")
                text="".join(e["text"] for e in data["governing"])
                with db.read() as r:self.assertEqual(r.material(ref).text,text)
                db.flush()
            with Store(path) as db,db.read() as r:
                self.assertEqual(r.material(ref).text,text)
                self.assertEqual(context(r)["governing"],data["governing"])

    @unittest.skipUnless(NATIVE,"requires native binding")
    def test_strict_approval_and_veto(self):
        with Store() as db:
            ids=initialize(db)
            _,before=capture(db,actor="Test")
            p=file_proposal(db,"TEST-001","Hypothetical","A hypothetical entry.\n",actor="Test",condition="Explicit test review",evidence=["OBS-001"],depends_on=["PROP-001"])
            generation=check(db)
            with self.assertRaises(Rejected):
                approve(db,"TEST-001",actor="Test",basis="Hypothetical approval")
            with db.read() as r:
                self.assertEqual(r.generation,generation)
                self.assertEqual(show(r,"TEST-001")["status"],["Proposed"])
                self.assertEqual(len(context(r)["governing"]),3)
                old=r.material(before).text
            approve(db,"PROP-001",actor="Test only",basis="Hypothetical fixture approval; not actual authority")
            approve(db,"TEST-001",actor="Test only",basis="Hypothetical fixture approval; not actual authority")
            _,after=capture(db,actor="Test")
            with db.read() as r:
                self.assertEqual(len(context(r)["governing"]),5)
                self.assertEqual(r.material(before).text,old)
                self.assertIn("A hypothetical entry.",r.material(after).text)
            self.assertEqual(check(db),generation+3)

if __name__=="__main__":unittest.main()
