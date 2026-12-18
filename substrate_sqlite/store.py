# substrate_sqlite/store.py
"""One SQLite file, written in checked transactions; reads on a read-only connection.

The store never allocates identity: every insert comes with a UUID from the
caller (ADR-006). A transaction is one BEGIN IMMEDIATE. Checks run once,
against the final state, before COMMIT; deferred foreign keys are verified at
the same point. Any failure rolls the whole transaction back (SR-4, SR-14).
"""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid5

from .schema import DDL, REFERENCES
from .text import Ref, units, render


class SubstrateError(ValueError):
    """Invalid use of the store."""


class Conflict(SubstrateError):
    """The request conflicts with stored state: a duplicate id, a changed row, a referenced row."""


class Missing(SubstrateError):
    """A row the request names does not exist."""


class Rejected(SubstrateError):
    """The transaction failed its checks or foreign keys and was rolled back."""
    def __init__(self, message, findings):
        super().__init__(message)
        self.findings = findings


@dataclass(frozen=True, slots=True)
class Check:
    """A stored rule: a SELECT that must return no rows. It may read the temporary `changed(id)` table."""
    name: str
    sql: str


def uid(value):
    """Canonical UUID text, or SubstrateError: the store never invents one."""
    try:
        return str(UUID(str(value))) if value is not None else _no_id()
    except (ValueError, AttributeError, TypeError):
        raise SubstrateError(f"not a UUID: {value!r}") from None


def _no_id():
    raise SubstrateError("an id is required; the store never allocates one")


def _connect(target, **kw):
    db = sqlite3.connect(target, isolation_level=None, check_same_thread=False, **kw)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


class Reader:
    """Read-only access. `query` runs any SELECT; writes fail on the read-only connection."""
    def __init__(self, db):
        self._db = db

    def query(self, sql, params=()):
        return self._db.execute(sql, params).fetchall()

    def segments(self, text):
        rows = self._db.execute("SELECT literal, target FROM segment WHERE text=? ORDER BY position", (uid(text),)).fetchall()
        if not rows and not self._db.execute("SELECT 1 FROM text WHERE id=?", (uid(text),)).fetchone():
            raise Missing(f"no text {text}")
        return [(r["literal"], r["target"]) for r in rows]

    def render(self, text, label=None):
        return render(units(self.segments(text)), label)

    def units(self, text):
        return len(units(self.segments(text)))

    def span_text(self, span, label=None):
        row = self._db.execute('SELECT text, start, "end" FROM span WHERE id=?', (uid(span),)).fetchone()
        if row is None:
            raise Missing(f"no span {span}")
        return render(units(self.segments(row["text"]))[row["start"]:row["end"]], label)


