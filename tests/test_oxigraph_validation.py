import unittest
from pyoxigraph import Store
from experiments.oxigraph_validation import (
    iri,quad,TYPE,CLAIM,ACTIVE_CLAIM,EVIDENCE,ACTIVE,TRUE,FALSE,SUPPORTS,
    full,local,shacl,affected,toggle,verify,run,
)


class OxigraphTests(unittest.TestCase):
    def test_nonempty_absence_domain_and_focus(self):
        s=Store()
        a,b,c,e=map(iri,("a","b","c","e"))
        s.extend([quad(a,TYPE,CLAIM),quad(a,TYPE,ACTIVE_CLAIM),
                  quad(b,TYPE,CLAIM),quad(b,TYPE,ACTIVE_CLAIM),
                  quad(c,TYPE,CLAIM),quad(e,TYPE,EVIDENCE),quad(e,ACTIVE,TRUE),
                  quad(a,SUPPORTS,e)])
        def expect(*nodes):
            result=frozenset(n.value for n in nodes)
            self.assertEqual(full(s),result)
            self.assertEqual(shacl(s),result)
        expect(b)
        roots=affected(s,e)
        toggle(s,e,False)
        self.assertEqual(verify(s,frozenset([b.value]),roots)[0],frozenset([a.value,b.value]))
        expect(a,b)
        toggle(s,e,True)
        expect(b)
        s.add(quad(b,SUPPORTS,e))
        self.assertEqual(local(s,{b.value}),frozenset())
        self.assertEqual(shacl(s,{b.value}),frozenset())
        expect()
        s.add(quad(c,TYPE,ACTIVE_CLAIM))
        expect(c)
        s.remove(quad(c,TYPE,ACTIVE_CLAIM))
        expect()
        s.remove(quad(a,SUPPORTS,e))
        expect(a)
        self.assertEqual(shacl(s,{b.value}),frozenset())

    def test_persistent_workload(self):
        result=run(12,3,4,disk=True)
        self.assertEqual(result["mismatches"],0)
        self.assertGreater(result["disk_bytes"],0)
        self.assertGreater(result["full_shacl_checkpoints"][1]["findings"],0)


if __name__=="__main__":
    unittest.main()
