# experiments/in-force-conversion/legacy.py
"""Read a legacy Luria checkout for the conversion, and its own verdicts (migration machinery).

The inventory is what the conversion consumes: every document's scheme,
status, path and `superseded_by`, and every resolving citation site. The
oracle is the checkout's working-documents gate
(`.github/scripts/retired_citations.py`), run over Luria's loud citations.
`not_imported` measures the legacy in-force classes the conversion leaves
behind (DEC-012), so the record of what was dropped carries its volume.
Must run from the checkout's root with the luria version that record pins.
"""
import datetime as dt
from pathlib import Path, PurePath
import runpy

from luria import adr_pending, directives, ref_status, reliance, remotes, statuses, view_reads
from luria.adr_index import parse_frontmatter
from luria.config import current

KINDS = {ref_status.DIRECTIVE, ref_status.MENTION_DIRECTIVE}
GATE_SCRIPT = Path(".github") / "scripts" / "retired_citations.py"


def rel(root, path):
    return PurePath(Path(path).resolve().relative_to(root)).as_posix()


def successors(doc, scheme):
    meta, _ = parse_frontmatter(Path(doc.path).read_text(encoding="utf-8"))
    return sorted(statuses.of(meta, scheme).superseded_by)


def inventory(root):
    root = Path(root).resolve()
    docs = ref_status.load_docs()
    result = ref_status.scan()
    schemes = {s.prefix: s for s in current().schemes.values()}
    return {
        "docs": [{"code": d.code, "scheme": d.code.rsplit("-", 1)[0], "status": d.status, "path": rel(root, d.path),
                  "superseded_by": successors(d, schemes.get(d.code.rsplit("-", 1)[0]))} for d in docs.values()],
        "sites": [{"path": rel(root, c.path), "code": c.code, "line": c.line}
                  for sites in result.cited.values() for c in sites],
    }, (docs, result)


def gate_spec(root):
    """The checkout's working-documents gate, or None."""
    path = Path(root) / GATE_SCRIPT
    if not path.exists():
        return None, None
    g = runpy.run_path(str(path))
    return {"name": "retired-in-working-documents", "statuses": sorted(g["RETIRED"]),
            "prefixes": list(g["GATED"])}, g


def oracle(root, docs, result, spec):
    """The legacy gate's verdict: loud citations of a RETIRED entry from a GATED path."""
    root = Path(root).resolve()
    return {(rel(root, c.path), d.code, c.line) for d, loud, _ in ref_status.flagged(result, docs)
            if d.status in spec["statuses"] for c in loud if rel(root, c.path).startswith(tuple(spec["prefixes"]))}


def not_imported(root, docs, result, today=None):
    """Volumes of the legacy in-force classes the conversion does not import, with the reason.

    The last two entries are not in-force classes; they are measured because
    the first slice listed them as unmeasured, and say where they belong."""
    root = Path(root).resolve()
    today = today or dt.date.today()
    anns = [a for a in result.annotations if a.kind in KINDS]
    expired = sum(len(directives.find_expired(p, p.read_text(encoding="utf-8"), KINDS, as_of=today))
                  for p in ref_status.scanned_files() if _readable(p))
    loud = [c for _, sites, _ in ref_status.flagged(result, docs) for c in sites]
    pending_docs = adr_pending.pending()
    pending = sum(1 for d, sites, _ in ref_status.flagged(result, docs) if d.status in ("Proposed", "Deferred", "Draft")
                  for _ in sites)
    return {
        "retired-citations": {"findings": len(loud), "citing_pending_entries": pending,
                              "reason": "mostly citations of pending entries, which are not defects (OBS-038)"},
        "acknowledgements": {"directives": len(anns),
                             "reason": "they excuse the findings of checks not imported; nothing to read them"},
        "stale-directives": {"findings": len(ref_status.stale_annotations(result, docs)),
                             "reason": "about acknowledgements, which are not imported"},
        "expired-directives": {"findings": expired, "reason": "about acknowledgements, which are not imported"},
        "unbounded-acknowledgements": {"findings": len(reliance.unbounded_rows()),
                                       "reason": ("about acknowledgements; reliance on a retired premise is a "
                                                  "candidate designed check once reliance relations are converted")},
        "load-bearing": {"findings": len(reliance.load_bearing_rows(pending_docs)),
                         "threshold": current().load_bearing,
                         "reason": ("a pending entry with many transitive dependents is a real signal: a candidate "
                                    "designed check once reliance relations are converted, which needs transitive "
                                    "paths over relations (WS-022)")},
        "pending-documents": {"documents": len(pending_docs),
                              "reason": "a count of undecided entries, a report rather than a finding"},
        "retired-transclusions": {"findings": len(view_reads.retired_rows(None)),
                                  "reason": "views are not converted; a native view carries its own checks"},
        "inert-status": {"findings": len(statuses.uniform_rows()),
                         "reason": ("guards the legacy citation check against a status that judges nothing; no "
                                    "imported check reads the `active` word")},
        "unresolved-codes": {"codes": len(ref_status.dangling_lines(result, docs, sites=True)),
                             "unresolved_ok": sum(1 for a in result.annotations
                                                  if a.kind == ref_status.DANGLING_DIRECTIVE),
                             "reason": "not an in-force class: dangling citations belong to WS-021"},
        "remote-codes": {**foreign_references(), "reason": (
            "not an in-force class: legacy never judges a foreign entry's standing, and records a foreign code "
            "only when it fails to resolve; foreign citations belong to WS-020 and WS-021")},
    }


