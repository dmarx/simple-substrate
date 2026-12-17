"""Disposable Markdown projections of authored intents and native snapshot changes.

No writes to the native record. This is not publication verification.
Run from an installed SDK environment; stock PyOxigraph is sufficient.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from simple_substrate import Store
from luria_sdk import load, restore
from luria_sdk.runtime import PREFIX, effective_fields, uid, digest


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


def slug(text, limit=60):
    """Lowercase ASCII words joined by hyphens, cut at a word boundary."""
    ascii_text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", ascii_text.lower())
    result = ""
    for w in words:
        candidate = w if not result else result + "-" + w
        if len(candidate) > limit:
            break
        result = candidate
    return result or (words[0][:limit] if words else "untitled")


def page_name(used, code, title, id):
    """Readable unique page name: display label (when any) and title slug.

    Labels are unique within a record (native duplicate-code check); the
    identity prefix only disambiguates otherwise colliding titles.
    """
    label = re.sub(r"[^A-Za-z0-9-]", "", str(code or "")).strip("-")
    stem = (label + "-" if label else "") + slug(title)
    if stem + ".md" in used:
        stem += "-" + str(id)[:8]
    used.add(stem + ".md")
    return stem + ".md"


def folder(scheme):
    return re.sub(r"[^a-z0-9-]", "-", str(scheme).lower()).strip("-") or "unresolved"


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


def resolve_action(c, authored_profile):
    """The authored action definition and its grammar, when available."""
    action = c.get("action")
    if action is None:
        return None, None, None
    profile = c.get("profile")
    if profile is not None:
        origin = "proposed profile (not installed or validated)"
    else:
        profile = authored_profile
        origin = "installed profile at authored digest"
        if profile is not None and digest(profile) != c["base"]["profile"]:
            profile = None
    return (profile or {}).get("actions", {}).get(action["name"]), profile, origin


def intent_scheme(c, authored_profile):
    if c.get("action") is None:
        return "profile"
    spec = resolve_action(c, authored_profile)[0]
    return spec["scheme"] if spec else "unresolved"


def intent_metadata(c, authored_profile):
    """Declared meaning, not an assertion of eligibility."""
    action = c.get("action")
    if action is None:
        return ["- **Scheme:** not applicable (profile-only contribution)"]
    spec, profile, origin = resolve_action(c, authored_profile)
    if spec is None:
        return ["- **Scheme:** unresolved (authored action definition unavailable)",
                "- **Intended standing:** unresolved"]
    scheme, op = spec["scheme"], spec["operation"]
    inputs = action["inputs"]
    lines = [f"- **Scheme:** {line(scheme)}", f"- **Operation:** {line(op)}"]
    if op == "create":
        fields = profile["catalog"]["schemes"][scheme]["fields"]
        raw = {**inputs, **spec.get("fixed", {})}
        status = raw.get("status", fields.get("status", {}).get("default"))
        lines.append(f"- **Intended standing:** {line(status) if status is not None else 'not specified'}")
        allocator = spec.get("allocate_label")
        if allocator and allocator["field"] == "code":
            lines.append(f"- **Display code:** allocated during native review ({line(allocator['prefix'])}…)")
        elif "code" in raw:
            lines.append(f"- **Display code:** {line(raw['code'])} (authored)")
    elif op == "set-field" and spec.get("field") == "status":
        status = spec.get("to", inputs.get("value"))
        lines.append(f"- **Intended standing:** {line(status) if status is not None else 'not specified'}")
        if "from" in spec:
            lines.append("- **Permitted prior standing:** " + ", ".join(map(line, spec["from"])))
    else:
        lines.append("- **Standing:** not set by this action")
    if op != "create":
        target = inputs.get("entry", inputs.get("source"))
        if target:
            lines.append(f"- **Subject identity:** {line(target)}")
    lines.append(f"- **Metadata source:** {origin}; profile SHA-256 {digest(profile)}")
    return lines


def intent_text(c, authored_profile=None):
    a = c.get("action") or {}
    inputs = dict(a.get("inputs", {}))
    title = inputs.pop("title", a.get("name", "Profile amendment"))
    body = inputs.pop("body", None)
    lines = [f"# {line(title)}", "", "**Authored intent only — not reviewed, applied or adopted by this projection.**", "",
             *intent_metadata(c, authored_profile),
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


# Field values are usually short; cap pathological ones without hiding a typical basis.
SHORT = 1000


def brief(value):
    text = line(", ".join(map(str, value)) if isinstance(value, list) else value)
    return text if len(text) <= SHORT else text[:SHORT - 1].rstrip() + "…"


def change_summary(old, new, labels):
    """Readable account of what differs between two versions of one entry.

    Reference fields are reported once, from live assertions, by target label.
    """
    links = lambda v: {(p.rsplit("/", 1)[-1], t) for _, p, t in v["assertions"]}
    before, after = links(old), links(new)
    relations = {p for p, _ in before | after}
    lines = []
    if old["title"] != new["title"]:
        lines.append(f"- **title:** {brief(old['title'])} → {brief(new['title'])}")
    a, b = old["fields"], new["fields"]
    for k in sorted((a.keys() | b.keys()) - relations):
        if a.get(k) == b.get(k):
            continue
        if k not in a:
            lines.append(f"- **{k}:** added: {brief(b[k])}")
        elif k not in b:
            lines.append(f"- **{k}:** removed (was: {brief(a[k])})")
        else:
            lines.append(f"- **{k}:** {brief(a[k])} → {brief(b[k])}")
    for rel in sorted(relations):
        added = sorted(labels.get(t, t) for p, t in after - before if p == rel)
        removed = sorted(labels.get(t, t) for p, t in before - after if p == rel)
        parts = (["added " + ", ".join(added)] if added else []) + (["removed " + ", ".join(removed)] if removed else [])
        if parts:
            lines.append(f"- **{rel} link:** " + "; ".join(parts))
    if old["bodies"] != new["bodies"]:
        lines.append("- **body:** revised")
    return lines or ["No field, link or body changes."]


def entry_text(id, old, new, labels=None):
    entry = new or old
    kind = "Added" if old is None else "Removed" if new is None else "Changed"
    lines = [f"# {kind}: {line(entry['fields'].get('code', id))} — {line(entry['title'])}", "",
             "**Disposable snapshot comparison — not publication or approval.**", "",
             f"- **Scheme:** {line(entry['scheme'])}",
             f"- **Standing ({'after' if new is not None else 'before'}):** {line(entry['fields'].get('status', 'not specified'))}",
             f"- Native identity: {id}"]
    if old is not None and new is not None:
        lines += ["", "## What changed", ""] + change_summary(old, new, labels or {})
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
    labels = {id: str(e["fields"]["code"]) for e_map in (old, new) for id, e in e_map.items() if e["fields"].get("code")}
    groups = {}
    for id in sorted(old.keys() | new.keys()):
        a, b = old.get(id), new.get(id)
        if a != b:
            e = b or a
            groups.setdefault(e["scheme"], []).append((str(e["fields"].get("code", "")), id, a, b))
    used = {}
    for scheme in sorted(groups):
        lines += [f"## {line(scheme)}", ""]
        for code, id, a, b in sorted(groups[scheme]):
            e = b or a
            name = page_name(used.setdefault(scheme, set()), code, e["title"], id)
            path = folder(scheme) + "/" + name
            write(out / path, entry_text(id, a, b, labels))
            kind = "Added" if a is None else "Removed" if b is None else "Changed"
            moved = (a and b and a["fields"].get("status") != b["fields"].get("status"))
            standing = f" ({line(a['fields'].get('status'))} → {line(b['fields'].get('status'))})" if moved else ""
            lines.append(f"- [{kind}: {line(code or id)}]({path}) — {line(e['title'])}{standing}")
        lines.append("")
    if not groups:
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
    profiles = {}
    intent_names = {}
    before = None
    submitted = record / "submitted"
    for path in sorted(submitted.glob("*.json")):
        old = authored_base / "submitted" / path.name
        if old.exists() and old.read_bytes() == path.read_bytes():
            continue
        c = read(path)
        id = entry_id(c["id"])
        if path.stem != id:
            raise ValueError("submission filename differs from identity")
        wanted = c["base"]["profile"]
        if c.get("action") and c.get("profile") is None and wanted not in profiles:
            profiles[wanted] = None
            for path_to_record, desc in ((base, bd), (authored_base, fd), (record, hd)):
                if desc["profile"] == wanted:
                    snapshot = collect(path_to_record / "baseline")
                    profiles[wanted] = snapshot[1]
                    if path_to_record == base:
                        before = snapshot
                    break
        title = (c.get("action") or {}).get("inputs", {}).get("title", "profile amendment")
        scheme = intent_scheme(c, profiles.get(wanted))
        rel = "intents/" + folder(scheme) + "/" + page_name(intent_names.setdefault(scheme, set()), None, title, id)
        write(out / rel, intent_text(c, profiles.get(wanted)))
        lines.append(f"- [Authored intent ({line(scheme)}): {line(title)}]({rel})")
    if hd != fd:
        if before is None:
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
