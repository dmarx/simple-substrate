# experiments/path-queries/duckdb_arm.py
"""Arm A3: the assertion table in DuckDB, walks as recursive CTEs (WS-022).

`UNION` (not `UNION ALL`) in a recursive CTE discards rows already
produced, so a walk terminates on a cycle. `argued_from` is a join inside
the CTE's base case, not materialised data.
"""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from corpus import LINES, RELIANCE, SUPERSESSION


def sql_list(fields):
    return ", ".join(f"'{f}'" for f in fields)


class A3:
    name = "A3-duckdb-recursive-cte"

    def __init__(self, corpus):
        self.db = duckdb.connect()
        self.db.execute("CREATE TABLE docs(code VARCHAR PRIMARY KEY, scheme VARCHAR, status VARCHAR)")
        self.db.execute("CREATE TABLE a(id VARCHAR, s VARCHAR, f VARCHAR, t VARCHAR, live BOOLEAN)")
        with TemporaryDirectory() as tmp:  # bulk COPY; row-by-row executemany took 552 s at 100x
            self.copy(Path(tmp) / "docs.csv", "docs", ((c, s, st) for c, (s, st) in corpus.docs.items()))
            self.copy(Path(tmp) / "a.csv", "a", corpus.assertions)

    def copy(self, path, table, rows):
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        self.db.execute(f"COPY {table} FROM '{path}' (HEADER false)")

    def walk(self, base, select="SELECT x, y FROM r"):
        return self.db.execute(f"""WITH RECURSIVE e(s, t) AS ({base}),
            r(x, y) AS (SELECT s, t FROM e UNION SELECT r.x, e.t FROM r JOIN e ON r.y = e.s)
            {select}""").fetchall()

    def edges(self, fields):
        return f"SELECT DISTINCT s, t FROM a WHERE live AND f IN ({sql_list(fields)})"

    def run(self, feature):
        if feature == "F1-supersession":
            return set(self.walk(self.edges(SUPERSESSION)))
        if feature == "F2-reliance":
            base = self.edges(RELIANCE) + " AND s <> t"
            return dict(self.walk(base, "SELECT y, count(DISTINCT x) FROM r WHERE x <> y GROUP BY y"))
        if feature == "F3-lines":
            return set(self.walk(self.edges(LINES)))
        if feature == "F4-argument":
            base = """SELECT a.s, a.t FROM a JOIN docs x ON x.code = a.s JOIN docs y ON y.code = a.t
                WHERE a.live AND a.f = 'rests_on' AND x.scheme = 'CLAIM' AND y.scheme = 'CLAIM'
                UNION
                SELECT k.t, r.t FROM a k JOIN a r ON r.s = k.s AND r.f = 'rests_on' AND r.live
                JOIN docs g ON g.code = k.s JOIN docs x ON x.code = k.t JOIN docs y ON y.code = r.t
                WHERE k.live AND k.f = 'concludes' AND g.scheme = 'ARG' AND g.status <> 'Rejected'
                AND x.scheme = 'CLAIM' AND y.scheme = 'CLAIM'"""
            return set(self.walk(base))
        raise KeyError(feature)
