# substrate_sqlite/schema.py
"""Table definitions. Every row has id, created_at and updated_at (SR-2).

Commits are ordered by `at`, which strictly increases; there is no
generation counter. Timestamps are stored as UTC with microseconds
(2026-12-18T01:02:03.000000Z), so text order is time order.

Every referenceable row is registered in `node`, so a relation, a value or a
text reference can point at any row through one foreign key. Foreign keys are
deferred to commit, so rows in one batch may reference each other in any order.
"""

KINDS = ("entity", "relation", "value", "text", "segment", "span", "commit")
TABLES = ("node", "relation", "value", "text", "segment", "span", "commits", "change")
FK = "REFERENCES node(id) DEFERRABLE INITIALLY DEFERRED"
STAMPS = "created_at TEXT NOT NULL, updated_at TEXT NOT NULL"

DDL = f"""
CREATE TABLE IF NOT EXISTS node(
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ({", ".join(repr(k) for k in KINDS)})),
  {STAMPS});

CREATE TABLE IF NOT EXISTS relation(
  id TEXT PRIMARY KEY {FK},
  source TEXT NOT NULL {FK},
  predicate TEXT NOT NULL CHECK (length(predicate) > 0),
  target TEXT NOT NULL {FK},
  position INTEGER,
  {STAMPS});
CREATE INDEX IF NOT EXISTS relation_forward ON relation(predicate, source);
CREATE INDEX IF NOT EXISTS relation_backward ON relation(predicate, target);

CREATE TABLE IF NOT EXISTS value(
  id TEXT PRIMARY KEY {FK},
  row TEXT NOT NULL {FK},
  field TEXT NOT NULL CHECK (length(field) > 0),
  value NOT NULL CHECK (typeof(value) IN ('text', 'integer')),
  {STAMPS});
CREATE INDEX IF NOT EXISTS value_row ON value(row, field);

CREATE TABLE IF NOT EXISTS text(
  id TEXT PRIMARY KEY {FK},
  {STAMPS});

CREATE TABLE IF NOT EXISTS segment(
  id TEXT PRIMARY KEY {FK},
  text TEXT NOT NULL REFERENCES text(id) DEFERRABLE INITIALLY DEFERRED,
  position INTEGER NOT NULL CHECK (position >= 0),
  literal TEXT CHECK (literal IS NULL OR length(literal) > 0),
  target TEXT {FK},
  {STAMPS},
  CHECK ((literal IS NULL) <> (target IS NULL)),
  UNIQUE (text, position));
CREATE INDEX IF NOT EXISTS segment_target ON segment(target);

CREATE TABLE IF NOT EXISTS span(
  id TEXT PRIMARY KEY {FK},
  text TEXT NOT NULL REFERENCES text(id) DEFERRABLE INITIALLY DEFERRED,
  start INTEGER NOT NULL,
  "end" INTEGER NOT NULL,
  {STAMPS},
  CHECK (0 <= start AND start <= "end"));

CREATE TABLE IF NOT EXISTS commits(
  id TEXT PRIMARY KEY {FK},
  actor TEXT NOT NULL,
  message TEXT NOT NULL,
  at TEXT NOT NULL UNIQUE,
  {STAMPS});

CREATE TABLE IF NOT EXISTS change(
  id TEXT PRIMARY KEY,
  commit_id TEXT NOT NULL REFERENCES commits(id) DEFERRABLE INITIALLY DEFERRED,
  seq INTEGER NOT NULL,
  tbl TEXT NOT NULL,
  row TEXT NOT NULL,
  op TEXT NOT NULL CHECK (op IN ('insert', 'delete')),
  before TEXT,
  after TEXT,
  {STAMPS},
  UNIQUE (commit_id, seq));
CREATE INDEX IF NOT EXISTS change_row ON change(row);
"""

# Columns that hold a reference to another row, by table: used to refuse
# removal of a row that is still referenced, with a clear error.
REFERENCES = {
    "relation": ("source", "target"),
    "value": ("row",),
    "segment": ("target",),
    "span": ("text",),
}
