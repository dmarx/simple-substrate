# scripts/export_luria.py
"""Export the published native record as a Markdown record in upstream Luria's layout.

Each entry becomes `record/<prefix>.d/<CODE>.md`: YAML frontmatter holding its
status, title, fields and references (as codes), then `# CODE: title` and its
body. `luria.yaml` declares one scheme per code prefix, with the native
profile's vocabularies, required fields and reference targets. Codes that do
not have the `PREFIX-NNN` shape upstream Luria allocates (relayed observations
such as `OBS-LURIA-023`) take the next free number and keep the old spelling
under `formerly:`, which upstream Luria resolves and `luria link --fix`
rewrites. Prose is exported as written.

    python -I scripts/export_luria.py --record project-record --output markdown-record
"""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from uuid import UUID

S = "urn:luria:surface:v1:"
SS = "urn:simple-substrate:v3:"
CODE = re.compile(r"([A-Z]+)-(\d+)")
IN_FORCE = ("Active", "Observed", "Defined", "Described", "Current", "Specified", "Proposed")
ISSUES = "https://github.com/dmarx/simple-substrate/issues/{n}"


@dataclass(frozen=True)
class Entry:
    id: str
    scheme: str
    code: str
    title: str
    status: str
    fields: dict
    refs: dict
    body: str


# --- reading the native record -------------------------------------------------------------

def _rows(view, sparql):
    return list(view.query(sparql))


def read_entries(view, catalog):
    """Every catalogued entry with its fields, ordered references and body."""
    entries = []
    for row in _rows(view, f"SELECT ?e ?s WHERE {{ ?e a <{SS}Object> ; <{S}scheme> ?s }}"):
        iri, scheme = row["e"].value, row["s"].value
        spec = catalog["schemes"][scheme]["fields"]
        values = {}
        for r in _rows(view, f"SELECT ?p ?o WHERE {{ <{iri}> ?p ?o FILTER(STRSTARTS(STR(?p), \"{S}field/\")) }}"):
            values.setdefault(r["p"].value[len(S) + 6:], []).append(r["o"].value)
        fields = {name: (sorted(v) if spec.get(name, {}).get("many") else _one(v, iri, name))
                  for name, v in values.items() if name not in ("code", "status")}
        refs = {}
        for r in _rows(view, f"""SELECT ?p ?t ?i WHERE {{ ?a a <{SS}Assertion> ; <{SS}source> <{iri}> ;
                                 <{SS}predicate> ?p ; <{SS}target> ?t . OPTIONAL {{ ?a <{S}index> ?i }}
                                 FILTER(STRSTARTS(STR(?p), "{S}relation/")) }}"""):
            refs.setdefault(r["p"].value[len(S) + 9:], []).append((int(r["i"].value) if r["i"] else 0, r["t"].value))
        refs = {k: [_uuid(t) for _, t in sorted(v)] for k, v in refs.items()}
        title = _rows(view, f"SELECT ?t WHERE {{ <{iri}> <{S}title> ?t }}")
        entries.append(Entry(_uuid(iri), scheme, _one(values["code"], iri, "code"),
                             title[0]["t"].value if title else "", _one(values["status"], iri, "status"),
                             fields, refs, _body(view, iri)))
    return sorted(entries, key=lambda e: e.code)


def _one(values, iri, name):
    if len(values) != 1:
        raise ValueError(f"{iri}: expected one {name}, found {len(values)}")
    return values[0]


def _uuid(iri):
    return iri.rsplit("/", 1)[-1]


def _body(view, iri):
    refs = _rows(view, f"SELECT ?r WHERE {{ ?r a <{SS}MaterialReference> ; <{SS}owner> <{iri}> ; <{SS}role> <{S}body> }}")
    if len(refs) > 1:
        raise ValueError(f"{iri}: more than one body")
    return view.material(UUID(_uuid(refs[0]["r"].value))).text if refs else ""


# --- codes ---------------------------------------------------------------------------------

def allocate(entries):
    """Final code per entry id, and the former spelling of each renumbered one."""
    codes, formerly, odd = {}, {}, {}
    prefixes, width, top = {}, {}, {}
    for e in entries:
        m = CODE.fullmatch(e.code)
        if m:
            codes[e.id] = e.code
            prefixes.setdefault(e.scheme, Counter())[m[1]] += 1
            width[m[1]] = max(width.get(m[1], 0), len(m[2]))
            top[m[1]] = max(top.get(m[1], 0), int(m[2]))
        else:
            odd.setdefault(e.scheme, []).append(e)
    for scheme, group in odd.items():
        if scheme not in prefixes:
            raise ValueError(f"{scheme} has no standard code to number its entries from")
        prefix = prefixes[scheme].most_common(1)[0][0]
        for e in sorted(group, key=lambda e: e.code):
            top[prefix] += 1
            codes[e.id] = f"{prefix}-{top[prefix]:0{width[prefix]}d}"
            formerly[e.id] = e.code
    return codes, formerly


