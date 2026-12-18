# luria_sqlite/contribution.py
"""Contributions: drafted by Luria against the author's view, applied to the store at merge.

`draft` turns the operations an author writes, which name rows by UUID,
display code or @handle and carry raw text, into a document whose every id is
explicit (SR-3) and whose text is already split into literals and references
(SR-9). The document also records the `updated_at` of each existing row it
names (SR-15). `apply_all` writes documents in order as one checked batch
(SR-14), skipping any already applied, so a retried apply changes nothing.
"""
from uuid import UUID

from substrate_sqlite import Ref
from .mentions import resolve, segments, rows_with_code

CREATES = ("entity", "relate", "value", "text")
OPERATIONS = CREATES + ("remove",)


class DraftError(ValueError):
    """The operations could not be drafted; `problems` lists every reason."""
    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def _row_id(name, reader, handles):
    """A row named by @handle, UUID or display code, or a reason it names none."""
    if not isinstance(name, str):
        return None, f"not a row name: {name!r}"
    if name.startswith("@"):
        return (handles[name[1:]], None) if name[1:] in handles else (None, f"unknown handle {name}")
    try:
        return str(UUID(name)), None
    except ValueError:
        pass
    rows = rows_with_code(reader, name)
    if len(rows) == 1:
        return rows[0], None
    return None, f"{'ambiguous' if rows else 'unknown'} code or bad id {name!r}"


def _updated_at(reader, id):
    rows = reader.query("SELECT updated_at FROM node WHERE id=?", (id,))
    return rows[0]["updated_at"] if rows else None


def draft(reader, contribution, actor, message, operations, read=()):
    """Return (document, mentions) for `operations`, or raise DraftError listing every problem."""
    problems, created = [], {}
    for i, op in enumerate(operations):
        if op.get("op") not in OPERATIONS:
            problems.append(f"operation {i}: unknown op {op.get('op')!r}")
        elif op["op"] in CREATES:
            try:
                created[i] = contribution.allocate(i, handle=op.get("handle"))
            except ValueError as e:
                problems.append(f"operation {i}: {e}")
    handles, mine = contribution.handles, set(created.values())
    reads, mentions, out = {}, [], []

    def row(i, name):
        id, problem = _row_id(name, reader, handles)
        if problem:
            problems.append(f"operation {i}: {problem}")
        elif id not in mine and (at := _updated_at(reader, id)) is not None:
            reads[id] = at
        return id

    for i, op in enumerate(operations):
        kind = op.get("op")
        if kind not in OPERATIONS:
            continue
        doc = {"op": kind} if kind == "remove" else {"op": kind, "id": created.get(i)}
        if kind == "relate":
            doc.update(source=row(i, op.get("source")), predicate=op.get("predicate"), target=row(i, op.get("target")))
            if not (isinstance(doc["predicate"], str) and doc["predicate"]):
                problems.append(f"operation {i}: a predicate is a nonempty string")
            if op.get("position") is not None:
                doc["position"] = op["position"]
        elif kind == "value":
            doc.update(row=row(i, op.get("row")), field=op.get("field"), value=op.get("value"))
            if type(doc["value"]) not in (str, int):
                problems.append(f"operation {i}: a value is text or an integer")
        elif kind == "text":
            body = op.get("body")
            if not (isinstance(body, str) and body):
                problems.append(f"operation {i}: a text body is a nonempty string")
                continue
            parts, found = resolve(body, reader, created=mine, handles=handles)
            doc["parts"] = [{"ref": p.target} if isinstance(p, Ref) else p for p in parts]
            mentions.extend(found)
        elif kind == "remove":
            doc["row"] = row(i, op.get("row"))
        out.append(doc)
    for name in read:
        id = row("read", name)
        if id is not None and id not in reads and id not in mine:
            problems.append(f"read: no row {name!r}")
    if problems:
        raise DraftError(problems)
    return {"id": contribution.id, "actor": actor, "message": message, "reads": reads, "operations": out}, mentions


def _write(tx, op):
    kind = op["op"]
    if kind == "entity":
        tx.entity(op["id"])
    elif kind == "relate":
        tx.relate(op["id"], op["source"], op["predicate"], op["target"], op.get("position"))
    elif kind == "value":
        tx.value(op["id"], op["row"], op["field"], op["value"])
    elif kind == "text":
        parts = [Ref(p["ref"]) if isinstance(p, dict) else p for p in op["parts"]]
        tx.text(op["id"], segments(op["id"], parts))
    elif kind == "remove":
        tx.remove(op["row"])


def apply_all(store, documents, at, checks=()):
    """Apply documents in order as one checked batch; return the ids applied (those not already present)."""
    applied = []
    with store.batch(checks) as batch:
        for doc in documents:
            if batch.applied(doc["id"]):
                continue
            with batch.commit(id=doc["id"], actor=doc["actor"], message=doc["message"], at=at) as tx:
                for id, updated_at in doc["reads"].items():
                    tx.require(id, updated_at)
                for op in doc["operations"]:
                    _write(tx, op)
            applied.append(doc["id"])
    return applied


def apply(store, document, at, checks=()):
    """Apply one document; False if it was already applied."""
    return bool(apply_all(store, [document], at, checks))
