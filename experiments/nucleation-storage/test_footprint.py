"""Small exact-membership control before the full storage experiment."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from pyoxigraph import Store, Quad, NamedNode, Literal
from footprint import run,RAW,TEXT

class StorageTest(unittest.TestCase):
    def test_controls(self):
        with TemporaryDirectory() as t:
            root=Path(t);source=root/"source";s=Store(source)
            subject=NamedNode("urn:example:entry")
            quads=[Quad(subject,NamedNode(TEXT),Literal("material "*100)),
                   Quad(subject,NamedNode(RAW),Literal('{"x":1}')),
                   Quad(subject,NamedNode("urn:example:field"),Literal("value"))]
            for q in quads:s.add(q);s.add(Quad(q.subject,q.predicate,q.object,NamedNode("urn:simple-substrate:v3:delta/1/add")))
            s.flush();del s
            report=run(source,root/"report.json")
            self.assertEqual(report["full"]["quads"],6)
            self.assertEqual(report["current_only"]["quads"],3)
            self.assertEqual(report["current_without_raw_frontmatter"]["quads"],2)
            self.assertEqual(report["current_without_raw_frontmatter_or_text"]["quads"],1)
            self.assertEqual(report["logical"]["index_key_estimate"],27)
            s=Store.read_only(str(source));self.assertEqual(len(s),6)
if __name__=="__main__":unittest.main(verbosity=2)
