# experiments/path-queries/corpus.py
"""The path-query corpus: entries, assertions, and the plant and scale steps (WS-022).

An assertion is `(id, source, field, target, live)`. The extracted corpus has
only live assertions; `plant` retires a deterministic share and gives half of
those a parallel live assertion, so every feature must ignore a retired
assertion (F5) yet keep a relation a parallel live assertion still holds.
`scale` replicates the corpus into disjoint copies: it grows size, not depth.
"""
from dataclasses import dataclass
import json
from pathlib import Path

RETIRED = frozenset({"Superseded", "Rejected", "Retracted", "Dissolved"})
SUPERSESSION = ("superseded_by",)
RELIANCE = ("rests_on", "grounds", "uses", "presupposes")
LINES = ("extends", "corrects")


@dataclass(frozen=True)
class Corpus:
    docs: dict  # code -> (scheme, status)
    assertions: tuple  # (id, source, field, target, live)

    def held(self, fields) -> set:
        """The (source, target) pairs some live assertion in `fields` holds."""
        return {(s, t) for _, s, f, t, live in self.assertions if live and f in fields}

    def scheme(self, code) -> str:
        return self.docs[code][0]

    def status(self, code) -> str:
        return self.docs[code][1]


def from_data(docs, edges) -> Corpus:
    """`docs` as (code, scheme, status) rows, `edges` as (source, field, target)."""
    return Corpus({c: (s, st) for c, s, st in docs},
                  tuple((f"a{i}", s, f, t, True) for i, (s, f, t) in enumerate(edges)))


def load(path: Path) -> tuple[Corpus, dict]:
    """The corpus `extract.py` wrote, and luria's own dependents counts."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return from_data(data["docs"], data["edges"]), data["luria_dependents"]


def plant(corpus: Corpus, every: int = 25) -> Corpus:
    """Retire every `every`-th assertion; every second one retired keeps a parallel live one."""
    out = []
    for i, (ident, s, f, t, live) in enumerate(corpus.assertions):
        if i % every:
            out.append((ident, s, f, t, live))
            continue
        out.append((ident, s, f, t, False))
        if i % (2 * every) == 0:
            out.append((ident + "-parallel", s, f, t, True))
    return Corpus(corpus.docs, tuple(out))


def scale(corpus: Corpus, k: int) -> Corpus:
    """`k` disjoint copies; copy 0 keeps the original codes."""
    def name(code, j):
        return code if j == 0 else f"{code}@{j}"
    docs = {name(c, j): v for j in range(k) for c, v in corpus.docs.items()}
    assertions = tuple((name(i, j), name(s, j), f, name(t, j), live)
                       for j in range(k) for i, s, f, t, live in corpus.assertions)
    return Corpus(docs, assertions)
