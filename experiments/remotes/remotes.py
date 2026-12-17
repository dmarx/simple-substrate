# experiments/remotes/remotes.py
"""Remote records cited by identity, pinned and resolved offline (WS-020, first slice).

A record registers each remote it cites as a native REMOTE entry
(remote-scheme.json): a name, the repository, the layout, the record's path
in that repository and the pinned commit, with standing (Active or Retired).
Material cites a foreign entry with a token, `[[SDK:<uuid>]]` for a native
remote or `[[NUC:QUESTION-285]]` for a file-based one. A committed lock
(`remotes.lock.json`) records, for every cited entry, what was found at the
pin.

Layouts: `luria-native` (layout_native.py), a published native record, is the
model; `luria-files` (layout_files.py), upstream Luria's file layout, is
migration machinery for citing records that are still file-based.

The adapter reads remotes and citing text from the record's published state
(`baseline/base.nq`). Only `lock` and `refresh` read a remote, and only from a
local mirror the caller supplies; `check` reads nothing but the record, the
lock and any extra citing text, so CI and an offline checkout answer the same
way. Moving a pin is an ordinary filing (`move-remote-pin`): `refresh` reports
what changed for each cited entry and the inputs for that filing, and rewrites
the lock only with `--acknowledge`. Until the filing lands, `check` reports
`pin-moved`. No network access, no authority over the remote, no cross-record
query.
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ENTITY, Unresolved, checked_commit, current_state, fields_by_subject, is_descendant, require  # noqa: E402,F401
import layout_files  # noqa: E402
import layout_native  # noqa: E402

LAYOUTS = {"luria-native": layout_native, "luria-files": layout_files}
TOKEN = re.compile(r"\[\[([A-Z][A-Z0-9]*):([^\[\]\s]+)\]\]")


# ── Remotes registered in the citing record ──────────────────────────────

def state(record):
    return current_state((Path(record) / "baseline" / "base.nq").read_bytes())


def declared(record):
    """Active REMOTE entries, as {"remotes": {name: {entry, repository, layout, path, commit}}}."""
    out = {}
    for subject, f in sorted(fields_by_subject(state(record)).items()):
        if f.get("scheme") != ["REMOTE"] or f.get("status") != ["Active"]:
            continue
        require(subject.startswith(ENTITY), f"{subject}: not an entity")
        one = {k: (f.get(k) or [None])[0] for k in ("name", "repository", "layout", "path", "pin")}
        require(one["name"] not in out, f"{one['name']}: registered twice")
        out[one["name"]] = {"entry": subject[len(ENTITY):], "repository": one["repository"],
                            "layout": one["layout"], "path": one["path"], "commit": one["pin"]}
    return {"remotes": out}


def citations(texts, manifest):
    names = set(manifest["remotes"])
    return {(r, c) for t in texts for r, c in TOKEN.findall(t) if r in names}


# ── Lock, check, refresh ─────────────────────────────────────────────────

def build_lock(mirrors, manifest, cited, pins=None):
    lock = {}
    for name, spec in sorted(manifest["remotes"].items()):
        layout = LAYOUTS.get(spec.get("layout"))
        require(layout is not None, f"{name}: unsupported layout {spec.get('layout')!r}")
        commit = (pins or {}).get(name, spec["commit"])
        codes = sorted(c for r, c in cited if r == name)
        if not codes:
            lock[name] = {"commit": commit, "entries": {}}
            continue
        require(name in mirrors, f"{name}: no local mirror supplied")
        repo = mirrors[name]
        checked_commit(repo, commit)
        ctx = layout.prepare(repo, commit, spec)
        lock[name] = {"commit": commit, **layout.pinned(ctx),
                      "entries": {c: layout.resolve(ctx, c) for c in codes}}
    return lock


def check(manifest, lock, cited):
    """Offline findings: unlocked citations, moved pins, cited entries not in force."""
    findings = []
    for name, spec in sorted(manifest["remotes"].items()):
        held = lock.get(name)
        if held is None:
            findings += [{"kind": "unlocked", "remote": name, "code": c} for r, c in sorted(cited) if r == name]
            continue
        if held["commit"] != spec["commit"]:
            findings.append({"kind": "pin-moved", "remote": name, "code": None,
                             "detail": f"record pins {spec['commit']} but lock {held['commit']}"})
        for r, c in sorted(cited):
            if r != name:
                continue
            e = held["entries"].get(c)
            if e is None:
                findings.append({"kind": "unlocked", "remote": name, "code": c})
            elif e["in_force"] is False:
                findings.append({"kind": "not-in-force", "remote": name, "code": c,
                                 "detail": f"{e['status']}: {e['title']}"})
    return findings


def difference(was, now):
    """The first applicable change kind between two locked resolutions of one citation, or None."""
    if was is None:
        return {"kind": "new"}
    if was.get("path") != now.get("path"):
        return {"kind": "moved", "path": now["path"]}
    if was["in_force"] and now["in_force"] is False:
        return {"kind": "left-force", "status": now["status"]}
    if was["status"] != now["status"]:
        return {"kind": "restood", "status": now["status"]}
    if was.get("label") != now.get("label"):
        return {"kind": "relabelled", "label": now["label"]}
    if was["content"] != now["content"]:
        return {"kind": "changed"}
    return None


def refresh(mirrors, manifest, lock, cited, pins):
    """Re-resolve every cited entry at new pins; report what changed and the pin filings. Pure: writes nothing."""
    for name, commit in pins.items():
        require(name in manifest["remotes"], f"{name}: not a declared remote")
        require(name in mirrors, f"{name}: no local mirror supplied")
        old = manifest["remotes"][name]["commit"]
        checked_commit(mirrors[name], commit)
        require(is_descendant(mirrors[name], old, commit), f"{name}: {commit} does not descend from the pin {old}")
    new_lock = build_lock(mirrors, manifest, cited, pins)
    changes = []
    for name in sorted(pins):
        before = lock.get(name, {}).get("entries", {})
        for code, now in sorted(new_lock[name]["entries"].items()):
            d = difference(before.get(code), now)
            if d:
                changes.append({"remote": name, "code": code, **d})
    filings = [{"action": "move-remote-pin", "inputs": {"entry": manifest["remotes"][name]["entry"], "value": commit}}
               for name, commit in sorted(pins.items())]
    return {"changes": changes, "filings": filings, "lock": new_lock}


# ── Command line ─────────────────────────────────────────────────────────

def record_texts(record):
    """Every literal of the record's current state."""
    from pyoxigraph import Literal
    return [q.object.value for q in state(record) if isinstance(q.object, Literal)]


