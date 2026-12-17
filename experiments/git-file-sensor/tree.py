# experiments/git-file-sensor/tree.py
"""Read files at an exact commit, or, with commit None, from the working tree.

Sensors observe commits. Authoring tools (stamping a new citation) read the
working tree, so a citation can be written and affirmed in one commit.
"""
from pathlib import Path

from sensor import blob_at, blob_text, commit_id, git
from simple_substrate import Conflict


def files(repo, commit):
    """Repository-relative paths: the commit's tree, or tracked plus untracked unignored files."""
    if commit is None:
        out = git(repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard").stdout
    else:
        out = git(repo, "ls-tree", "-r", "-z", "--name-only", "--full-tree", commit_id(repo, commit)).stdout
    return sorted({p.decode("utf-8") for p in out.split(b"\0") if p})


def text(repo, commit, path):
    """UTF-8 text of path, or None if absent. Raises Conflict on unreadable content."""
    if commit is None:
        file = Path(repo)/path
        if not file.is_file():
            return None
        try:
            return file.read_bytes().decode("utf-8", "strict")
        except UnicodeError as exc:
            raise Conflict("source is not UTF-8 text") from exc
    blob = blob_at(repo, commit, path)
    return None if blob is None else blob_text(repo, blob)
