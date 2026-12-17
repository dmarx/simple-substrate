# experiments/remotes/layout_files.py
"""Layout `luria-files`: a file-based (legacy) Luria record. Migration machinery.

Each scheme's directory and in-force statuses come from the remote's
`luria.yaml` at the pin. An entry is `<dir>/<CODE>.md`, or the file whose
frontmatter lists CODE under `formerly:` (a temporary code concretized, or a
renamed entry). This is how upstream Luria records are configured; it exists
so this record can cite nucleation while nucleation is still file-based, not
as the model for remotes (see layout_native.py).
"""
import re

from omegaconf import OmegaConf

from common import Unresolved, git, require, show

CODE = re.compile(r"[A-Z][A-Z0-9]*-(?:\d+|tmp[a-z0-9]+)\Z")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def yaml(text):
    return OmegaConf.to_container(OmegaConf.create(text), resolve=False)


def frontmatter(text):
    m = FRONTMATTER.match(text or "")
    return yaml(m.group(1)) if m else {}


def listing(repo, commit, directory):
    out = git(repo, "ls-tree", "--name-only", f"{commit}:{directory}", allow_failure=True) or ""
    return [f"{directory}/{name}" for name in out.splitlines() if name.endswith(".md")]


def prepare(repo, commit, spec):
    """{code prefix: {"dir", "active"}} from the remote's luria.yaml at the pin."""
    text = show(repo, commit, "luria.yaml")
    require(text is not None, f"no luria.yaml at {commit}")
    known = {}
    for name, s in (yaml(text).get("schemes") or {}).items():
        if not isinstance(s, dict) or "dir" not in s:
            continue
        active = s.get("active", "Active")
        known[s.get("prefix", name)] = {"dir": s["dir"].rstrip("/"),
                                        "active": [active] if isinstance(active, str) else list(active)}
    return {"repo": repo, "commit": commit, "schemes": known}


def pinned(ctx):
    return {}


def resolve(ctx, code):
    """Locate CODE at the pin: its own file, else the file whose `formerly:` lists it."""
    repo, commit = ctx["repo"], ctx["commit"]
    if not CODE.match(code):
        raise Unresolved(f"{code}: not a Luria code")
    prefix = code.rsplit("-", 1)[0]
    require(prefix in ctx["schemes"], f"{code}: the remote declares no scheme {prefix}")
    spec = ctx["schemes"][prefix]
    path = f"{spec['dir']}/{code}.md"
    text = show(repo, commit, path)
    if text is None:
        path = next((p for p in listing(repo, commit, spec["dir"])
                     if code in (frontmatter(show(repo, commit, p)).get("formerly") or [])), None)
        require(path is not None, f"{code}: no entry at {commit}")
        text = show(repo, commit, path)
    meta = frontmatter(text)
    status = meta.get("status")
    blob = (git(repo, "rev-parse", f"{commit}:{path}", allow_failure=True) or "").strip()
    return {"path": path, "content": blob, "title": meta.get("title"), "status": status,
            "in_force": status in spec["active"]}
