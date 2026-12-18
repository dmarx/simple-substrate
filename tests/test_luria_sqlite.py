# tests/test_luria_sqlite.py
"""Luria's side of the SQLite store: id allocation (SR-3) and mention resolution (SR-9)."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from luria_sqlite import Contribution, Seed, Mention, resolve, segments, code_label, seed_path
from substrate_sqlite import Store, Ref

AT = "2026-12-18T00:00:00Z"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_seed_is_created_once_and_kept(self):
        path = self.root / "seed"
        first = Seed(path).value
        self.assertEqual(Seed(path).value, first)
        self.assertNotEqual(Seed(self.root / "other").value, first)

    def test_contribution_ids_are_distinct_and_survive_reopening(self):
        path = self.root / "seed"
        a = Seed(path).next_contribution()
        b = Seed(path).next_contribution()
        self.assertNotEqual(a.id, b.id)
        self.assertIsInstance(UUID(a.id), UUID)

    def test_contribution_ids_derive_from_seed_and_counter(self):
        path = self.root / "seed"
        seed = Seed(path)
        c = seed.next_contribution()
        self.assertEqual(c.id, Contribution.from_seed(seed.value, 1).id)

    def test_seed_lives_in_each_worktrees_private_git_dir(self):
        repo = self.root / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
        git(repo, "worktree", "add", "-q", str(self.root / "wt"))
        main, linked = seed_path(repo), seed_path(self.root / "wt")
        self.assertNotEqual(main, linked)
        self.assertTrue(main.is_relative_to((repo / ".git").resolve()))
        self.assertTrue(linked.is_relative_to((repo / ".git").resolve()))
        self.assertNotEqual(Seed(main).value, Seed(linked).value)
        self.assertEqual(git(repo, "status", "--porcelain", "--ignored"), "")


class AllocationTests(unittest.TestCase):
    def test_ids_are_a_function_of_contribution_operation_and_index(self):
        c = Contribution(str(uuid4()))
        self.assertEqual(c.allocate(0), Contribution(c.id).allocate(0))
        self.assertEqual(c.allocate(0), c.allocate(0, 0))
        self.assertEqual(len({c.allocate(0, 0), c.allocate(0, 1), c.allocate(1, 0)}), 3)

    def test_distinct_operations_and_indexes_never_collide(self):
        c = Contribution(str(uuid4()))
        got = {c.allocate(op, i) for op in range(20) for i in range(20)}
        self.assertEqual(len(got), 400)

    def test_different_contributions_never_collide(self):
        a, b = Contribution(str(uuid4())), Contribution(str(uuid4()))
        self.assertNotEqual(a.allocate(0), b.allocate(0))

    def test_rejects_bad_positions(self):
        c = Contribution(str(uuid4()))
        for bad in (-1, "0", 1.5, None):
            with self.assertRaises(ValueError):
                c.allocate(bad)

    def test_handles_name_allocated_ids(self):
        c = Contribution(str(uuid4()))
        id = c.allocate(3, handle="new-finding")
        self.assertEqual(c.handles, {"new-finding": id})
        with self.assertRaises(ValueError):
            c.allocate(4, handle="new-finding")

    def test_segment_ids_derive_from_the_text_id(self):
        text = str(uuid4())
        first = segments(text, ["a", Ref(text), "b"])
        self.assertEqual(first, segments(text, ["a", Ref(text), "b"]))
        self.assertEqual([p for _, p in first], ["a", Ref(text), "b"])
        self.assertEqual(len({s for s, _ in first}), 3)


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = Store(Path(self.dir.name) / "record.db")
        self.obs, self.req, self.dup1, self.dup2 = (str(uuid4()) for _ in range(4))
        with self.db.transaction(id=str(uuid4()), actor="t", message="seed", at=AT) as t:
            for row in (self.obs, self.req, self.dup1, self.dup2):
                t.entity(row)
            t.value(str(uuid4()), self.obs, "code", "OBS-056")
            t.value(str(uuid4()), self.req, "code", "REQ-033")
            t.value(str(uuid4()), self.dup1, "code", "DUP-1")
            t.value(str(uuid4()), self.dup2, "code", "DUP-1")

    def tearDown(self):
        self.db.close()
        self.dir.cleanup()

    def resolve(self, text, **kw):
        with self.db.read() as r:
            return resolve(text, r, **kw)

    def test_plain_text_is_one_literal(self):
        self.assertEqual(self.resolve("no mentions here"), (["no mentions here"], []))

    def test_codes_resolve_to_the_row_that_holds_them(self):
        parts, found = self.resolve("See OBS-056 and REQ-033.")
        self.assertEqual(parts, ["See ", Ref(self.obs), " and ", Ref(self.req), "."])
        self.assertEqual([(m.kind, m.outcome, m.target) for m in found],
                         [("code", "resolved", self.obs), ("code", "resolved", self.req)])
        self.assertEqual((found[0].start, found[0].end, found[0].text), (4, 11, "OBS-056"))

    def test_uuids_resolve_when_the_row_exists_in_any_case(self):
        parts, found = self.resolve(f"cites {self.obs.upper()}")
        self.assertEqual(parts, ["cites ", Ref(self.obs)])
        self.assertEqual(found[0].kind, "uuid")

    def test_uuids_of_rows_created_in_the_same_contribution_resolve(self):
        new = str(uuid4())
        parts, found = self.resolve(f"see {new}", created={new})
        self.assertEqual(parts, ["see ", Ref(new)])

    def test_unknown_mentions_stay_literal_and_are_reported(self):
        stranger = str(uuid4())
        parts, found = self.resolve(f"SR-9 and {stranger} and DUP-1")
        self.assertEqual(parts, [f"SR-9 and {stranger} and DUP-1"])
        self.assertEqual([(m.text, m.outcome, m.target) for m in found],
                         [("SR-9", "unknown", None), (stranger, "unknown", None), ("DUP-1", "ambiguous", None)])

    def test_handles_resolve_to_same_contribution_ids(self):
        c = Contribution(str(uuid4()))
        new = c.allocate(0, handle="finding")
        parts, found = self.resolve("per @finding, and mail a@finding.org or @other", handles=c.handles)
        self.assertEqual(parts, ["per ", Ref(new), ", and mail a@finding.org or @other"])
        self.assertEqual([(m.kind, m.outcome) for m in found], [("handle", "resolved"), ("handle", "unknown")])

    def test_codes_inside_words_and_uuids_are_not_mentions(self):
        parts, found = self.resolve(f"xOBS-056 OBS-0567 {self.obs}")
        self.assertEqual(parts, ["xOBS-056 OBS-0567 ", Ref(self.obs)])
        self.assertEqual([m.text for m in found], ["OBS-0567", self.obs])

    def test_resolved_text_round_trips_through_the_store_and_renders_codes(self):
        text = str(uuid4())
        raw = f"See OBS-056 and {self.req}."
        with self.db.transaction(id=str(uuid4()), actor="t", message="text", at=AT) as t:
            parts, _ = resolve(raw, t)
            t.text(text, segments(text, parts))
        with self.db.read() as r:
            self.assertEqual(r.render(text, code_label(r)), "See OBS-056 and REQ-033.")
            self.assertEqual(r.render(text), f"See {self.obs} and {self.req}.")
            mentions = r.query("SELECT target FROM segment WHERE text=? AND target IS NOT NULL ORDER BY position", (text,))
            self.assertEqual([m["target"] for m in mentions], [self.obs, self.req])

    def test_label_falls_back_to_id_when_code_is_missing_or_ambiguous(self):
        with self.db.transaction(id=str(uuid4()), actor="t", message="second code", at=AT) as t:
            t.value(str(uuid4()), self.req, "code", "REQ-034")
        with self.db.read() as r:
            label = code_label(r)
            self.assertEqual(label(self.obs), "OBS-056")
            self.assertEqual(label(self.dup1), "DUP-1")
            self.assertIsNone(label(self.req))
            self.assertIsNone(label(str(uuid4())))


if __name__ == "__main__":
    unittest.main()
