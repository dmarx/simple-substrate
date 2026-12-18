# tests/test_substrate_sqlite.py
"""Behaviour of the experimental SQLite store (docs/storage-requirements.md, #206)."""
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from substrate_sqlite import Store, Ref, Check, Conflict, Missing, Rejected, SubstrateError

AT = "2026-12-18T00:00:00Z"


def ids(n):
    return [str(uuid4()) for _ in range(n)]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = Store(Path(self.dir.name) / "record.db")
        self.clock = datetime(2026, 12, 18, 10, tzinfo=timezone.utc)

    def tearDown(self):
        self.db.close()
        self.dir.cleanup()

    def tx(self, **kw):
        kw.setdefault("id", str(uuid4()))
        kw.setdefault("actor", "test")
        kw.setdefault("message", "test")
        if "at" not in kw:
            self.clock += timedelta(seconds=1)
            kw["at"] = self.clock.isoformat()
        return self.db.transaction(**kw)

    def rows(self, sql, *params):
        with self.db.read() as r:
            return r.query(sql, params)


class SchemaTests(Base):
    def test_every_table_has_id_and_timestamps(self):
        tables = [r["name"] for r in self.rows("SELECT name FROM sqlite_master WHERE type='table'")]
        self.assertTrue({"node", "relation", "value", "text", "segment", "span", "commits", "change"} <= set(tables))
        for t in tables:
            cols = {r["name"] for r in self.rows(f"SELECT name FROM pragma_table_info('{t}')")}
            self.assertTrue({"id", "created_at", "updated_at"} <= cols, t)

    def test_store_never_allocates_ids(self):
        with self.assertRaises(SubstrateError):
            with self.tx() as t:
                t.entity(None)
        with self.assertRaises(SubstrateError):
            with self.tx() as t:
                t.entity("not-a-uuid")
        with self.assertRaises(SubstrateError):
            with self.db.transaction(id=None, actor="a", message="m", at=AT):
                pass

    def test_duplicate_id_is_refused_and_nothing_applies(self):
        a, b = ids(2)
        with self.tx() as t:
            t.entity(a)
        with self.assertRaises(Conflict):
            with self.tx() as t:
                t.entity(b)
                t.entity(a)
        self.assertEqual(self.rows("SELECT count(*) AS n FROM node WHERE id=?", b)[0]["n"], 0)


class RelationTests(Base):
    def test_parallel_relations_and_relations_about_relations(self):
        a, b, r1, r2, meta = ids(5)
        with self.tx() as t:
            t.entity(a); t.entity(b)
            t.relate(r1, a, "supports", b)
            t.relate(r2, a, "supports", b)
            t.relate(meta, r1, "disputes", r2)
        got = self.rows("SELECT id FROM relation WHERE source=? AND predicate='supports' ORDER BY id", a)
        self.assertEqual({r["id"] for r in got}, {r1, r2})
        self.assertEqual(self.rows("SELECT source, target FROM relation WHERE id=?", meta)[0]["source"], r1)

    def test_forward_reference_within_one_transaction(self):
        a, b, r = ids(3)
        with self.tx() as t:
            t.relate(r, a, "cites", b)
            t.entity(a); t.entity(b)
        self.assertEqual(len(self.rows("SELECT id FROM relation")), 1)

    def test_missing_target_rejects_the_whole_batch(self):
        a, b, r, missing = ids(4)
        with self.assertRaises(Rejected) as e:
            with self.tx() as t:
                t.entity(a); t.entity(b)
                t.relate(r, a, "cites", missing)
        self.assertIn("foreign key", str(e.exception))
        self.assertEqual(self.rows("SELECT count(*) AS n FROM node")[0]["n"], 0)

    def test_recursive_path_query(self):
        e = ids(5); rel = ids(4)
        with self.tx() as t:
            for x in e:
                t.entity(x)
            for i in range(4):
                t.relate(rel[i], e[i + 1], "supersedes", e[i])
        got = self.rows("""WITH RECURSIVE up(id) AS (SELECT ?
            UNION SELECT r.target FROM relation r JOIN up ON r.source = up.id WHERE r.predicate = 'supersedes')
            SELECT id FROM up""", e[4])
        self.assertEqual({r["id"] for r in got}, set(e))


class ValueTests(Base):
    def test_text_and_integer_only(self):
        a, v1, v2, v3 = ids(4)
        with self.tx() as t:
            t.entity(a)
            t.value(v1, a, "code", "OBS-056")
            t.value(v2, a, "rank", 3)
        with self.assertRaises(SubstrateError):
            with self.tx() as t:
                t.value(v3, a, "ratio", 0.5)

    def test_status_on_a_relation(self):
        a, b, r, s = ids(4)
        with self.tx() as t:
            t.entity(a); t.entity(b)
            t.relate(r, a, "requires", b)
            t.value(s, r, "status", "Retired")
        self.assertEqual(self.rows("SELECT value FROM value WHERE row=?", r)[0]["value"], "Retired")


