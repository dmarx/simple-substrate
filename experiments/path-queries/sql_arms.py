# experiments/path-queries/sql_arms.py
"""Arm A3: the assertion table in SQL, walks as recursive CTEs (WS-022).

Two engines run the same SQL: DuckDB (embedded, columnar) and SQLite
(embedded, row store; Python's standard library). `UNION` (not `UNION
ALL`) in a recursive CTE discards rows already produced, so a walk
terminates on a cycle. `argued_from` is a join inside the CTE's base case,
not materialised data. A checked write is the engine's own transaction:
`BEGIN`, the writes, the check queries, then `COMMIT` or `ROLLBACK`.
"""
import csv
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

import duckdb

from corpus import LINES, RELIANCE, SUPERSESSION

ARGUED_FROM = """SELECT k.t, r.t FROM a k JOIN a r ON r.s = k.s AND r.f = 'rests_on' AND r.live
    JOIN docs g ON g.code = k.s JOIN docs x ON x.code = k.t JOIN docs y ON y.code = r.t
    WHERE k.live AND k.f = 'concludes' AND g.scheme = 'ARG' AND g.status <> 'Rejected'
    AND x.scheme = 'CLAIM' AND y.scheme = 'CLAIM'"""
CLAIM_RESTS = """SELECT a.s, a.t FROM a JOIN docs x ON x.code = a.s JOIN docs y ON y.code = a.t
    WHERE a.live AND a.f = 'rests_on' AND x.scheme = 'CLAIM' AND y.scheme = 'CLAIM'"""


def sql_list(fields):
    return ", ".join(f"'{f}'" for f in fields)


def edges(fields):
    return f"SELECT DISTINCT s, t FROM a WHERE live AND f IN ({sql_list(fields)})"


def walk_sql(base, select="SELECT x, y FROM r"):
    return f"""WITH RECURSIVE e(s, t) AS ({base}),
        r(x, y) AS (SELECT s, t FROM e UNION SELECT r.x, e.t FROM r JOIN e ON r.y = e.s)
        {select}"""


CYCLE = walk_sql(edges(SUPERSESSION), "SELECT count(*) FROM r WHERE x = y")
# The same check scoped to the write: from each new supersession's target, can its source be reached?
SCOPED_CYCLE = """WITH RECURSIVE r(goal, x) AS (SELECT s, t FROM pending
    UNION SELECT r.goal, a.t FROM r JOIN a ON a.s = r.x AND a.f = 'superseded_by' AND a.live)
    SELECT count(*) FROM r WHERE x = goal"""


class SqlArm:
    name = ""
    db = None
    scoped = False  # scoped variants record a write's new supersessions in `pending` and check only those

    def rows(self, text, params=()):
        return self.db.execute(text, params).fetchall()

    def run(self, feature):
        if feature == "F1-supersession":
            return set(self.rows(walk_sql(edges(SUPERSESSION))))
        if feature == "F2-reliance":
            base = edges(RELIANCE) + " AND s <> t"
            return dict(self.rows(walk_sql(base, "SELECT y, count(DISTINCT x) FROM r WHERE x <> y GROUP BY y")))
        if feature == "F3-lines":
            return set(self.rows(walk_sql(edges(LINES))))
        if feature == "F4-argument":
            return set(self.rows(walk_sql(CLAIM_RESTS + " UNION " + ARGUED_FROM)))
        raise KeyError(feature)

    def checked(self, statements):
        """Run (sql, params) pairs in one transaction; commit only if no supersession cycle results."""
        self.db.execute("BEGIN")
        try:
            if self.scoped:
                self.db.execute("DELETE FROM pending")
            for sql, params in statements:
                self.db.execute(sql, params)
            ok = self.rows(SCOPED_CYCLE if self.scoped else CYCLE)[0][0] == 0
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT" if ok else "ROLLBACK")
        return ok

    def connect(self, ident, s, f, t):
        statements = [("INSERT INTO a VALUES (?, ?, ?, ?, ?)", (ident, s, f, t, True))]
        if self.scoped and f in SUPERSESSION:
            statements.append(("INSERT INTO pending VALUES (?, ?)", (s, t)))
        return self.checked(statements)

    def retire(self, ident):
        return self.checked([("UPDATE a SET live = false WHERE id = ?", (ident,))])

    def set_status(self, code, status):
        return self.checked([("UPDATE docs SET status = ? WHERE code = ?", (status, code))])

    def canonical(self):
        """Every row, sorted, as text: the input a digest of this arm would hash."""
        docs = self.rows("SELECT code, scheme, status FROM docs ORDER BY code")
        rows = self.rows("SELECT id, s, f, t, live FROM a ORDER BY id")
        return "\n".join("\t".join(str(v) for v in r) for r in docs + [(*r[:4], int(r[4])) for r in rows]) + "\n"


class A3(SqlArm):
    name = "A3-duckdb-recursive-cte"

    def __init__(self, corpus):
        self.db = duckdb.connect()
        self.db.execute("CREATE TABLE docs(code VARCHAR PRIMARY KEY, scheme VARCHAR, status VARCHAR)")
        self.db.execute("CREATE TABLE a(id VARCHAR, s VARCHAR, f VARCHAR, t VARCHAR, live BOOLEAN)")
        with TemporaryDirectory() as tmp:  # bulk COPY; row-by-row executemany took 552 s at 100x
            self.copy(Path(tmp) / "docs.csv", "docs", ((c, s, st) for c, (s, st) in corpus.docs.items()))
            self.copy(Path(tmp) / "a.csv", "a", corpus.assertions)
        self.db.execute("CREATE TABLE pending(s VARCHAR, t VARCHAR)")

    def copy(self, path, table, rows):
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        self.db.execute(f"COPY {table} FROM '{path}' (HEADER false)")


class A3SQLite(SqlArm):
    name = "A3-sqlite-recursive-cte"

    def __init__(self, corpus):
        self.db = sqlite3.connect(":memory:", isolation_level=None)  # explicit BEGIN/COMMIT
        self.db.execute("CREATE TABLE docs(code TEXT PRIMARY KEY, scheme TEXT, status TEXT)")
        self.db.execute("CREATE TABLE a(id TEXT PRIMARY KEY, s TEXT, f TEXT, t TEXT, live INTEGER)")
        self.db.executemany("INSERT INTO docs VALUES (?, ?, ?)", ((c, s, st) for c, (s, st) in corpus.docs.items()))
        self.db.executemany("INSERT INTO a VALUES (?, ?, ?, ?, ?)", corpus.assertions)
        self.db.execute("CREATE INDEX a_f_s ON a(f, s)")
        self.db.execute("CREATE INDEX a_s ON a(s)")
        self.db.execute("CREATE TABLE pending(s TEXT, t TEXT)")


class A3Scoped(A3):
    name = "A3-duckdb-recursive-cte-scoped-check"
    scoped = True


class A3SQLiteScoped(A3SQLite):
    name = "A3-sqlite-recursive-cte-scoped-check"
    scoped = True


SQL_ARMS = (A3, A3SQLite)
SQL_SCOPED = (A3Scoped, A3SQLiteScoped)  # writes only: reads are A3's
