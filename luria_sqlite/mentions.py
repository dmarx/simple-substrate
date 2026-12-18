# luria_sqlite/mentions.py
"""Mention resolution on ingestion (SR-9).

Luria finds UUIDs, display codes and handles in free text and turns each one
that identifies a row into a reference segment. A UUID resolves if the row
exists or the contribution creates it; a code resolves if exactly one row holds
it; a handle resolves if the contribution names it. Anything else stays literal
text, and every mention found is reported with its outcome.
"""
import re
from dataclasses import dataclass
from uuid import UUID, uuid5

from substrate_sqlite import Ref

CODE = "code"
"""The value field holding a row's display code."""

_MENTION = re.compile(
    r"(?<![\w-])(?P<uuid>[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12})(?![\w-])"
    r"|(?<![\w-])(?P<code>[A-Z][A-Z0-9]*-\d+)(?![\w-])"
    r"|(?<![\w@.])@(?P<handle>[A-Za-z_]\w*(?:-\w+)*)"
)


@dataclass(frozen=True, slots=True)
class Mention:
    """One mention found in a text. `outcome` is resolved, unknown or ambiguous."""
    start: int
    end: int
    text: str
    kind: str
    outcome: str
    target: str | None


def _rows_with_code(reader, code):
    return sorted({r["row"] for r in reader.query("SELECT row FROM value WHERE field=? AND value=?", (CODE, code))})


def _exists(reader, id):
    return bool(reader.query("SELECT 1 FROM node WHERE id=?", (id,)))


def _target(match, reader, created, handles):
    kind = match.lastgroup
    token = match.group(kind)
    if kind == "uuid":
        id = str(UUID(token))
        return kind, ("resolved", id) if id in created or _exists(reader, id) else ("unknown", None)
    if kind == "code":
        rows = _rows_with_code(reader, token)
        return kind, ("resolved", rows[0]) if len(rows) == 1 else ("ambiguous" if rows else "unknown", None)
    return kind, ("resolved", handles[token]) if token in handles else ("unknown", None)


def resolve(text, reader, created=frozenset(), handles=None):
    """Split `text` into literal strings and Refs, and report every mention.

    `reader` is a substrate Reader or Transaction; `created` holds ids the
    contribution creates and `handles` maps the contribution's handles to ids.
    """
    created = {str(UUID(str(c))) for c in created}
    handles = handles or {}
    parts, found, literal, last = [], [], "", 0
    for match in _MENTION.finditer(text):
        kind, (outcome, target) = _target(match, reader, created, handles)
        found.append(Mention(match.start(), match.end(), match.group(), kind, outcome, target))
        literal += text[last:match.start()]
        last = match.end()
        if target is None:
            literal += match.group()
            continue
        if literal:
            parts.append(literal)
        parts.append(Ref(target))
        literal = ""
    literal += text[last:]
    if literal:
        parts.append(literal)
    return parts, found


def segments(text_id, parts):
    """Pair each part with its segment id, uuid5(text, "segment/<position>")."""
    text = UUID(str(text_id))
    return [(str(uuid5(text, f"segment/{i}")), part) for i, part in enumerate(parts)]


def code_label(reader):
    """A label function for rendering: a row's display code if it has exactly one, else None."""
    def label(id):
        rows = reader.query("SELECT value FROM value WHERE row=? AND field=?", (id, CODE))
        return rows[0]["value"] if len(rows) == 1 else None
    return label
