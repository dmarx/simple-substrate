# luria_sdk/documents.py
"""Named Markdown documents derived from one read view of a configured record.

A document is a projection, never an authority: its sections render the
published descriptor, rows of the record index and installed native views.
The same inputs always produce the same text, so a stored copy can be
verified exactly and regenerated on every publication.
"""
import re
from collections import Counter
from pathlib import PurePosixPath

from .runtime import load, preview

KINDS = {"descriptor", "entries", "view"}
RESERVED = {"CONTEXT.md"}
PATH = re.compile(r"[A-Z][A-Z0-9_-]*\.md\Z")
FIELDS = {"path", "title", "intro", "sections", "mirror"}
SECTION_FIELDS = {
    "descriptor": {"kind", "label"},
    "entries": {"kind", "label", "status", "schemes", "empty"},
    "view": {"kind", "label", "name", "preferred_views", "parameters", "optional"},
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _names(value, what):
    _require(isinstance(value, list) and value and all(isinstance(v, str) and v for v in value)
             and len(set(value)) == len(value), "invalid " + what)


def _mirror(value):
    """A repository-relative Markdown path, outside the record's own baseline."""
    path = PurePosixPath(value) if isinstance(value, str) and value else None
    _require(path is not None and not path.is_absolute() and path.suffix == ".md"
             and all(part not in ("", ".", "..") for part in value.split("/")),
             "invalid document mirror: " + str(value))
    return value


def check_documents(documents):
    """Validate a document specification list without reading a record.

    mirror, when given, names a repository path (relative to the directory
    holding the record) that must hold an exact copy of the document, so a
    front page can be a verified projection rather than a hand-kept file.
    """
    _require(isinstance(documents, list), "documents must be a list")
    seen = set()
    mirrors = set()
    for d in documents:
        _require(isinstance(d, dict) and not set(d) - FIELDS, "unknown document field")
        path = d.get("path")
        _require(isinstance(path, str) and path not in RESERVED, "reserved or missing document path")
        _require(bool(PATH.fullmatch(path)), "invalid document path: " + path)
        _require(path not in seen, "duplicate document: " + path)
        seen.add(path)
        if "mirror" in d:
            _require(_mirror(d["mirror"]) not in mirrors, "duplicate document mirror: " + d["mirror"])
            mirrors.add(d["mirror"])
        _require(isinstance(d.get("title"), str) and d["title"], "document title required")
        _require(isinstance(d.get("intro", ""), str), "invalid document intro")
        sections = d.get("sections")
        _require(isinstance(sections, list) and sections, "document sections required")
        for s in sections:
            kind = s.get("kind") if isinstance(s, dict) else None
            _require(kind in KINDS, "unknown section kind")
            _require(not set(s) - SECTION_FIELDS[kind], "unknown section field")
            _require(isinstance(s.get("label", ""), str), "invalid section label")
            if kind == "entries":
                for key in ("status", "schemes"):
                    if key in s:
                        _names(s[key], key)
                _require(isinstance(s.get("empty", ""), str), "invalid empty text")
            if kind == "view":
                _require(isinstance(s.get("name"), str) and s["name"], "view name required")
                if "preferred_views" in s:
                    _names(s["preferred_views"], "preferred views")
                _require(isinstance(s.get("parameters"), dict), "view parameters required")
                _require(isinstance(s.get("optional", False), bool), "invalid optional flag")
    return documents


def _cell(value):
    text = "" if value is None else str(value)
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in rows]
    return "\n".join(lines)


def _heading(section, default):
    return "## " + (section.get("label") or default) + "\n\n"


def _descriptor(section, descriptor, entries):
    facts = [("Generation", descriptor["generation"]), ("Head", descriptor["head"]),
             ("Snapshot SHA-256", descriptor["sha256"]), ("Profile SHA-256", descriptor["profile"]),
             ("Indexed entries", len(entries))]
    counts = Counter((e["scheme"], e["status"]) for e in entries)
    standing = [(scheme, status, n) for (scheme, status), n in sorted(counts.items())]
    return (_heading(section, "Published state") + _table(("Item", "Value"), facts) + "\n\n"
            + _table(("Scheme", "Standing", "Entries"), standing) + "\n")


def _entries(section, entries):
    status = section.get("status")
    schemes = section.get("schemes")
    rows = [(e["code"], e["scheme"], e["status"], e["title"], e["id"]) for e in entries
            if (status is None or e["status"] in status) and (schemes is None or e["scheme"] in schemes)]
    body = (_table(("Label", "Scheme", "Standing", "Title", "Identity"), rows) if rows
            else section.get("empty", "None."))
    return _heading(section, "Entries") + body + "\n"


def _view(r, section, installed):
    names = section.get("preferred_views", []) + [section["name"]]
    name = next((n for n in names if n in installed), None)
    if name is None:
        _require(section.get("optional", False), "document view is not installed: " + section["name"])
        return None
    text = preview(r, name, section["parameters"])["text"]
    return (_heading(section, "") if section.get("label") else "") + text.rstrip("\n") + "\n"


def render_documents(r, descriptor, entries, documents):
    """Render every configured document; returns {path: text} in configured order.

    entries are plain index rows with code, scheme, status, title and id.
    """
    check_documents(documents)
    installed = set(load(r)["views"])
    result = {}
    for d in documents:
        parts = ["# " + d["title"] + "\n\nGenerated from native generation "
                 + str(descriptor["generation"]) + " (head " + descriptor["head"]
                 + "). Derived projection: do not edit; the native record is authoritative.\n"]
        if d.get("intro"):
            parts.append(d["intro"].rstrip("\n") + "\n")
        for s in d["sections"]:
            if s["kind"] == "descriptor":
                parts.append(_descriptor(s, descriptor, entries))
            elif s["kind"] == "entries":
                parts.append(_entries(s, entries))
            else:
                text = _view(r, s, installed)
                if text is not None:
                    parts.append(text)
        result[d["path"]] = "\n".join(parts)
    return result
