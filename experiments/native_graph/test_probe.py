import unittest
from probe import Fixture,Ox,quad,node,TYPE,ACTIVE_CLAIM,SUPPORTS

class NativeQueryTests(unittest.TestCase):
    def test_all_forms_and_negative_domain_changes(self):
        f=Fixture(12,3)
        db=Ox()
        try:
            db.load(f)
            def check():
                for form in ("exists","minus","two-query"):
                    self.assertEqual(db.full(form),f.expected())
                self.assertEqual(db.local(f.active_claims),f.expected())
                self.assertEqual(db.local_bounded(f.active_claims),f.expected())
                self.assertEqual(db.local_bounded({'c3','new'}),f.expected()&{'c3','new'})
            check()
            db.toggle("e0",False);f.toggle("e0",False);check()
            self.assertEqual(f.expected(),{"c3","c6","c9"})
            db.toggle("e0",True);f.toggle("e0",True);check()
            db.store.remove(quad(node("c3"),SUPPORTS,node("e0")))
            f.support["c3"].remove("e0");check()
            db.store.add(quad(node("c3"),SUPPORTS,node("e1")))
            f.support["c3"].add("e1");check()
            db.store.add(quad(node("new"),TYPE,ACTIVE_CLAIM))
            f.active_claims.add("new");check()
            db.store.remove(quad(node("new"),TYPE,ACTIVE_CLAIM))
            f.active_claims.remove("new");check()
        finally:db.close()

if __name__=="__main__":unittest.main()
