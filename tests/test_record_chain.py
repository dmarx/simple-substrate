# tests/test_record_chain.py
"""Chain rules for published project records; no native binding needed."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from record_chain import (ChainError, order_chain, check_archive, target_on_chain,
                          identities, context_document, archive_name)


def state(n:int,tag:str="")->dict:
    return {"format":1,"generation":n,"sha256":f"sha-{n}{tag}","head":f"head-{n}{tag}"}


def receipt(a:dict,b:dict)->dict:
    return {"base":a,"result":b,"native_receipt":{"commit":"c"}}


class OrderChain(unittest.TestCase):
    def test_empty_archive_is_genesis_only(self):
        self.assertEqual(order_chain(state(14),{}),([],[state(14)]))

    def test_orders_by_chain_not_by_name(self):
        rs={"b-first":receipt(state(14),state(15)),"a-second":receipt(state(15),state(16))}
        names,states=order_chain(state(14),rs)
        self.assertEqual(names,["b-first","a-second"])
        self.assertEqual(states,[state(14),state(15),state(16)])

    def test_fork_is_rejected(self):
        rs={"x":receipt(state(14),state(15,"x")),"y":receipt(state(14),state(15,"y"))}
        with self.assertRaisesRegex(ChainError,"fork"):order_chain(state(14),rs)

    def test_unreachable_receipt_is_rejected(self):
        rs={"stray":receipt(state(20),state(21))}
        with self.assertRaisesRegex(ChainError,"not reachable.*stray"):order_chain(state(14),rs)

    def test_base_descriptor_must_match_exactly(self):
        other={**state(14),"head":"elsewhere"}
        with self.assertRaisesRegex(ChainError,"base descriptor"):
            order_chain(state(14),{"x":receipt(other,state(15))})

    def test_generation_must_advance_by_one(self):
        with self.assertRaisesRegex(ChainError,"does not follow"):
            order_chain(state(14),{"x":receipt(state(14),state(17))})


class Archive(unittest.TestCase):
    def setUp(self):
        self.c={"id":"c","base":state(14),"action":{"name":"propose","inputs":{"code":"PROP-9"}}}
        self.review={"base":state(14),"eligible":True}
        self.r=receipt(state(14),state(15))

    def test_consistent_archive_passes(self):
        check_archive("PROP-9",self.c,self.review,self.r)

    def test_mismatched_bases_fail(self):
        with self.assertRaisesRegex(ChainError,"different bases"):
            check_archive("PROP-9",{**self.c,"base":state(13)},self.review,self.r)

    def test_ineligible_review_fails(self):
        with self.assertRaisesRegex(ChainError,"not eligible"):
            check_archive("PROP-9",self.c,{**self.review,"eligible":False},self.r)

    def test_receipt_must_be_this_contribution(self):
        r={**self.r,"native_receipt":{"commit":"other"}}
        with self.assertRaisesRegex(ChainError,"not the contribution id"):
            check_archive("PROP-9",self.c,self.review,r)

    def test_archive_name_prefers_code(self):
        self.assertEqual(archive_name(self.c),"PROP-9")
        self.assertEqual(archive_name({"id":"u-1","action":{"name":"approve","inputs":{"entry":"e"}}}),"u-1")
        self.assertEqual(archive_name({"id":"u-2","action":None}),"u-2")


class Target(unittest.TestCase):
    def test_target_on_chain(self):
        target_on_chain([state(14),state(15)],state(14))
        target_on_chain([state(14),state(15)],None)

    def test_target_off_chain_fails(self):
        with self.assertRaisesRegex(ChainError,"not on this record's chain"):
            target_on_chain([state(14),state(15)],state(16))


class Derived(unittest.TestCase):
    def test_identities_from_rows(self):
        rows=[{"code":'"ADR-001"',"id":"<urn:simple-substrate:v3:entity/9671>"}]
        self.assertEqual(identities(rows),{"ADR-001":"9671"})

    def test_context_document(self):
        text=context_document(15,["a","b"])
        self.assertTrue(text.startswith("# Project context\n\nGeneration 15. "))
        self.assertTrue(text.endswith("\n\na\nb"))


if __name__=="__main__":unittest.main()