class TransactionTests(Base):
    def test_one_timestamp_per_transaction(self):
        a, b, r = ids(3)
        with self.tx(at="2026-12-18T01:02:03Z") as t:
            t.entity(a); t.entity(b); t.relate(r, a, "x", b)
        stamps = {(x["created_at"], x["updated_at"]) for x in self.rows("SELECT created_at, updated_at FROM node")}
        self.assertEqual(stamps, {("2026-12-18T01:02:03Z", "2026-12-18T01:02:03Z")})
        self.assertNotIn("generation", {r["name"] for r in self.rows("SELECT name FROM pragma_table_info('commits')")})

    def test_failed_check_rolls_back_and_reports(self):
        a, v = ids(2)
        untitled = Check("every entity has a title",
                         "SELECT n.id FROM node n WHERE n.kind='entity' AND n.id IN (SELECT id FROM changed) "
                         "AND NOT EXISTS (SELECT 1 FROM value v WHERE v.row=n.id AND v.field='title')")
        with self.assertRaises(Rejected) as e:
            with self.tx(checks=[untitled]) as t:
                t.entity(a)
        self.assertEqual(e.exception.findings, {"every entity has a title": [(a,)]})
        self.assertEqual(self.rows("SELECT count(*) AS n FROM node")[0]["n"], 0)
        with self.tx(checks=[untitled]) as t:
            t.entity(a); t.value(v, a, "title", "ok")

    def test_write_scoped_check_ignores_unchanged_rows(self):
        old, new, v = ids(3)
        with self.tx() as t:
            t.entity(old)
        scoped = Check("titled", "SELECT id FROM node WHERE kind='entity' AND id IN (SELECT id FROM changed) "
                                 "AND id NOT IN (SELECT row FROM value WHERE field='title')")
        with self.tx(checks=[scoped]) as t:
            t.entity(new); t.value(v, new, "title", "t")

    def test_row_version_guard(self):
        a = str(uuid4())
        with self.tx(at="2026-12-18T00:00:01Z") as t:
            t.entity(a)
        with self.tx() as t:
            t.require(a, "2026-12-18T00:00:01Z")
        with self.assertRaises(Conflict):
            with self.tx() as t:
                t.require(a, "2026-12-17T00:00:00Z")
        with self.assertRaises(Missing):
            with self.tx() as t:
                t.require(str(uuid4()), AT)

    def test_commit_identity_is_single_use(self):
        c = str(uuid4())
        with self.tx(id=c) as t:
            t.entity(str(uuid4()))
        with self.assertRaises(Conflict):
            with self.tx(id=c) as t:
                t.entity(str(uuid4()))

    def test_reads_cannot_write(self):
        with self.db.read() as r:
            with self.assertRaises(sqlite3.OperationalError):
                r.query("INSERT INTO node VALUES ('x','entity','a','a')", ())


class RemovalTests(Base):
    def test_referenced_row_cannot_be_removed(self):
        a, b, r = ids(3)
        with self.tx() as t:
            t.entity(a); t.entity(b); t.relate(r, a, "x", b)
        with self.assertRaises(Conflict):
            with self.tx() as t:
                t.remove(b)
        with self.tx() as t:
            t.remove(r)
            t.remove(b)
        self.assertEqual({x["id"] for x in self.rows("SELECT id FROM node WHERE kind != 'commit'")}, {a})

    def test_removal_is_recorded_in_history(self):
        a, b, r = ids(3)
        with self.tx() as t:
            t.entity(a); t.entity(b); t.relate(r, a, "x", b)
        with self.tx() as t:
            t.remove(r)
        gone = self.rows("SELECT tbl, op, before FROM change WHERE row=? ORDER BY seq", r)
        self.assertIn(("relation", "delete"), {(g["tbl"], g["op"]) for g in gone})
        self.assertTrue(any(b in (g["before"] or "") for g in gone))

    def test_remove_unknown_row(self):
        with self.assertRaises(Missing):
            with self.tx() as t:
                t.remove(str(uuid4()))


