# experiments/path-queries/not_exists.py
"""Time FILTER NOT EXISTS against OPTIONAL/!BOUND on a published record.

For every profile check and every CHECK entry whose query uses FILTER NOT
EXISTS, time it as written and rewritten to OPTIONAL { ... } FILTER(!BOUND(?v)),
where ?v is the first variable the inner pattern binds that the outer pattern
does not. Then retire some body references and evidence assertions, and confirm
both forms return the same rows. Only the simple form `FILTER NOT EXISTS { P }`
is rewritten; a query with nested braces inside P is reported and skipped.

    python experiments/path-queries/not_exists.py --record project-record --output results/not-exists.json
"""
import argparse, json, re, statistics, time
from pathlib import Path
from pyoxigraph import Store, RdfFormat

PREFIX = "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "
NE = re.compile(r"FILTER\s*\(?\s*NOT\s+EXISTS\s*\{([^{}]*)\}\s*\)?", re.I)
VAR = re.compile(r"\?(\w+)")
PROFILE = "urn:simple-substrate:v3:entity/1c8ebafa-c9df-47e4-a2df-d0353a69aac7"
DEFINITION = "urn:luria:surface:v1:definition"
# Planted violations: retire every body reference whose IRI ends in 7, and
# every evidence assertion whose IRI ends in 0-7.
PLANT = [PREFIX + "DELETE { ?r a ss:MaterialReference } INSERT { ?r a ss:RetiredMaterialReference } "
         "WHERE { ?r a ss:MaterialReference ; ss:role sf:body . FILTER(STRENDS(STR(?r),'7')) }",
         PREFIX + "DELETE { ?a a ss:Assertion } INSERT { ?a a ss:RetiredAssertion } "
         "WHERE { ?a a ss:Assertion ; ss:predicate <urn:luria:surface:v1:relation/evidence> . "
         "FILTER(REGEX(STR(?a),'[0-7]$')) }"]


def rewrite(query):
    """OPTIONAL/!BOUND form of a single simple FILTER NOT EXISTS, or None."""
    m = NE.search(query)
    if not m or len(NE.findall(query)) != 1:return None
    outer = set(VAR.findall(query[:m.start()]))
    fresh = [v for v in VAR.findall(m.group(1)) if v not in outer]
    if not fresh:return None
    return query[:m.start()] + "OPTIONAL {" + m.group(1) + "} FILTER(!BOUND(?" + fresh[0] + "))" + query[m.end():]


def rows(store, query):
    r = store.query(query)
    return r if isinstance(r, bool) else sorted(tuple(str(v) for v in row) for row in r)


def timed(store, query, reps):
    out = []
    for _ in range(reps):
        t = time.perf_counter(); rows(store, query); out.append((time.perf_counter() - t) * 1000)
    return statistics.median(out)


def checks(store):
    """Checks a transaction runs: the installed profile's checks, then CHECK entries.

    The installed profile is the one in the graph. project-record/profile.json
    is a genesis file and still lists checks that were nativized long ago.
    """
    rows = list(store.query("SELECT ?d WHERE { <" + PROFILE + "> <" + DEFINITION + "> ?d }"))
    assert len(rows) == 1, "missing or ambiguous installed profile"
    profile = json.loads(rows[0]["d"].value)
    found = [("profile:" + c["name"], c["query"]) for c in profile.get("checks", [])]
    q = ("SELECT ?id ?q ?st WHERE { ?id <urn:luria:surface:v1:field/query> ?q ; "
         "<urn:luria:surface:v1:field/status> ?st }")
    found += [("CHECK:" + str(r["id"].value).rsplit("/", 1)[-1] + ":" + r["st"].value, r["q"].value)
              for r in store.query(q)]
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", type=Path, required=True)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args()
    store = Store()
    store.bulk_load(path=str(a.record / "baseline/base.nq"), format=RdfFormat.N_QUADS)
    found = checks(store)
    pairs = [(n, q, rewrite(q)) for n, q in found if NE.search(q)]
    out = {"record_quads": len(store), "checks": []}
    for n, q, r in pairs:
        e = {"check": n, "not_exists_ms": round(timed(store, q, a.reps), 2)}
        if r is None:e["skipped"] = "not a single simple FILTER NOT EXISTS"
        else:e["optional_ms"] = round(timed(store, r, a.reps), 2)
        out["checks"].append(e)
    for u in PLANT:store.update(u)
    same = True
    for e, (n, q, r) in zip(out["checks"], pairs):
        if r is None:continue
        x, y = rows(store, q), rows(store, r)
        e["planted_rows"] = len(x) if not isinstance(x, bool) else x
        e["same_rows"] = x == y
        same &= x == y
    out["all_same"] = same
    for e in out["checks"]:
        print(f"{e['not_exists_ms']:8.2f} ms -> {e.get('optional_ms', float('nan')):7.2f} ms  "
              f"rows={e.get('planted_rows', '-')} same={e.get('same_rows', '-')}  {e['check']}")
    print("ALL SAME" if same else "MISMATCH")
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(out, indent=2) + "\n")
    raise SystemExit(0 if same else 1)


if __name__ == "__main__":
    main()
