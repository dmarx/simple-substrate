# tests/test_luria_contributions.py
"""Drafting and applying contributions to the SQLite store (SR-3, SR-9, SR-14, SR-15)."""
import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from luria_sqlite import Contribution, DraftError, draft, apply, apply_all, code_label
from substrate_sqlite import Store, Ref, Conflict, Missing, Rejected

AT = "2026-12-18T00:00:00Z"
LATER = "2026-12-18T01:00:00Z"


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = Store(Path(self.dir.name) / "record.db")
        self.obs = str(uuid4())
        with self.db.transaction(id=str(uuid4()), actor="t", message="seed", at=AT) as t:
            t.entity(self.obs)
            t.value(str(uuid4()), self.obs, "code", "OBS-056")

    def tearDown(self):
        self.db.close()
        self.dir.cleanup()

    def draft(self, operations, contribution=None, **kw):
        contribution = contribution or Contribution(str(uuid4()))
        with self.db.read() as r:
            return draft(r, contribution, "author", "message", operations, **kw)

    def rows(self, sql, *params):
        with self.db.read() as r:
            return r.query(sql, params)


FINDING = [
    {"op": "entity", "handle": "finding"},
    {"op": "text", "handle": "body", "body": "Follows OBS-056; see @finding."},
    {"op": "relate", "source": "@finding", "predicate": "body", "target": "@body"},
    {"op": "relate", "source": "@finding", "predicate": "cites", "target": "OBS-056"},
    {"op": "value", "row": "@finding", "field": "status", "value": "Active"},
]


class DraftTests(Base):
    def test_ids_come_from_the_contribution_and_operation(self):
        c = Contribution(str(uuid4()))
        doc, _ = self.draft(FINDING, c)
        self.assertEqual(doc["id"], c.id)
        self.assertEqual([op["id"] for op in doc["operations"]], [c.allocate(i) for i in range(5)])

    def test_drafting_is_deterministic(self):
        c = str(uuid4())
        self.assertEqual(self.draft(FINDING, Contribution(c)), self.draft(FINDING, Contribution(c)))

    def test_references_resolve_to_ids(self):
        c = Contribution(str(uuid4()))
        doc, _ = self.draft(FINDING, c)
        ops = doc["operations"]
        self.assertEqual((ops[2]["source"], ops[2]["target"]), (c.allocate(0), c.allocate(1)))
        self.assertEqual(ops[3]["target"], self.obs)
        self.assertEqual(ops[4]["row"], c.allocate(0))

    def test_text_is_resolved_into_parts_and_mentions_are_reported(self):
        c = Contribution(str(uuid4()))
        doc, mentions = self.draft(FINDING, c)
        self.assertEqual(doc["operations"][1]["parts"],
                         ["Follows ", {"ref": self.obs}, "; see ", {"ref": c.allocate(0)}, "."])
        self.assertEqual([(m.text, m.outcome) for m in mentions], [("OBS-056", "resolved"), ("@finding", "resolved")])

    def test_handles_may_be_used_before_the_operation_that_defines_them(self):
        doc, _ = self.draft([{"op": "value", "row": "@later", "field": "status", "value": "Active"},
                             {"op": "entity", "handle": "later"}])
        self.assertEqual(doc["operations"][0]["row"], doc["operations"][1]["id"])

    def test_unresolved_structural_references_are_all_reported(self):
        with self.assertRaises(DraftError) as caught:
            self.draft([{"op": "relate", "source": "@nobody", "predicate": "cites", "target": "REQ-999"},
                        {"op": "value", "row": "not an id", "field": "f", "value": 1}])
        self.assertEqual(len(caught.exception.problems), 3)

    def test_unknown_uuids_are_allowed_and_wait_for_their_row(self):
        pending = str(uuid4())
        doc, _ = self.draft([{"op": "value", "row": pending, "field": "status", "value": "Active"}])
        self.assertEqual(doc["operations"][0]["row"], pending)
        self.assertEqual(doc["reads"], {})

    def test_existing_rows_named_by_operations_are_guarded(self):
        doc, _ = self.draft(FINDING)
        self.assertEqual(doc["reads"], {self.obs: AT})

    def test_extra_reads_are_guarded(self):
        doc, _ = self.draft([{"op": "entity"}], read=["OBS-056"])
        self.assertEqual(doc["reads"], {self.obs: AT})

    def test_unknown_operations_are_refused(self):
        with self.assertRaises(DraftError):
            self.draft([{"op": "update", "row": self.obs}])

    def test_document_is_plain_json(self):
        doc, _ = self.draft(FINDING)
        self.assertEqual(json.loads(json.dumps(doc)), doc)


