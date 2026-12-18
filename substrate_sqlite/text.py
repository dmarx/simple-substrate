# substrate_sqlite/text.py
"""Citable text: immutable ordered segments, each a literal string or a reference (SR-9).

Span offsets count Unicode code points within literal segments, and each
reference segment counts as one unit, so a span does not move when a cited
row's display label changes.
"""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ref:
    """A reference segment: the id of the row it cites."""
    target: str


def units(segments):
    """The unit sequence of a text: one entry per code point, or one per reference."""
    out = []
    for literal, target in segments:
        if target is None:
            out.extend(literal)
        else:
            out.append(Ref(target))
    return out


def render(parts, label=None):
    """Join units or segments into a string, showing references by label(target) or their id."""
    show = (lambda t: t) if label is None else (lambda t: label(t) or t)
    return "".join(show(p.target) if isinstance(p, Ref) else p for p in parts)