class TextTests(Base):
    def setUp(self):
        super().setUp()
        self.adr, self.obs, self.text = ids(3)
        self.segs = ids(5)
        with self.tx() as t:
            t.entity(self.adr); t.entity(self.obs)
            t.text(self.text, [(self.segs[0], "Superseded by "), (self.segs[1], Ref(self.adr)),
                               (self.segs[2], " after "), (self.segs[3], Ref(self.obs)),
                               (self.segs[4], " showed rollback costs about a commit.")])

    def test_render_with_labels(self):
        codes = {self.adr: "ADR-004", self.obs: "OBS-055"}
        with self.db.read() as r:
            self.assertEqual(r.render(self.text, codes.get),
                             "Superseded by ADR-004 after OBS-055 showed rollback costs about a commit.")
            self.assertIn(self.adr, r.render(self.text))

    def test_mentions_are_foreign_keys(self):
        got = self.rows("SELECT text FROM segment WHERE target=?", self.adr)
        self.assertEqual([g["text"] for g in got], [self.text])
        with self.assertRaises(Rejected):
            with self.tx() as t:
                t.text(str(uuid4()), [(str(uuid4()), Ref(str(uuid4())))])
        with self.assertRaises(Conflict):
            with self.tx() as t:
                t.remove(self.adr)

    def test_span_counts_a_reference_as_one_unit(self):
        span = str(uuid4())
        with self.tx() as t:
            t.span(span, self.text, 31, 60)
        with self.db.read() as r:
            self.assertEqual(r.span_text(span, {self.adr: "ADR-004", self.obs: "OBS-055"}.get), "rollback costs about a commit")
            self.assertEqual(r.span_text(span, {self.adr: "A-RENAMED-LABEL"}.get), "rollback costs about a commit")
            self.assertEqual(r.units(self.text), 61)

    def test_span_outside_text_is_refused(self):
        with self.assertRaises(SubstrateError):
            with self.tx() as t:
                t.span(str(uuid4()), self.text, 50, 62)

    def test_text_is_immutable_and_removable_whole(self):
        body, rel, entry = ids(3)
        with self.tx() as t:
            t.entity(entry)
            t.relate(rel, entry, "body", self.text)
        with self.assertRaises(Conflict):
            with self.tx() as t:
                t.remove(self.text)
        with self.tx() as t:
            t.remove(rel)
            t.remove(self.text)
        self.assertEqual(self.rows("SELECT count(*) AS n FROM segment")[0]["n"], 0)

    def test_segment_needs_exactly_one_kind(self):
        with self.assertRaises(SubstrateError):
            with self.tx() as t:
                t.text(str(uuid4()), [(str(uuid4()), 42)])


class BatchTests(Base):
    """SR-14: many commits in one transaction, checked once."""
    def test_commits_in_a_batch_land_together(self):
        a, b, x, y = ids(4)
        with self.db.batch() as batch:
            with batch.commit(id=a, actor="t", message="a", at=AT) as t:
                t.entity(x)
            with batch.commit(id=b, actor="t", message="b", at=AT) as t:
                t.relate(str(uuid4()), y, "cites", x)
                t.entity(y)
        self.assertEqual(len(self.rows("SELECT id FROM commits")), 2)
        self.assertEqual({r["commit_id"] for r in self.rows("SELECT commit_id FROM change")}, {a, b})

    def test_one_failure_refuses_the_whole_batch(self):
        a, x = ids(2)
        with self.assertRaises(Rejected):
            with self.db.batch() as batch:
                with batch.commit(id=a, actor="t", message="a", at=AT) as t:
                    t.entity(x)
                with batch.commit(id=str(uuid4()), actor="t", message="b", at=AT) as t:
                    t.relate(str(uuid4()), x, "cites", str(uuid4()))
        self.assertEqual(self.rows("SELECT id FROM node"), [])

    def test_checks_run_once_over_every_commit(self):
        no_orphans = Check("no orphans", "SELECT n.id FROM changed c JOIN node n ON n.id = c.id "
                                         "WHERE n.kind = 'entity' AND NOT EXISTS (SELECT 1 FROM relation WHERE target = n.id)")
        x, y = ids(2)
        with self.db.batch(checks=[no_orphans]) as batch:
            with batch.commit(id=str(uuid4()), actor="t", message="a", at=AT) as t:
                t.entity(x)
            with batch.commit(id=str(uuid4()), actor="t", message="b", at=AT) as t:
                t.entity(y)
                t.relate(str(uuid4()), y, "cites", x)
                t.relate(str(uuid4()), x, "cites", y)
        with self.assertRaises(Rejected) as caught:
            with self.db.batch(checks=[no_orphans]) as batch:
                with batch.commit(id=str(uuid4()), actor="t", message="c", at=AT) as t:
                    t.entity(str(uuid4()))
        self.assertIn("no orphans", caught.exception.findings)

    def test_applied_reports_existing_commits(self):
        a = str(uuid4())
        with self.tx(id=a):
            pass
        with self.db.batch() as batch:
            self.assertTrue(batch.applied(a))
            self.assertFalse(batch.applied(str(uuid4())))

    def test_a_commit_is_used_once_within_a_batch(self):
        a = str(uuid4())
        with self.assertRaises(Conflict):
            with self.db.batch() as batch:
                with batch.commit(id=a, actor="t", message="a", at=AT):
                    pass
                with batch.commit(id=a, actor="t", message="a", at=AT):
                    pass


if __name__ == "__main__":
    unittest.main()