class ApplyTests(Base):
    def test_apply_writes_the_drafted_rows_under_the_contribution_commit(self):
        c = Contribution(str(uuid4()))
        doc, _ = self.draft(FINDING, c)
        self.assertTrue(apply(self.db, doc, LATER))
        self.assertEqual(tuple(self.rows("SELECT actor, message, at FROM commits WHERE id=?", c.id)[0]),
                         ("author", "message", LATER))
        self.assertEqual(self.rows("SELECT kind FROM node WHERE id=?", c.allocate(0))[0]["kind"], "entity")
        with self.db.read() as r:
            self.assertEqual(r.render(c.allocate(1), code_label(r)), f"Follows OBS-056; see {c.allocate(0)}.")

    def test_preview_and_merge_produce_the_same_ids(self):
        doc, _ = self.draft(FINDING)
        other = Store(Path(self.dir.name) / "preview.db")
        try:
            with other.transaction(id=str(uuid4()), actor="t", message="seed", at=AT) as t:
                t.entity(self.obs)
            self.assertTrue(apply(other, doc, LATER))
            self.assertTrue(apply(self.db, doc, LATER))
            q = "SELECT id FROM node WHERE kind != 'commit' ORDER BY id"
            with other.read() as a, self.db.read() as b:
                self.assertTrue({r["id"] for r in a.query(q)} <= {r["id"] for r in b.query(q)})
        finally:
            other.close()

    def test_retried_apply_is_idempotent(self):
        doc, _ = self.draft(FINDING)
        self.assertTrue(apply(self.db, doc, LATER))
        before = self.rows("SELECT count(*) FROM node")[0][0]
        self.assertFalse(apply(self.db, doc, LATER))
        self.assertEqual(self.rows("SELECT count(*) FROM node")[0][0], before)

    def test_a_changed_read_refuses_the_contribution(self):
        doc, _ = self.draft(FINDING)
        with sqlite_write(self.db) as db:
            db.execute("UPDATE node SET updated_at=? WHERE id=?", (LATER, self.obs))
        with self.assertRaises(Conflict):
            apply(self.db, doc, LATER)
        self.assertEqual(self.rows("SELECT count(*) FROM commits WHERE id=?", doc["id"])[0][0], 0)

    def test_a_removed_read_refuses_the_contribution(self):
        doc, _ = self.draft([{"op": "entity"}], read=[self.obs])
        with self.db.transaction(id=str(uuid4()), actor="t", message="gc", at=LATER) as t:
            for row in t.query("SELECT id FROM value WHERE row=?", (self.obs,)):
                t.remove(row["id"])
            t.remove(self.obs)
        with self.assertRaises(Missing):
            apply(self.db, doc, LATER)

    def test_citing_an_unmerged_row_waits(self):
        first, _ = self.draft([{"op": "entity", "handle": "x"}])
        second, _ = self.draft([{"op": "value", "row": first["operations"][0]["id"], "field": "status", "value": "Active"}])
        with self.assertRaises(Rejected):
            apply(self.db, second, LATER)
        self.assertTrue(apply_all(self.db, [first, second], LATER))

    def test_removal(self):
        doc, _ = self.draft([{"op": "entity", "handle": "x"}])
        apply(self.db, doc, AT)
        gone, _ = self.draft([{"op": "remove", "row": doc["operations"][0]["id"]}])
        apply(self.db, gone, LATER)
        self.assertEqual(self.rows("SELECT count(*) FROM node WHERE id=?", doc["operations"][0]["id"])[0][0], 0)


class BatchTests(Base):
    def test_a_batch_applies_in_order_or_not_at_all(self):
        good, _ = self.draft([{"op": "entity"}])
        bad, _ = self.draft([{"op": "value", "row": str(uuid4()), "field": "f", "value": 1}])
        with self.assertRaises(Rejected):
            apply_all(self.db, [good, bad], LATER)
        self.assertEqual(self.rows("SELECT count(*) FROM commits WHERE id=?", good["id"])[0][0], 0)

    def test_a_batch_skips_contributions_already_applied(self):
        a, _ = self.draft([{"op": "entity"}])
        b, _ = self.draft([{"op": "entity"}])
        apply(self.db, a, AT)
        self.assertEqual(apply_all(self.db, [a, b], LATER), [b["id"]])


class sqlite_write:
    """Direct write to the database file, standing in for an update action the store does not offer yet."""
    def __init__(self, store):
        import sqlite3
        self.db = sqlite3.connect(store.path, isolation_level=None)

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        self.db.close()


if __name__ == "__main__":
    unittest.main()
