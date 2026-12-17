# experiments/remotes/remotes.py
"""Remote records cited by identity, pinned and resolved offline (WS-020, first slice).

A record registers each remote it cites as a native REMOTE entry
(remote-scheme.json): a name, the repository, the layout and the pinned commit,
with standing (Active or Retired). Material cites a foreign entry with a token,
`[[NUC:QUESTION-285]]`. A committed lock (`remotes.lock.json`) records, for
every cited entry, where it was found at the pin: path, Git blob, title, status
and whether that status is in force by the remote's own configuration.

The adapter reads remotes and citing text from the record's published state
(`baseline/base.nq`). Only `lock` and `refresh` read a remote, and only from a
local mirror the caller supplies; `check` reads nothing but the record, the
lock and any extra citing text, so CI and an offline checkout answer the same
way. Moving a pin is an ordinary filing (`move-remote-pin`): `refresh` reports
what changed for each cited entry and the inputs for that filing, and rewrites
the lock only with `--acknowledge`. Until the filing lands, `check` reports
`pin-moved`. No network access, no authority over the remote, no cross-record
query.

Layout `luria-files`: a file-based Luria record. Each scheme's directory and
in-force statuses are read from the remote's `luria.yaml` at the pin; an entry
is `<dir>/<CODE>.md`, or the file whose frontmatter lists CODE under
`formerly:` (a temporary code concretized, or a renamed entry).
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from omegaconf import OmegaConf

TOKEN = re.compile(r"\[\[([A-Z][A-Z0-9]*):([A-Z][A-Z0-9]*-(?:\d+|tmp[a-z0-9]+))\]\]")
HEX = re.compile(r"[0-9a-f]{40}\Z")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


class Unresolved(ValueError):
    """A citation, pin or remote that cannot be resolved as declared."""


def require(ok, message):
    if not ok:
        raise Unresolved(message)


# ── Git, read-only ───────────────────────────────────────────────────────

def git(repo, *args, allow_failure=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode and not allow_failure:
        raise Unresolved(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout if r.returncode == 0 else None


def checked_commit(repo, commit):
    require(isinstance(commit, str) and HEX.match(commit), f"pin must be a full commit id: {commit!r}")
    require(git(repo, "cat-file", "-e", commit + "^{commit}", allow_failure=True) is not None,
            f"commit {commit} is not in the mirror {repo}")
    return commit


def show(repo, commit, path):
    return git(repo, "show", f"{commit}:{path}", allow_failure=True)


def blob(repo, commit, path):
    out = git(repo, "rev-parse", f"{commit}:{path}", allow_failure=True)
    return out.strip() if out else None


def listing(repo, commit, directory):
    out = git(repo, "ls-tree", "--name-only", f"{commit}:{directory}", allow_failure=True) or ""
    return [f"{directory}/{name}" for name in out.splitlines() if name.endswith(".md")]


# ── The remote's own configuration ───────────────────────────────────────

def yaml(text):
    return OmegaConf.to_container(OmegaConf.create(text), resolve=False)


def frontmatter(text):
    m = FRONTMATTER.match(text or "")
    return yaml(m.group(1)) if m else {}


def schemes(repo, commit):
    """{code prefix: {"dir": ..., "active": [...]}} from the remote's luria.yaml at the pin."""
    text = show(repo, commit, "luria.yaml")
    require(text is not None, f"no luria.yaml at {commit}")
    out = {}
    for name, spec in (yaml(text).get("schemes") or {}).items():
        if not isinstance(spec, dict) or "dir" not in spec:
            continue
        active = spec.get("active", "Active")
        out[spec.get("prefix", name)] = {"dir": spec["dir"].rstrip("/"),
                                         "active": [active] if isinstance(active, str) else list(active)}
    return out


def resolve(repo, commit, code, known):
    """Locate CODE at COMMIT: its own file, else the file whose `formerly:` lists it."""
    prefix = code.rsplit("-", 1)[0]
    require(prefix in known, f"{code}: the remote declares no scheme {prefix}")
    spec = known[prefix]
    path = f"{spec['dir']}/{code}.md"
    text = show(repo, commit, path)
    if text is None:
        path = next((p for p in listing(repo, commit, spec["dir"])
                     if code in (frontmatter(show(repo, commit, p)).get("formerly") or [])), None)
        require(path is not None, f"{code}: no entry at {commit}")
        text = show(repo, commit, path)
    meta = frontmatter(text)
    status = meta.get("status")
    return {"path": path, "blob": blob(repo, commit, path), "title": meta.get("title"),
            "status": status, "in_force": status in spec["active"]}


