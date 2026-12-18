# experiments/path-queries/oracle.py
"""The reference answers for F1 to F5: breadth-first search over the assertion table (WS-022).

Every arm's answer must equal these exactly. F5 (live-only) is not a
feature of its own: every feature reads only live assertions
(`Corpus.held`), and the planted corpus is where that is tested.
"""
from collections import defaultdict, deque

from corpus import LINES, RELIANCE, RETIRED, SUPERSESSION


def closure(pairs) -> set:
    """Every (a, b) with b reachable from a in one or more steps; terminates on cycles."""
    succ = defaultdict(set)
    for a, b in pairs:
        succ[a].add(b)
    out = set()
    for start in list(succ):
        seen, queue = set(), deque(succ[start])
        while queue:
            node = queue.popleft()
            if node in seen:
                continue
            seen.add(node)
            queue.extend(succ.get(node, ()))
        out.update((start, n) for n in seen)
    return out


def argued_from(corpus) -> set:
    """(c, p): an ARG that is not Rejected concludes CLAIM c and rests on CLAIM p."""
    concludes, rests = defaultdict(set), defaultdict(set)
    for g, c in corpus.held(("concludes",)):
        concludes[g].add(c)
    for g, p in corpus.held(("rests_on",)):
        rests[g].add(p)
    return {(c, p) for g in concludes if corpus.scheme(g) == "ARG" and corpus.status(g) != "Rejected"
            for c in concludes[g] for p in rests.get(g, ())
            if corpus.scheme(c) == "CLAIM" and corpus.scheme(p) == "CLAIM"}


def argument_steps(corpus) -> set:
    claim = {c for c in corpus.docs if corpus.scheme(c) == "CLAIM"}
    rests = {(a, b) for a, b in corpus.held(("rests_on",)) if a in claim and b in claim}
    return rests | argued_from(corpus)


def dependents(corpus) -> dict:
    """luria's `dependents/2`: distinct transitive dependents per premise, itself excluded."""
    relies = {(a, b) for a, b in corpus.held(RELIANCE) if a != b}
    counts = defaultdict(set)
    for a, b in closure(relies):
        if a != b:
            counts[b].add(a)
    return {b: len(v) for b, v in counts.items()}


def features(corpus) -> dict:
    return {
        "F1-supersession": closure(corpus.held(SUPERSESSION)),
        "F2-reliance": dependents(corpus),
        "F3-lines": closure(corpus.held(LINES)),
        "F4-argument": closure(argument_steps(corpus)),
    }


def supersession_profile(corpus) -> dict:
    """OBS-039's supersession figures, recomputed."""
    edges = corpus.held(SUPERSESSION)
    succ, pred = defaultdict(set), defaultdict(set)
    for a, b in edges:
        succ[a].add(b)
        pred[b].add(a)
    retired_target = [(a, b) for a, b in edges if corpus.status(b) in RETIRED]
    reach = closure(edges)

    def longest(node, seen=()):
        return 1 + max((longest(n, seen + (node,)) for n in succ.get(node, ()) if n not in seen), default=0)
    starts = [a for a in succ if not pred.get(a)]
    sinks = {a: {b for x, b in reach if x == a and not succ.get(b)} for a in starts}
    return {
        "successions": len(edges),
        "retired_successor_pairs": len(retired_target),
        "entries_with_retired_successor": len({a for a, _ in retired_target}),
        "longest_chain_entries": max((longest(a) for a in starts), default=0),
        "chains_ending_only_retired": sum(1 for a in starts if sinks[a] and all(corpus.status(b) in RETIRED for b in sinks[a])),
        "cycles": sum(1 for a, b in reach if a == b),
    }