def foreign_references():
    """Composed foreign codes in scanned prose, by remote: an upper bound, since the scan
    also blanks `formerly:` and relation fields before reading them."""
    by, unresolved = {}, 0
    for path in ref_status.scanned_files():
        if not _readable(path):
            continue
        raw = path.read_text(encoding="utf-8")
        text = ref_status._blank(raw, [m.span() for m in ref_status.URL_RE.finditer(raw)])
        for ref in remotes.references(text):
            by[ref.remote.prefix] = by.get(ref.remote.prefix, 0) + 1
            unresolved += not remotes.link(ref.remote, ref.tail)
    return {"references": sum(by.values()), "by_remote": dict(sorted(by.items())), "unresolved": unresolved}


def _readable(path):
    try:
        path.read_text(encoding="utf-8")
        return True
    except (OSError, UnicodeDecodeError):
        return False


# ── Planted retired citations, to show both gates see what they should ──

def plan(inputs, spec):
    """Lines to append to one working document: a retired entry with no successor, a superseded one
    whose successor the document does not cite, and a history mention (a superseded entry beside its
    successor), which only the legacy gate flags."""
    docs = {d["code"]: d for d in inputs["docs"]}
    target = sorted({s["path"] for s in inputs["sites"] if s["path"].startswith(tuple(spec["prefixes"]))})[0]
    cited = {s["code"] for s in inputs["sites"] if s["path"] == target}
    retired = sorted(c for c, d in docs.items() if d["status"] in spec["statuses"] and c not in cited)
    bare = [next(c for c in retired if not docs[c]["superseded_by"]),
            next(c for c in retired if docs[c]["superseded_by"] and not set(docs[c]["superseded_by"]) & cited)]
    taken = {s for c in bare for s in docs[c]["superseded_by"]}

    def usable(c):  # its successor is held, live, not yet cited there, and excuses none of the bare ones
        s = (docs[c]["superseded_by"] or [None])[0]
        return (c not in bare and s in docs and docs[s]["status"] not in spec["statuses"]
                and s not in cited and s not in taken)
    history = next(c for c in retired if usable(c))
    lines = [f"Planted retired citation: {c}." for c in bare]
    lines.append(f"Planted history: {history}, superseded by {docs[history]['superseded_by'][0]}.")
    return {"path": target, "lines": lines, "bare": bare, "history": history}


def apply(root, p):
    """Append the plan's lines to its document; returns the (path, code, line) sites they make."""
    path = Path(root) / p["path"]
    text = path.read_text(encoding="utf-8")
    sep = "" if text.endswith("\n") else "\n"
    first = text.count("\n") + (2 if sep else 1)
    path.write_text(text + sep + "\n".join(p["lines"]) + "\n", encoding="utf-8")
    return {"bare": {(p["path"], c, first + i) for i, c in enumerate(p["bare"])},
            "history": (p["path"], p["history"], first + len(p["bare"]))}