# ── Citations, lock, check, refresh ──────────────────────────────────────

# ── Remotes registered in the citing record ──────────────────────────────

SURFACE = "urn:luria:surface:v1:"
ENTITY = "urn:simple-substrate:v3:entity/"


def state(record):
    """The record's current state: the default graph of baseline/base.nq."""
    from pyoxigraph import DefaultGraph, RdfFormat, parse
    path = Path(record) / "baseline" / "base.nq"
    return [q for q in parse(path=str(path), format=RdfFormat.N_QUADS) if isinstance(q.graph_name, DefaultGraph)]


def declared(record):
    """Active REMOTE entries, as {"remotes": {name: {entry, repository, layout, commit}}}."""
    fields = {}
    for q in state(record):
        p = q.predicate.value
        if p == SURFACE + "scheme" or p.startswith(SURFACE + "field/"):
            key = "scheme" if p == SURFACE + "scheme" else p[len(SURFACE + "field/"):]
            fields.setdefault(q.subject.value, {}).setdefault(key, []).append(q.object.value)
    out = {}
    for subject, f in sorted(fields.items()):
        if f.get("scheme") != ["REMOTE"] or f.get("status") != ["Active"]:
            continue
        require(subject.startswith(ENTITY), f"{subject}: not an entity")
        one = {k: f.get(k, [None])[0] for k in ("name", "repository", "layout", "pin")}
        require(one["name"] not in out, f"{one['name']}: registered twice")
        out[one["name"]] = {"entry": subject[len(ENTITY):], "repository": one["repository"],
                            "layout": one["layout"], "commit": one["pin"]}
    return {"remotes": out}


def citations(texts, manifest):
    declared = set(manifest["remotes"])
    return {(r, c) for t in texts for r, c in TOKEN.findall(t) if r in declared}


def build_lock(mirrors, manifest, cited, pins=None):
    lock = {}
    for name, spec in sorted(manifest["remotes"].items()):
        require(spec.get("layout") == "luria-files", f"{name}: unsupported layout {spec.get('layout')!r}")
        commit = (pins or {}).get(name, spec["commit"])
        codes = sorted(c for r, c in cited if r == name)
        if not codes:
            lock[name] = {"commit": commit, "entries": {}}
            continue
        require(name in mirrors, f"{name}: no local mirror supplied")
        repo = mirrors[name]
        checked_commit(repo, commit)
        known = schemes(repo, commit)
        lock[name] = {"commit": commit, "entries": {c: resolve(repo, commit, c, known) for c in codes}}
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
            elif not e["in_force"]:
                findings.append({"kind": "not-in-force", "remote": name, "code": c,
                                 "detail": f"{e['status']}: {e['title']}"})
    return findings


def refresh(mirrors, manifest, lock, cited, pins):
    """Re-resolve every cited entry at new pins; report what changed and the pin filings. Pure: writes nothing."""
    for name, commit in pins.items():
        require(name in manifest["remotes"], f"{name}: not a declared remote")
        repo = mirrors[name]
        old = manifest["remotes"][name]["commit"]
        checked_commit(repo, commit)
        require(git(repo, "merge-base", "--is-ancestor", old, commit, allow_failure=True) is not None,
                f"{name}: {commit} does not descend from the pin {old}")
    new_lock = build_lock(mirrors, manifest, cited, pins)
    changes = []
    for name in pins:
        before = lock.get(name, {}).get("entries", {})
        for code, now in sorted(new_lock[name]["entries"].items()):
            was = before.get(code)
            if was is None:
                changes.append({"remote": name, "code": code, "kind": "new"})
            elif was["path"] != now["path"]:
                changes.append({"remote": name, "code": code, "kind": "moved", "path": now["path"]})
            elif was["in_force"] and not now["in_force"]:
                changes.append({"remote": name, "code": code, "kind": "left-force", "status": now["status"]})
            elif was["blob"] != now["blob"]:
                changes.append({"remote": name, "code": code, "kind": "changed"})
    filings = [{"action": "move-remote-pin", "inputs": {"entry": manifest["remotes"][name]["entry"], "value": commit}}
               for name, commit in sorted(pins.items())]
    return {"changes": changes, "filings": filings, "lock": new_lock}


# ── Reading citing text ──────────────────────────────────────────────────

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
        print(f"{c['kind']}: {c['remote']}:{c['code']} {c.get('path') or c.get('status') or ''}".rstrip())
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
