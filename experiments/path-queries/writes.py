# experiments/path-queries/writes.py
"""Checked writes, and what the oracle expects of them (WS-022 measure 4).

A write is `("connect", id, source, field, target)`, `("retire", id)` or
`("status", code, status)`. Every arm runs it in one checked transaction
whose check refuses a supersession cycle; `expect` says whether the oracle
accepts it and the corpus it leaves.
"""
from corpus import Corpus, SUPERSESSION
import oracle


def apply(corpus, op) -> Corpus:
    kind = op[0]
    if kind == "connect":
        _, ident, s, f, t = op
        return Corpus(corpus.docs, corpus.assertions + ((ident, s, f, t, True),))
    if kind == "retire":
        return Corpus(corpus.docs, tuple(a if a[0] != op[1] else (*a[:4], False) for a in corpus.assertions))
    if kind == "status":
        _, code, status = op
        return Corpus({**corpus.docs, code: (corpus.scheme(code), status)}, corpus.assertions)
    raise KeyError(kind)


def cyclic(corpus) -> bool:
    return any(a == b for a, b in oracle.closure(corpus.held(SUPERSESSION)))


def expect(corpus, op) -> tuple[bool, Corpus]:
    after = apply(corpus, op)
    return (False, corpus) if cyclic(after) else (True, after)


def perform(arm, op) -> bool:
    kind = op[0]
    if kind == "connect":
        return arm.connect(*op[1:])
    if kind == "retire":
        return arm.retire(op[1])
    return arm.set_status(*op[1:])
