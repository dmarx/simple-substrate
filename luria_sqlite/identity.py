# luria_sqlite/identity.py
"""Identity allocation (SR-3, ADR-006).

Each worktree keeps a random seed and a counter outside Git. A contribution's
id is uuid5(seed, "contribution/<n>"), and every row the contribution creates
gets uuid5(contribution, "<operation>/<index>"). The ids are a pure function of
the contribution document, so the CI preview and the merge produce the same
ones, and worktrees with different seeds never collide.
"""
import fcntl
import json
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4, uuid5


def seed_path(worktree="."):
    """The seed file in this worktree's private Git directory, which Git never tracks."""
    out = subprocess.run(["git", "rev-parse", "--git-path", "luria/seed"], cwd=worktree,
                         check=True, capture_output=True, text=True).stdout.strip()
    return (Path(worktree) / out).resolve()


class Seed:
    """A worktree's seed and contribution counter, created on first use."""
    def __init__(self, path):
        self.path = Path(path)
        with self._locked():
            if not self.path.exists():
                self._write({"seed": str(uuid4()), "counter": 0})
            self.value = self._read()["seed"]

    def next_contribution(self):
        """Advance the counter and return a new Contribution."""
        with self._locked():
            state = self._read()
            state["counter"] += 1
            self._write(state)
        return Contribution.from_seed(state["seed"], state["counter"])

    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path.with_name(self.path.name + ".lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _read(self):
        return json.loads(self.path.read_text())

    def _write(self, state):
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(state))
        os.replace(tmp, self.path)


def _position(value):
    if type(value) is not int or value < 0:
        raise ValueError(f"a position is a nonnegative int, not {value!r}")
    return value


class Contribution:
    """Allocates the ids of the rows one contribution creates, and names some of them by handle."""
    def __init__(self, id):
        self.id = str(UUID(str(id)))
        self.handles = {}

    @classmethod
    def from_seed(cls, seed, counter):
        return cls(uuid5(UUID(str(seed)), f"contribution/{_position(counter)}"))

    def allocate(self, operation, index=0, handle=None):
        """The id of row `index` created by operation `operation`; optionally name it by `handle`."""
        id = str(uuid5(UUID(self.id), f"{_position(operation)}/{_position(index)}"))
        if handle is not None:
            if self.handles.get(handle, id) != id:
                raise ValueError(f"handle {handle!r} already names {self.handles[handle]}")
            self.handles[handle] = id
        return id
