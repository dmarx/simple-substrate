# experiments/in-force-conversion/legacy.py
"""Read a legacy Luria checkout's in-force inventory and its own verdicts (migration machinery).

The inventory is what the conversion consumes: the scheme configuration,
every document's scheme/status/path, every resolving citation site, and
every `inactive-ok`/`mention-ok` directive, expired ones included, with
their scope, lines, `until` and any defect. Luria parses the prose, so
the representation is legacy-faithful by construction; what the parity
run tests is the converted *rule*.

The oracle is Luria's own `retired-citations` result (`ref_status.flagged`)
and, when the checkout has one, its working-documents gate
(`.github/scripts/retired_citations.py`). Must run from the checkout's root
with the luria version that record pins.
"""
import datetime as dt
from pathlib import Path, PurePath
import runpy

from luria import directives, ref_status
from luria.config import current

KINDS = {ref_status.DIRECTIVE, ref_status.MENTION_DIRECTIVE}


def rel(root, path):
    return PurePath(Path(path).resolve().relative_to(root)).as_posix()


def annotation(root, d, codes, problem, kind, today):
    return {"path": rel(root, d.path), "line": d.line, "kind": kind,
            "scope": "file" if d.scope == directives.FILE else d.scope,
            "lines": sorted(d.lines), "codes": sorted(codes), "reason": d.reason,
            "until": d.expires.isoformat() if d.expires else None,
            "problem": problem or (f"bad expiry {d.bad_expiry}" if d.bad_expiry else None)}


def inventory(root, today=None):
    root = Path(root).resolve()
    today = today or dt.date.today()
    docs = ref_status.load_docs()
    result = ref_status.scan()
    config = {s.prefix: {"active": s.active, "also_citable": list(s.also_citable)} for s in current().schemes.values()}
    anns = [annotation(root, a.directive, a.codes, a.problem, a.kind, today)
            for a in result.annotations if a.kind in KINDS]
    # Expired directives are dropped by the legacy scan; the conversion keeps them,
    # and the record's clock decides.
    known = set(docs)
    for path in ref_status.scanned_files():
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for d in directives.find_expired(path, text, KINDS, as_of=today):
            codes, _ = ref_status._codes(" ".join(d.args))
            anns.append(annotation(root, d, codes, None if codes else "names no document code", d.name, today))
    return {
        "as_of": today.isoformat(),
        "config": config,
        "docs": [{"code": d.code, "scheme": d.code.rsplit("-", 1)[0], "status": d.status, "path": rel(root, d.path)}
                 for d in docs.values()],
        "sites": [{"path": rel(root, c.path), "code": c.code, "line": c.line}
                  for sites in result.cited.values() for c in sites],
        "annotations": anns,
    }, (docs, result, known)


def oracle(root, docs, result):
    """Luria's verdicts at the same state: loud retired citations, and the gate if the checkout has one."""
    root = Path(root).resolve()
    rows = ref_status.flagged(result, docs)
    out = {"retired-citations": {(rel(root, c.path), c.code, c.line) for _, loud, _ in rows for c in loud}}
    gate = root / ".github" / "scripts" / "retired_citations.py"
    spec = None
    if gate.exists():
        g = runpy.run_path(str(gate))
        spec = {"name": "retired-in-working-documents", "statuses": sorted(g["RETIRED"]), "prefixes": list(g["GATED"])}
        out[spec["name"]] = {(rel(root, c.path), d.code, c.line) for d, loud, _ in rows
                             if d.status in g["RETIRED"] for c in loud
                             if PurePath(rel(root, c.path)).as_posix().startswith(g["GATED"])}
    return out, spec
