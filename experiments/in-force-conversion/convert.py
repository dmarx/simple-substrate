# experiments/in-force-conversion/convert.py
"""Convert a legacy Luria record's citations into native data, with designed checks (DEC-012).

The conversion does not translate the legacy linter's in-force findings or
the acknowledgements that excuse them (OBS-038: most of them cite pending
entries, which is not a defect). It carries the data, and imports only the
checks the converted record should have:

- each legacy document is an entry with its scheme, code, status and path;
  a scanned file that is not a document is a FILE entry;
- `superseded_by` is a `superseded-by` assertion from the retired entry to
  each successor the record holds;
- each cited (file, code) pair is a `cites` assertion carrying the cited
  lines;
- a file or entry the legacy gate covered by path prefix gets
  `role: working-document`, so the check reads a property, not a path;
- the check `retired-in-working-documents` (blocking): a retired entry cited
  from a working document, unless that document also cites one of the
  entry's successors, which makes the mention history.

Input is a plain inventory (see `legacy.py` for reading it out of a
checkout). No Luria import here.
"""
from uuid import NAMESPACE_URL, uuid5

from luria_sdk.runtime import PREFIX, SCHEME, TITLE, canonical, field, predicate

SOURCE = uuid5(NAMESPACE_URL, "https://github.com/dmarx/nucleation")
CITES, SUCCEEDED = predicate("cites"), predicate("superseded-by")
WORKING = "working-document"


def ident(*parts):
    return uuid5(SOURCE, canonical(list(parts)))


def f(name):
    return "<" + field(name) + ">"


def literal(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


SCHEME_P = "<" + SCHEME + ">"


# ── The designed check ───────────────────────────────────────────────────

def retired_in_working_documents(statuses):
    """A retired entry cited from a working document whose successor that document does not also cite.

    Both halves start from the few working documents. The successor test is a
    MINUS sharing ?from and ?to with the outer pattern: Oxigraph evaluates it
    on its own, so it must be small on its own. On nucleation a FILTER NOT
    EXISTS without that start took 4 s, and this shape 0.08 s (OBS-037)."""
    return (PREFIX + "SELECT ?path ?code ?line WHERE { "
            f'?from {f("role")} {literal(WORKING)} ; {f("path")} ?path . '
            f'?c ss:source ?from ; ss:predicate <{CITES}> ; ss:target ?to ; a ss:Assertion ; {f("line")} ?line . '
            f'?to {f("status")} ?status ; {f("code")} ?code . '
            f'FILTER (?status IN ({", ".join(map(literal, statuses))})) '
            f'MINUS {{ ?from {f("role")} {literal(WORKING)} . '
            f'?h ss:source ?from ; ss:predicate <{CITES}> ; ss:target ?next ; a ss:Assertion . '
            f'?s ss:source ?to ; ss:predicate <{SUCCEEDED}> ; ss:target ?next ; a ss:Assertion . '
            "} }")


# ── Writing the converted record ─────────────────────────────────────────

def batches(seq, n=5000):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def convert(db, inputs, *, gate=None, actor="legacy conversion"):
    """Write the inventory and the designed checks into DB, an empty store. Returns counts."""
    docs = {d["code"]: d for d in inputs["docs"]}
    nodes = {d["path"]: ident("entry", d["code"]) for d in docs.values()}
    files = sorted({x["path"] for x in inputs["sites"]} - set(nodes))
    nodes.update({p: ident("file", p) for p in files})
    prefixes = tuple(gate["prefixes"]) if gate else ()
    working = sorted(p for p in nodes if prefixes and p.startswith(prefixes))
    successions = sorted((c, s) for c, d in docs.items() for s in d.get("superseded_by", ()) if s in docs)
    with db.transaction(actor=actor, message="Legacy documents, other scanned files and successions") as tx:
        for d in docs.values():
            id = tx.create(id=nodes[d["path"]])
            tx.set_values(id, SCHEME, [d["scheme"]])
            for k in ("code", "status", "path"):
                tx.set_values(id, field(k), [d[k]])
        for p in files:
            id = tx.create(id=nodes[p])
            tx.set_values(id, SCHEME, ["FILE"]); tx.set_values(id, field("path"), [p])
        for p in working:
            tx.set_values(nodes[p], field("role"), [WORKING])
        for old, new in successions:
            tx.connect(nodes[docs[old]["path"]], SUCCEEDED, nodes[docs[new]["path"]], id=ident("succession", old, new))
    pairs = {}
    for s in inputs["sites"]:
        if s["code"] in docs:
            pairs.setdefault((s["path"], s["code"]), set()).add(s["line"])
    for chunk in batches(sorted(pairs.items())):
        with db.transaction(actor=actor, message="Citations read out of legacy prose") as tx:
            for (path, code), lines in chunk:
                id = tx.connect(nodes[path], CITES, nodes[docs[code]["path"]], id=ident("cites", path, code))
                tx.set_values(id, field("line"), sorted(lines))
    if gate:
        with db.transaction(actor=actor, message="The designed working-documents gate") as tx:
            id = tx.create(id=ident("check", gate["name"]))
            tx.set_values(id, SCHEME, ["CHECK"]); tx.set_values(id, TITLE, [gate["name"]])
            basis = ("Designed from the legacy record's working-documents gate (DEC-012): its statuses, and its path "
                     "prefixes read once into `role: working-document`. A mention beside the successor is history.")
            for k, v in (("code", gate["name"]), ("query", retired_in_working_documents(gate["statuses"])),
                         ("expect", "empty"), ("severity", "blocking"), ("status", "Active"), ("basis", basis)):
                tx.set_values(id, field(k), [v])
    return {"entries": len(docs), "files": len(files), "working_documents": len(working),
            "successions": len(successions), "citations": len(pairs),
            "cited_lines": sum(map(len, pairs.values()))}


# ── Reading it back ──────────────────────────────────────────────────────

def checks(r):
    """{code: (severity, query)} for the record's Active CHECK entries."""
    rows = r.query(PREFIX + f'SELECT ?code ?severity ?query WHERE {{ ?c {SCHEME_P} "CHECK" ; '
                   f'{f("status")} "Active" ; {f("code")} ?code ; {f("severity")} ?severity ; {f("query")} ?query }}')
    return {row["code"].value: (row["severity"].value, row["query"].value) for row in rows}


def findings(r, query):
    return {(row["path"].value, row["code"].value, int(row["line"].value)) for row in r.query(query)}