def _prefixes(entries, codes):
    out = {}
    for e in entries:
        out.setdefault(e.scheme, set()).add(codes[e.id].split("-")[0])
    return {k: sorted(v) for k, v in out.items()}


# --- configuration -------------------------------------------------------------------------

def _name(scheme, field):
    return f"{scheme.lower()}-{field}".replace("_", "-")


def _rules(spec):
    out = {}
    if spec.get("required"):
        out["required"] = True
    if spec.get("many"):
        out["many"] = True
    if spec.get("required_when"):
        out["required_when"] = {spec["required_when"]["on"]: list(spec["required_when"]["values"])}
    return out


def config(catalog, entries):
    """luria.yaml for the exported record: one scheme per code prefix."""
    codes, _ = allocate(entries)
    prefixes = _prefixes(entries, codes)
    vocabularies, schemes = {}, {}
    for scheme, names in sorted(prefixes.items()):
        spec = catalog["schemes"][scheme]
        fields, references, requires = {}, {}, []
        statuses = list(spec["fields"]["status"]["terms"])
        for field, f in spec["fields"].items():
            if field == "code":
                continue
            if f["kind"] == "vocabulary":
                vocab = _name(scheme, field)
                vocabularies[vocab] = {term: dict(meta) for term, meta in f["terms"].items()}
                fields[field] = {"vocabulary": vocab, **({} if field == "status" else _rules(f))}
            elif f["kind"] == "reference":
                targets = sorted(p for t in f["targets"] for p in prefixes.get(t, []))
                references[field] = {"scheme": targets[0] if len(targets) == 1 else targets,
                                     "many": bool(f.get("many")), "required": bool(f.get("required")),
                                     **({"required_when": _rules(f)["required_when"]} if f.get("required_when") else {})}
            else:
                rules = _rules(f)
                if rules.pop("required", False):
                    requires.append(field)
                if rules:
                    fields[field] = rules
        body = {"title": spec.get("title", scheme), "fields": fields}
        if requires:
            body["requires"] = requires
        if spec.get("blurb"):
            body["blurb"] = spec["blurb"]
        body["active"] = next(t for t in IN_FORCE if t in statuses)
        if "Superseded" in statuses and "supersedes" in references:
            own = references["supersedes"]["scheme"]
            references["supersedes"]["converse"] = "superseded_by"
            references["superseded_by"] = {"scheme": own, "many": True, "required": False,
                                           "converse": "supersedes", "derived": True}
            body.update(retires_on="Superseded", successor="superseded_by")
        if references:
            body["references"] = references
        for prefix in names:
            title = body["title"] if len(names) == 1 else f"{body['title']} ({prefix})"
            schemes[prefix] = {"dir": f"record/{prefix.lower()}.d", **body, "title": title}
    return {"issue_url": ISSUES, "vocabularies": vocabularies, "schemes": schemes}


# --- documents -----------------------------------------------------------------------------

def document(entry, codes, formerly=None, catalog=None, exists=lambda path: False):
    """One entry as an upstream Luria document. A reference the catalog declares single is written as one code."""
    spec = catalog["schemes"][entry.scheme]["fields"] if catalog else {}
    meta = {"status": entry.status, "title": entry.title}
    if formerly:
        meta["formerly"] = [formerly]
    meta.update(entry.fields)
    for field, ids in entry.refs.items():
        many = spec.get(field, {}).get("many", True)
        meta[field] = [codes[i] for i in ids] if many or len(ids) != 1 else codes[ids[0]]
    body = rebase_links(entry.body.strip(), exists)
    head = f"# {codes[entry.id]}: {entry.title}\n"
    return "---\n" + yaml(meta) + "---\n\n" + head + (f"\n{body}\n" if body else "")


# --- links ---------------------------------------------------------------------------------

BLOB = "https://github.com/dmarx/simple-substrate/blob/main/"
LINK = re.compile(r"\]\(([^)\s#]+)(#[^)\s]*)?\)")


