"""Check witness semantics independently of Nucleation and legacy Luria."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from simple_substrate import Store
from luria_sdk.runtime import SCHEME,predicate
from held import held_query,reference_held_query

class HeldTests(unittest.TestCase):
    def test_converse_parallel_and_retirement(self):
        spec=lambda target,back:{"kind":"reference","targets":[target],"converse":back}
        catalog={"schemes":{"A":{"fields":{"f":spec("B","g")}},"B":{"fields":{"g":spec("A","f")}}}}
        with TemporaryDirectory() as tmp,Store(Path(tmp)/"db") as db:
            with db.transaction() as tx:
                a=tx.create();b=tx.create()
                tx.set_values(a,SCHEME,["A"]);tx.set_values(b,SCHEME,["B"])
                x=tx.connect(a,predicate("f"),b);y=tx.connect(a,predicate("f"),b)
                z=tx.connect(b,predicate("g"),a)
                # Incorrect endpoint types and undeclared relations must not become held.
                tx.connect(a,predicate("f"),a);tx.connect(a,predicate("unknown"),b)
            def check(count,relations):
                with db.read() as r:
                    rows=r.query(held_query(catalog))
                    key=lambda row:tuple(row[k] for k in ("s","p","t","a","orientation"))
                    self.assertEqual({key(row) for row in rows},{key(row) for row in r.query(reference_held_query(catalog))})
                    self.assertEqual(len(rows),count)
                    self.assertEqual(len({(v["s"],v["p"],v["t"]) for v in rows}),relations)
            check(6,2)
            with db.transaction() as tx:tx.retire(x)
            check(4,2)
            with db.transaction() as tx:tx.retire(y)
            check(2,2)
            with db.transaction() as tx:tx.retire(z)
            check(0,0)
            # One-way converse declarations, including a self relation.
            one={"schemes":{"A":{"fields":{"f":{"kind":"reference","targets":["A"]},"g":{"kind":"reference","targets":["A"],"converse":"f"}}}}}
            with db.read() as r:
                keys=lambda q:{tuple(row[k] for k in ("s","p","t","a","orientation")) for row in r.query(q)}
                self.assertEqual(keys(held_query(one)),keys(reference_held_query(one)))
                self.assertEqual(len(keys(held_query(one))),2)

if __name__=="__main__":unittest.main(verbosity=2)