class Transaction(Reader):
    """Writes for one commit. Use only through Store.transaction() or Batch.commit()."""
    def __init__(self, db, commit, at):
        super().__init__(db)
        self._commit, self._at, self._seq = commit, at, 0

    def _log(self, table, row, op, before=None, after=None):
        self._seq += 1
        self._db.execute("INSERT INTO change VALUES (?,?,?,?,?,?,?,?,?,?)",
                         (str(uuid5(UUID(self._commit), f"change/{self._seq}")), self._commit, self._seq, table, row, op,
                          None if before is None else json.dumps(before, sort_keys=True),
                          None if after is None else json.dumps(after, sort_keys=True), self._at, self._at))
        self._db.execute("INSERT OR IGNORE INTO changed VALUES (?)", (row,))

    def _node(self, id, kind):
        id = uid(id)
        try:
            self._db.execute("INSERT INTO node VALUES (?,?,?,?)", (id, kind, self._at, self._at))
        except sqlite3.IntegrityError:
            raise Conflict(f"id already exists: {id}") from None
        self._log("node", id, "insert", after={"kind": kind})
        return id

    def _insert(self, table, row):
        cols = ", ".join(f'"{c}"' for c in row)
        try:
            self._db.execute(f"INSERT INTO {table} ({cols}, created_at, updated_at) VALUES ({', '.join('?' * len(row))}, ?, ?)",
                             (*row.values(), self._at, self._at))
        except sqlite3.IntegrityError as e:
            raise SubstrateError(f"invalid {table} row: {e}") from None
        self._log(table, row["id"], "insert", after=row)

    def entity(self, id):
        return self._node(id, "entity")

    def relate(self, id, source, predicate, target, position=None):
        id = self._node(id, "relation")
        self._insert("relation", {"id": id, "source": uid(source), "predicate": predicate, "target": uid(target),
                                  "position": position})
        return id

    def value(self, id, row, field, value):
        if type(value) not in (str, int):
            raise SubstrateError(f"values are text or integer, not {type(value).__name__}")
        id = self._node(id, "value")
        self._insert("value", {"id": id, "row": uid(row), "field": field, "value": value})
        return id

    def text(self, id, parts):
        """Write an immutable text from (segment id, str | Ref) pairs, in order."""
        id = self._node(id, "text")
        self._insert("text", {"id": id})
        for position, (segment, part) in enumerate(parts):
            if isinstance(part, Ref):
                literal, target = None, uid(part.target)
            elif isinstance(part, str) and part:
                literal, target = part, None
            else:
                raise SubstrateError(f"a segment is a nonempty string or a Ref, not {part!r}")
            segment = self._node(segment, "segment")
            self._insert("segment", {"id": segment, "text": id, "position": position, "literal": literal, "target": target})
        return id

    def span(self, id, text, start, end):
        if not (type(start) is int and type(end) is int and 0 <= start <= end <= self.units(text)):
            raise SubstrateError(f"span [{start}, {end}) is outside text {text}")
        id = self._node(id, "span")
        self._insert("span", {"id": id, "text": uid(text), "start": start, "end": end})
        return id

    def require(self, id, updated_at):
        """Row-version guard (SR-15): refuse if the row changed since the author read it."""
        row = self._db.execute("SELECT updated_at FROM node WHERE id=?", (uid(id),)).fetchone()
        if row is None:
            raise Missing(f"no row {id}")
        if row["updated_at"] != updated_at:
            raise Conflict(f"row {id} changed: read at {updated_at}, now {row['updated_at']}")

    def _referenced_by(self, id):
        for table, columns in REFERENCES.items():
            for column in columns:
                hit = self._db.execute(f"SELECT id FROM {table} WHERE {column}=? LIMIT 1", (id,)).fetchone()
                if hit:
                    return table, hit["id"]
        return None

    def remove(self, id):
        """Garbage-collect a row; refused while anything references it (SR-2). A text goes with its segments."""
        id = uid(id)
        node = self._db.execute("SELECT kind FROM node WHERE id=?", (id,)).fetchone()
        if node is None:
            raise Missing(f"no row {id}")
        if node["kind"] in ("segment", "commit"):
            raise SubstrateError(f"a {node['kind']} is not removed on its own")
        segments = [r["id"] for r in self._db.execute("SELECT id FROM segment WHERE text=?", (id,))]
        for row in (id, *segments):
            hit = self._referenced_by(row)
            if hit:
                raise Conflict(f"{row} is still referenced by {hit[0]} {hit[1]}")
        for segment in segments:
            self._delete("segment", segment)
        self._delete(node["kind"], id)

    def _delete(self, kind, id):
        table = None if kind == "entity" else kind
        if table:
            before = dict(self._db.execute(f"SELECT * FROM {table} WHERE id=?", (id,)).fetchone())
            self._db.execute(f"DELETE FROM {table} WHERE id=?", (id,))
            self._log(table, id, "delete", before=before)
        before = dict(self._db.execute("SELECT * FROM node WHERE id=?", (id,)).fetchone())
        self._db.execute("DELETE FROM node WHERE id=?", (id,))
        self._log("node", id, "delete", before=before)


class Store:
    """The record: one SQLite file."""
    def __init__(self, path):
        self.path = Path(path)
        self._db = _connect(str(self.path))
        self._db.executescript(DDL)

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def read(self):
        db = _connect(f"file:{self.path}?mode=ro", uri=True)
        try:
            yield Reader(db)
        finally:
            db.close()

    @contextmanager
    def batch(self, checks=()):
        """Many commits in one SQLite transaction (SR-14). Foreign keys and checks are verified once, at the end;
        any failure rolls back every commit in the batch."""
        db = self._db
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("CREATE TEMP TABLE IF NOT EXISTS changed(id TEXT PRIMARY KEY)")
            db.execute("DELETE FROM changed")
            yield Batch(db)
            missing = db.execute("PRAGMA foreign_key_check").fetchall()
            if missing:
                raise Rejected("foreign key violation", {"foreign key": [tuple(r) for r in missing]})
            findings = {}
            for check in checks:
                rows = db.execute(check.sql).fetchall()
                if rows:
                    findings[check.name] = [tuple(r) for r in rows]
            if findings:
                raise Rejected(f"failed checks: {', '.join(findings)}", findings)
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise

    @contextmanager
    def transaction(self, *, id, actor, message, at, checks=()):
        """A batch of one commit."""
        with self.batch(checks) as batch:
            with batch.commit(id=id, actor=actor, message=message, at=at) as tx:
                yield tx


class Batch:
    """An open batch. Use only through Store.batch()."""
    def __init__(self, db):
        self._db = db

    def applied(self, id):
        """Whether a commit with this id is already in the store (or earlier in this batch)."""
        return self._db.execute("SELECT 1 FROM commits WHERE id=?", (uid(id),)).fetchone() is not None

    @contextmanager
    def commit(self, *, id, actor, message, at):
        """One commit. id comes from the author (Luria); `at` is the one timestamp every row it writes takes."""
        id = uid(id)
        if not (actor and message and at):
            raise SubstrateError("actor, message and at are required")
        if self._db.execute("SELECT 1 FROM node WHERE id=?", (id,)).fetchone():
            raise Conflict(f"commit identity already used: {id}")
        self._db.execute("INSERT INTO node VALUES (?,?,?,?)", (id, "commit", at, at))
        self._db.execute("INSERT INTO commits VALUES (?,?,?,?,?,?)", (id, actor, message, at, at, at))
        yield Transaction(self._db, id, at)