def rebase_links(text, exists):
    """Point relative links at files of this repository to their GitHub URLs.

    The native record's prose was written relative to the repository root, where its
    documents render; exported under `markdown-record/record/<scheme>.d/` those paths
    break. A link whose target `exists(path)` is rewritten; any other is left as written.
    """
    def fix(m):
        path, anchor = m[1], m[2] or ""
        if re.match(r"[a-z]+:", path) or not exists(path):
            return m[0]
        return f"]({BLOB}{path}{anchor})"
    return LINK.sub(fix, text)


# --- YAML ----------------------------------------------------------------------------------

def _scalar(value):
    if value is True or value is False:
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


def _block(text):
    """A literal block indicator for multi-line text, or None if a quoted scalar is safer."""
    first = next((line for line in text.split("\n") if line), "")
    if "\r" in text or first[:1].isspace() or text.endswith("\n\n"):
        return None
    return "|" if text.endswith("\n") else "|-"


def yaml(obj, indent=0):
    """A small YAML emitter for nested dicts, lists and scalars (strings quoted, multi-line as blocks)."""
    pad, out = " " * indent, []
    for key, value in obj.items():
        if isinstance(value, dict):
            out.append(f"{pad}{key}: {{}}\n" if not value else f"{pad}{key}:\n" + yaml(value, indent + 2))
        elif isinstance(value, (list, tuple)):
            out.append(f"{pad}{key}: []\n" if not value else
                       f"{pad}{key}:\n" + "".join(f"{pad}- {_scalar(v)}\n" for v in value))
        elif isinstance(value, str) and "\n" in value and (style := _block(value)):
            lines = value[:-1].split("\n") if value.endswith("\n") else value.split("\n")
            out.append(f"{pad}{key}: {style}\n" + "".join(f"{pad}  {line}\n" if line else "\n" for line in lines))
        else:
            out.append(f"{pad}{key}: {_scalar(value)}\n")
    return "".join(out)


# --- export --------------------------------------------------------------------------------

README = """# Markdown record

Generated by `scripts/export_luria.py` from the native record in `project-record/` at generation {generation}. It is laid out for upstream [Luria](https://github.com/dmarx/luria): run `luria lint` from this directory.

Each scheme of the native profile became one Luria scheme per code prefix, so DECISION became `ADR`, `DEC` and `PROP`. Relayed observations whose codes lacked the `PREFIX-NNN` shape were renumbered and keep their old spelling under `formerly:`.

Prose is exported as written. Codes and issue numbers in it are bare, not links, so `luria lint` reports them until `luria link --fix` runs. Review that run: relayed observations quote other records, so some of their codes and `#N` issue numbers belong to those records, not this one. Links into this repository were rewritten to GitHub URLs; links into other records (nucleation's claims and cases, the telemetry record's `[[TEL:…]]` identities) are left as written.
"""


def export(record, output):
    """Restore the published baseline and write the Markdown record to `output`, which must not exist."""
    from luria_sdk import restore, load
    from simple_substrate import Store
    output = Path(output)
    if output.exists():
        raise FileExistsError(f"{output} exists; export into a new directory")
    baseline = Path(record) / "baseline"
    desc = json.loads((baseline / "base.json").read_text())
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "db"
        restore(db, desc, (baseline / "base.nq").read_bytes(), trusted_sha256=desc["sha256"])
        with Store(db) as store, store.read() as view:
            catalog = load(view)["catalog"]
            entries = read_entries(view, catalog)
    codes, formerly = allocate(entries)
    cfg = config(catalog, entries)
    root = Path(record).resolve().parent
    exists = lambda path: ".." not in Path(path).parts and (root / path).is_file()
    output.mkdir(parents=True)
    (output / "luria.yaml").write_text("# Generated by scripts/export_luria.py; edit freely once seeded.\n" + yaml(cfg))
    (output / "README.md").write_text(README.format(generation=desc["generation"]))
    for e in entries:
        path = output / cfg["schemes"][codes[e.id].split("-")[0]]["dir"] / f"{codes[e.id]}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(document(e, codes, formerly.get(e.id), catalog, exists))
    return entries, codes, formerly


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--record", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    entries, codes, formerly = export(a.record, a.output)
    print(f"EXPORTED {len(entries)} entries to {a.output}; renumbered {len(formerly)}", flush=True)
    for id, old in sorted(formerly.items(), key=lambda x: x[1]):
        print(f"  {old} -> {codes[id]}")


if __name__ == "__main__":
    main()
