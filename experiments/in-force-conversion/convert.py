# experiments/in-force-conversion/convert.py
"""Convert legacy Luria "in force" semantics into native data and native checks.

Legacy Luria decides, per scheme, which statuses are "in force" (`active`)
or citable anyway (`also_citable`), scans prose for cited codes, and excuses
a citation with an `inactive-ok` or `mention-ok` directive, optionally until
a date. Its `retired-citations` warning is the result. Here the converted
record holds the inputs as data and the rule as a native check (DEC-011):

- each legacy document is an entry with its scheme, code, status and path;
  a scanned file that is not a document is a FILE entry;
- each cited (file, code) pair is a `cites` assertion carrying the cited
  lines;
- each directive is an ACKNOWLEDGEMENT entry: kind, scope, lines, reason,
  `until`, any defect, `in` the file it sits in, `names` the entries it names;
- the record's clock is a CLOCK entry, so expiry is read against data
  rather than the wall clock, and replay stays deterministic;
- citability is the check's own query, generated once from the legacy
  configuration and thereafter the record's to change.

Input is a plain inventory (see `legacy.py` for reading it out of a
checkout). No Luria import here.
"""
from uuid import NAMESPACE_URL, uuid5

from luria_sdk.runtime import PREFIX, SCHEME, TITLE, canonical, field, predicate

SOURCE = uuid5(NAMESPACE_URL, "https://github.com/dmarx/nucleation")
CITES, IN, NAMES = predicate("cites"), predicate("in"), predicate("names")
EXCUSING = ("inactive-ok", "mention-ok")


def ident(*parts):
    return uuid5(SOURCE, canonical(list(parts)))


def f(name):
    return "<" + field(name) + ">"


