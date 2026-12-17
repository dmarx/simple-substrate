"""Disposable Markdown projections of authored intents and native snapshot changes.

No writes to the native record. This is not publication verification.
Run from an installed SDK environment; stock PyOxigraph is sufficient.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from simple_substrate import Store
from luria_sdk import load, restore
from luria_sdk.runtime import PREFIX, effective_fields, uid


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def descriptor(baseline):
    return read(baseline / "base.json")


def entry_id(value):
    result = str(UUID(value))
    if result != value:
        raise ValueError("noncanonical UUID")
    return result


def collect(baseline, ancestor=None):
    """Resolve native material and effective fields, not generated CONTEXT.md."""
    desc = descriptor(baseline)
    entries = {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "db"
        restore(path, desc, (baseline / "base.nq").read_bytes(),
                trusted_sha256=desc["sha256"])
        with Store(path) as store, store.read() as r:
            if ancestor is not None:
                if (desc["generation"] < ancestor["generation"] or
                        str(r.commit(ancestor["generation"]).id) != ancestor["head"]):
                    raise ValueError("snapshot is not descended from the comparison base")
            profile = load(r)
            for row in r.query(PREFIX + "SELECT ?id ?scheme ?title WHERE { ?id sf:scheme ?scheme ; sf:title ?title }"):
                id = uid(row["id"])
                scheme = row["scheme"].value
                entries[str(id)] = {
                    "scheme": scheme, "title": row["title"].value,
                    "fields": effective_fields(r, id, profile["catalog"]["schemes"][scheme]["fields"]),
                    "bodies": {}, "assertions": [],
                }
            for row in r.query(PREFIX + "SELECT ?ref ?owner WHERE { ?ref a ss:MaterialReference ; ss:owner ?owner ; ss:role sf:body }"):
                owner, ref = str(uid(row["owner"])), uid(row["ref"])
                if owner in entries:
                    entries[owner]["bodies"][str(ref)] = r.material(ref).text
            for row in r.query(PREFIX + "SELECT ?a ?s ?p ?t WHERE { ?a a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t }"):
                source = str(uid(row["s"]))
                if source in entries:
                    entries[source]["assertions"].append([str(uid(row["a"])), row["p"].value, str(uid(row["t"]))])
            for entry in entries.values():
                entry["assertions"].sort()
    return desc, profile, entries


def line(value):
    return " ".join(str(value).splitlines())


def data(value):
    # Indented JSON cannot terminate a fence in authored text.
    return "\n".join("    " + s for s in json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True).splitlines())


def stamp(desc):
    return f"G{desc['generation']} / {desc['head']} / snapshot {desc['sha256']}"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def intent_text(c):
    a = c.get("action") or {}
    inputs = dict(a.get("inputs", {}))
    title = inputs.pop("title", a.get("name", "Profile amendment"))
    body = inputs.pop("body", None)
    lines = [f"# {line(title)}", "", "**Authored intent only — not reviewed, applied or adopted by this projection.**", "",
             f"- Contribution: {c['id']}", f"- Authored against: {stamp(c['base'])}",
             f"- Actor: {line(c['actor'])}", f"- Action: {line(a.get('name', 'profile amendment'))}",
             f"- Reason: {line(c['reason'])}", "", "## Inputs", "", data(inputs)]
    if body is not None:
        lines += ["", "## Authored material", "", body]
    if c.get("depends_on") or c.get("requires"):
        lines += ["", "## Dependencies and guards", "", data({k: c.get(k, []) for k in ("depends_on", "requires")})]
    if c.get("profile") is not None:
        lines += ["", "Profile amendment included in the source envelope. See the native change projection when available."]
    if c.get("migration") is not None:
        lines += ["", "## Migration", "", data(c["migration"])]
    return "\n".join(lines)


def entry_text(id, old, new):
    entry = new or old
    kind = "Added" if old is None else "Removed" if new is None else "Changed"
    lines = [f"# {kind}: {line(entry['fields'].get('code', id))} — {line(entry['title'])}", "",
             "**Disposable snapshot comparison — not publication or approval.**", "", f"Native identity: {id}"]
    for name, version in (("Before", old), ("After", new)):
        if version is None:
            continue
        info = {k: version[k] for k in ("scheme", "title", "fields", "assertions")}
        info["body_references"] = sorted(version["bodies"])
        lines += ["", f"## {name}", "", data(info)]
        if name == "After" and old is not None and old["bodies"] == version["bodies"]:
            lines += ["", "Body unchanged."]
        else:
            for ref, body in sorted(version["bodies"].items()):
                lines += ["", f"### Body ({ref})", "", body]
    return "\n".join(lines)


def changes(out, before, after, label):
    bd, bp, old = before
    ad, ap, new = after
    lines = [f"# {label}", "", "**Disposable native snapshot comparison — not a publication verdict.**", "",
             f"- Before: {stamp(bd)}", f"- After: {stamp(ad)}", ""]
    for id in sorted(old.keys() | new.keys()):
        a, b = old.get(id), new.get(id)
        if a == b:
            continue
        write(out / f"{id}.md", entry_text(id, a, b))
        e = b or a
        kind = "Added" if a is None else "Removed" if b is None else "Changed"
        lines.append(f"- [{kind}: {line(e['fields'].get('code', id))}]({id}.md) — {line(e['title'])}")
    if len(lines) == 7:
        lines.append("No projected entry changes.")
    if bp != ap:
        lines += ["", "## Profile changes", "", f"- Before digest: {bd['profile']}", f"- After digest: {ad['profile']}"]
        for section, a, b in (
            ("schemes", bp["catalog"]["schemes"], ap["catalog"]["schemes"]),
            ("actions", bp["actions"], ap["actions"]), ("views", bp["views"], ap["views"]),
            ("templates", bp["templates"], ap["templates"]),
            ("checks", {x["name"]: x for x in bp.get("checks", [])}, {x["name"]: x for x in ap.get("checks", [])}),
        ):
            for k in sorted(a.keys() | b.keys()):
                if a.get(k) != b.get(k):
                    lines.append(f"- {section}/{line(k)}: " + ("added" if k not in a else "removed" if k not in b else "changed"))
    write(out / "README.md", "\n".join(lines))


def generate(base, record, out, candidates=None, authored_base=None):
    # Always generate into a new directory. Caller controls replacement of burn/.
    out.mkdir(parents=True, exist_ok=False)
    bd = descriptor(base / "baseline")
    hd = descriptor(record / "baseline")
    authored_base = authored_base or base
    fd = descriptor(authored_base / "baseline")
    lines = ["# Filing preview (burn)", "",
             "Generated, disposable Markdown. Never cite this folder as the native record.",
             "Authored material, candidate state, and adopted standing are distinct.",
             "", f"Comparison base: {stamp(bd)}", ""]
    submitted = record / "submitted"
    for path in sorted(submitted.glob("*.json")):
        old = authored_base / "submitted" / path.name
        if old.exists() and old.read_bytes() == path.read_bytes():
            continue
        c = read(path)
        id = entry_id(c["id"])
        if path.stem != id:
            raise ValueError("submission filename differs from identity")
        write(out / "intents" / f"{id}.md", intent_text(c))
        lines.append(f"- [Authored intent: {id}](intents/{id}.md)")
    before = None
    if hd != fd:
        before = collect(base / "baseline")
        changes(out / "branch", before, collect(record / "baseline", bd), "Branch native state")
        lines.append("- [Branch snapshot changes](branch/README.md)")
    if candidates is not None:
        found = False
        for candidate in sorted(candidates.iterdir()):
            if not candidate.is_dir() or not (candidate / "baseline/base.json").is_file():
                continue
            id = entry_id(candidate.name)
            receipts = [read(p) for p in (candidate / "contributions").glob("*/receipt.json")]
            if not receipts or min(receipts, key=lambda r: r["base"]["generation"])["base"] != bd:
                raise ValueError("candidate artifact was prepared against a different native base")
            if before is None:
                before = collect(base / "baseline")
            changes(out / "candidates" / id, before, collect(candidate / "baseline", bd), "Reviewed candidate state (not published)")
            lines.append(f"- [Candidate snapshot changes: {id}](candidates/{id}/README.md)")
            found = True
        if not found:
            raise ValueError("artifact has no candidate baseline")
    if len(lines) == 7:
        lines.append("No new or changed intents or native state relative to this base.")
    write(out / "README.md", "\n".join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--record", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--candidates", type=Path)
    p.add_argument("--authored-base", type=Path, help="Git fork-base record for detecting authored changes")
    a = p.parse_args()
    generate(a.base, a.record, a.out, a.candidates, a.authored_base)


if __name__ == "__main__":
    main()