def texts(args):
    return record_texts(args.record) + [Path(p).read_text() for p in args.text or []]


def dump(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("command", choices=["lock", "check", "refresh"])
    p.add_argument("--record", required=True, help="a published record directory: its remotes and citing text")
    p.add_argument("--lock", required=True)
    p.add_argument("--text", action="append", help="another file whose text cites remotes; repeatable")
    p.add_argument("--mirror", action="append", default=[], help="NAME=PATH of a local Git mirror")
    p.add_argument("--to", action="append", default=[], help="refresh: NAME=COMMIT, the new pin")
    p.add_argument("--acknowledge", action="store_true", help="refresh: rewrite the lock at the new pins")
    p.add_argument("--enforce", action="store_true", help="check: exit 1 on any finding")
    a = p.parse_args(argv)
    manifest = declared(a.record)
    cited = citations(texts(a), manifest)
    mirrors = dict(m.split("=", 1) for m in a.mirror)
    if a.command == "lock":
        dump(a.lock, build_lock(mirrors, manifest, cited))
        print(f"locked {len(cited)} citation(s)")
        return 0
    lock = json.loads(Path(a.lock).read_text()) if Path(a.lock).exists() else {}
    if a.command == "check":
        findings = check(manifest, lock, cited)
        for f in findings:
            print(f"{f['kind']}: {f['remote']}:{f['code'] or ''} {f.get('detail', '')}".rstrip())
        print(f"{len(cited)} citation(s), {len(findings)} finding(s)")
        return 1 if a.enforce and findings else 0
    report = refresh(mirrors, manifest, lock, cited, dict(t.split("=", 1) for t in a.to))
    for c in report["changes"]:
        extra = c.get("path") or c.get("status") or c.get("label") or ""
        print(f"{c['kind']}: {c['remote']}:{c['code']} {extra}".rstrip())
    for f in report["filings"]:
        print(f"file: {f['action']} {json.dumps(f['inputs'], sort_keys=True)}")
    if a.acknowledge:
        dump(a.lock, report["lock"])
        print("acknowledged: lock rewritten; check reports pin-moved until the pin filings land")
    else:
        print("not written: review the changes, then rerun with --acknowledge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