def literal(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


# ── Checks, as queries the converted record owns ─────────────────────────

def excused():
    """Subtract every (citing file, cited entry, line) that a usable, unexpired acknowledgement covers.

    Two MINUS blocks, one per scope, each self-contained and ordered from the
    acknowledgements outward. Oxigraph evaluates patterns in the order written
    and evaluates a UNION or MINUS group on its own before joining it, so a
    per-row FILTER NOT EXISTS or a UNION inside the group did not finish on
    nucleation."""
    usable = (f'?k {SCHEME_P} "ACKNOWLEDGEMENT" ; {f("kind")} ?kind . '
              f'FILTER (?kind IN ({", ".join(map(literal, EXCUSING))})) '
              f'FILTER NOT EXISTS {{ ?k {f("problem")} ?problem }} '
              f'?clock {SCHEME_P} "CLOCK" ; {f("as_of")} ?today . '
              f'OPTIONAL {{ ?k {f("until")} ?until }} FILTER (!BOUND(?until) || ?until >= ?today) '
              f'?i ss:source ?k ; ss:predicate <{IN}> ; ss:target ?from ; a ss:Assertion . '
              f'?n ss:source ?k ; ss:predicate <{NAMES}> ; ss:target ?to ; a ss:Assertion . ')
    whole_file = (f'?k {f("scope")} "file" . ?x ss:source ?from ; ss:predicate <{CITES}> ; ss:target ?to ; '
                  f'a ss:Assertion ; {f("line")} ?line . ')
    some_lines = f'?k {f("line")} ?line . '
    return f"MINUS {{ {usable}{whole_file}}} MINUS {{ {usable}{some_lines}}}"


SCHEME_P = "<" + SCHEME + ">"
# The cited entry first, so a status filter placed right after it prunes before the citations are joined.
CITED = f'?to {SCHEME_P} ?scheme ; {f("status")} ?status ; {f("code")} ?code . '
CITING = (f'?c ss:target ?to ; ss:predicate <{CITES}> ; ss:source ?from ; a ss:Assertion ; {f("line")} ?line . '
          f'?from {f("path")} ?path . ')


def retired_citations(config):
    """Legacy `retired-citations`: a citation of an entry whose status its scheme does not make citable."""
    pairs = sorted(f"{s} {w}" for s, c in config.items() for w in [c["active"], *c.get("also_citable", [])])
    return (PREFIX + "SELECT ?path ?code ?line WHERE { " + CITED
            + f'FILTER (CONCAT(?scheme, " ", ?status) NOT IN ({", ".join(map(literal, pairs))})) '
            + CITING + excused() + " }")


def gated(statuses, prefixes):
    """A local gate: unacknowledged citations of entries in STATUSES from files under PREFIXES."""
    starts = " || ".join(f"STRSTARTS(?path, {literal(p)})" for p in prefixes)
    return (PREFIX + "SELECT ?path ?code ?line WHERE { " + CITED
            + f'FILTER (?status IN ({", ".join(map(literal, statuses))})) ' + CITING
            + f'FILTER ({starts}) ' + excused() + " }")


# ── Writing the converted record ─────────────────────────────────────────

def batches(seq, n=5000):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def convert(db, inputs, *, gate=None, actor="in-force conversion"):
    """Write the inventory and the checks into DB, an empty store. Returns counts."""
    docs = {d["code"]: d for d in inputs["docs"]}
    nodes = {d["path"]: ident("entry", d["code"]) for d in docs.values()}
    files = sorted({x["path"] for x in inputs["sites"] + inputs["annotations"]} - set(nodes))
    nodes.update({p: ident("file", p) for p in files})
    with db.transaction(actor=actor, message="Legacy documents, other scanned files and the record clock") as tx:
        for d in docs.values():
            id = tx.create(id=nodes[d["path"]])
            tx.set_values(id, SCHEME, [d["scheme"]])
            for k in ("code", "status", "path"):
                tx.set_values(id, field(k), [d[k]])
        for p in files:
            id = tx.create(id=nodes[p])
            tx.set_values(id, SCHEME, ["FILE"]); tx.set_values(id, field("path"), [p])
        clock = tx.create(id=ident("clock"))
        tx.set_values(clock, SCHEME, ["CLOCK"]); tx.set_values(clock, field("as_of"), [inputs["as_of"]])
    pairs = {}
    for s in inputs["sites"]:
        if s["code"] in docs:
            pairs.setdefault((s["path"], s["code"]), set()).add(s["line"])
    for chunk in batches(sorted(pairs.items())):
        with db.transaction(actor=actor, message="Citations read out of legacy prose") as tx:
            for (path, code), lines in chunk:
                id = tx.connect(nodes[path], CITES, nodes[docs[code]["path"]], id=ident("cites", path, code))
                tx.set_values(id, field("line"), sorted(lines))
    for chunk in batches(list(enumerate(inputs["annotations"])), 2000):
        with db.transaction(actor=actor, message="Legacy acknowledgements as data") as tx:
            for i, a in chunk:
                id = tx.create(id=ident("ack", a["path"], a["line"], a["kind"], i))
                tx.set_values(id, SCHEME, ["ACKNOWLEDGEMENT"])
                tx.set_values(id, field("kind"), [a["kind"]]); tx.set_values(id, field("scope"), [a["scope"]])
                if a["scope"] != "file":
                    tx.set_values(id, field("line"), sorted(a["lines"]))
                for k in ("reason", "until", "problem"):
                    if a.get(k):
                        tx.set_values(id, field(k), [str(a[k])])
                tx.set_values(id, field("names_code"), sorted(a["codes"]))
                tx.connect(id, IN, nodes[a["path"]], id=ident("ack-in", i))
                for c in sorted(set(a["codes"]) & set(docs)):
                    tx.connect(id, NAMES, nodes[docs[c]["path"]], id=ident("ack-names", i, c))
    checks = {"retired-citations": ("advisory", retired_citations(inputs["config"]),
                                    "Converted from the legacy `retired-citations` warning and the scheme "
                                    "configuration's `active` and `also_citable` words (DEC-011).")}
    if gate:
        checks[gate["name"]] = ("blocking", gated(gate["statuses"], gate["prefixes"]),
                                "Converted from a gate the legacy record kept outside its linter.")
    with db.transaction(actor=actor, message="Native checks replacing the legacy in-force rules") as tx:
        for name, (severity, query, basis) in checks.items():
            id = tx.create(id=ident("check", name))
            tx.set_values(id, SCHEME, ["CHECK"]); tx.set_values(id, TITLE, [name])
            for k, v in (("code", name), ("query", query), ("expect", "empty"), ("severity", severity),
                         ("status", "Active"), ("basis", basis)):
                tx.set_values(id, field(k), [v])
    return {"entries": len(docs), "files": len(files), "citations": len(pairs),
            "cited_lines": sum(map(len, pairs.values())), "acknowledgements": len(inputs["annotations"])}


# ── Reading it back ──────────────────────────────────────────────────────

def checks(r):
    """{code: query} for the record's Active CHECK entries."""
    rows = r.query(PREFIX + f'SELECT ?code ?query WHERE {{ ?c {SCHEME_P} "CHECK" ; {f("status")} "Active" ; '
                   f'{f("code")} ?code ; {f("query")} ?query }}')
    return {row["code"].value: row["query"].value for row in rows}


def findings(r, query):
    return {(row["path"].value, row["code"].value, int(row["line"].value)) for row in r.query(query)}
