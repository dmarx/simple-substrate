# experiments/remotes/common.py
"""Shared by the core and the layouts: refusals, read-only Git, native snapshot state."""
from hashlib import sha256
import re
import subprocess

HEX = re.compile(r"[0-9a-f]{40}\Z")
SURFACE = "urn:luria:surface:v1:"
NS = "urn:simple-substrate:v3:"
ENTITY = NS + "entity/"


class Unresolved(ValueError):
    """A citation, pin or remote that cannot be resolved as declared."""


def require(ok, message):
    if not ok:
        raise Unresolved(message)


# ── Git, read-only ───────────────────────────────────────────────────────

def git(repo, *args, allow_failure=False, binary=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=not binary)
    if r.returncode and not allow_failure:
        err = r.stderr.decode(errors="replace") if binary else r.stderr
        raise Unresolved(f"git {' '.join(args)}: {err.strip()}")
    return r.stdout if r.returncode == 0 else None


def checked_commit(repo, commit):
    require(isinstance(commit, str) and HEX.match(commit), f"pin must be a full commit id: {commit!r}")
    require(git(repo, "cat-file", "-e", commit + "^{commit}", allow_failure=True) is not None,
            f"commit {commit} is not in the mirror {repo}")
    return commit


def show(repo, commit, path, binary=False):
    return git(repo, "show", f"{commit}:{path}", allow_failure=True, binary=binary)


def is_descendant(repo, old, new):
    return git(repo, "merge-base", "--is-ancestor", old, new, allow_failure=True) is not None


# ── Native snapshot state ────────────────────────────────────────────────

def current_state(data):
    """Quads of a snapshot's current state (its default graph), from N-Quads bytes."""
    from pyoxigraph import DefaultGraph, RdfFormat, parse
    return [q for q in parse(data, format=RdfFormat.N_QUADS) if isinstance(q.graph_name, DefaultGraph)]


def fields_by_subject(quads):
    """{subject IRI: {"scheme"|"title"|field name: [values]}} for surface predicates."""
    out = {}
    for q in quads:
        p = q.predicate.value
        if p in (SURFACE + "scheme", SURFACE + "title"):
            key = p[len(SURFACE):]
        elif p.startswith(SURFACE + "field/"):
            key = p[len(SURFACE + "field/"):]
        else:
            continue
        out.setdefault(q.subject.value, {}).setdefault(key, []).append(q.object.value)
    return out


def digest(lines):
    return sha256("\n".join(sorted(lines)).encode()).hexdigest()
