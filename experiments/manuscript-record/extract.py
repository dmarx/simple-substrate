# experiments/manuscript-record/extract.py
"""Extract the manuscript governance-of-possibility and the entries it cites from nucleation.

Reads one pinned nucleation commit with `git show`, never the working tree,
and writes data/import.json: the manuscript's parts, every cited CLAIM,
TERM, QUESTION, CASE and THEORY (as READING) with the standing nucleation
gives it and the standing the manuscript states for it, and the relations
among them. A relation whose other end the manuscript does not cite is
counted, not silently dropped (DP-010).

    python -I experiments/manuscript-record/extract.py --nucleation ../nucleation --commit <sha>
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import fire
from loguru import logger
import yaml

WORK = "scratch/manuscripts/governance-of-possibility"
SCHEMES = {"CLAIM": "claims", "TERM": "terms", "QUESTION": "questions", "CASE": "cases", "THEORY": "theory"}
LOCAL = {"THEORY": "READING"}
CODE = re.compile(r"\b(CLAIM|TERM|QUESTION|CASE|THEORY)-\d+\b")
STANDING = ("Active", "Proposed", "Deferred", "Rejected", "Superseded", "Open", "Answered", "Dissolved")
# "(CLAIM-582, Active, demonstrated)" or "CLAIM-1180, Active since ..."; links already stripped.
STATED = re.compile(r"\b((?:CLAIM|TERM|QUESTION|CASE|THEORY)-\d+)(?:\]\([^)]*\))?, (" + "|".join(STANDING) + r")\b")
# Relations nucleation holds, kept when both ends are cited: field -> local field.
RELATIONS = {
    "CLAIM": {"rests_on": "rests_on", "grounds": "grounds", "uses": "uses", "answers": "answers",
              "bears_on": "bears_on", "complements": "complements", "objects_to": "objects_to"},
    "TERM": {"refines": "refines"},
    "QUESTION": {"refines": "refines"},
    "CASE": {"illustrates": "illustrates", "counterexample_to": "counterexample_to"},
    "THEORY": {},
}
VOICE = {"thesis", "counter", "granted", "disclaimed", "supposed"}


def show(repo, commit, path):
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"], check=True,
                          capture_output=True, text=True).stdout


def ls(repo, commit, path):
    out = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", f"{commit}:{path}"],
                         check=True, capture_output=True, text=True).stdout
    return sorted(out.split())


def front(text):
    _, head, body = text.split("---\n", 2)
    return yaml.safe_load(head), body


def summary(meta, body, limit=1500):
    """The entry's own summary, else the first paragraphs of its body, cut at a paragraph."""
    s = " ".join(str(meta.get("summary") or "").split())
    if not s:
        paras = [p.strip() for p in body.split("\n\n") if p.strip() and not p.lstrip().startswith(("#", "<!--"))]
        s = "\n\n".join(paras[:2])
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + " …"


def parts(repo, commit):
    out = []
    for i, name in enumerate(n for n in ls(repo, commit, WORK) if re.match(r"\d\d-.*\.md$", n)):
        text = show(repo, commit, f"{WORK}/{name}")
        heading = next(l for l in text.splitlines() if l.startswith("# ") or l.startswith("## "))
        out.append({"key": name[:2], "file": name, "order": i, "title": heading.lstrip("# ").strip(),
                    "text": text})
    return out


def main(nucleation: str = "../nucleation", commit: str = "HEAD", out: str = ""):
    repo = Path(nucleation).resolve()
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", commit], check=True,
                            capture_output=True, text=True).stdout.strip()
    sections = parts(repo, commit)
    cited, stated = defaultdict(list), defaultdict(list)
    for s in sections:
        plain = re.sub(r"\]\([^)]*\)", "]", s["text"])
        for m in CODE.finditer(plain):
            if s["key"] not in cited[m.group(0)]:
                cited[m.group(0)].append(s["key"])
        for m in STATED.finditer(plain):
            stated[m.group(1)].append({"section": s["key"], "standing": m.group(2)})
    entries, dangling = [], Counter()
    for code in sorted(cited, key=lambda c: (c.split("-")[0], int(c.split("-")[1]))):
        scheme = code.split("-")[0]
        meta, body = front(show(repo, commit, f"record/{SCHEMES[scheme]}.d/{code}.md"))
        says = [x["standing"] for x in stated.get(code, [])]
        fields = {"status": meta.get("status", "Active"),
                  "stated": Counter(says).most_common(1)[0][0] if says else "Unstated"}
        for k in ("role", "warrant", "defeated_if", "promote_when", "standing", "kind"):
            if meta.get(k) is not None:
                fields[k] = " ".join(str(meta[k]).split()) if isinstance(meta[k], str) else meta[k]
        if fields.get("role") not in VOICE | {None}:
            raise ValueError(f"{code}: unexpected role {fields['role']}")
        links = {}
        for theirs, ours in RELATIONS[scheme].items():
            targets = meta.get(theirs) or []
            kept = [t for t in targets if t in cited]
            dangling[f"{scheme}.{theirs}"] += len(targets) - len(kept)
            if kept:
                links[ours] = kept
        entries.append({"key": code, "scheme": LOCAL.get(scheme, scheme), "title": str(meta["title"]),
                        "body": summary(meta, body), "fields": fields, "links": links,
                        "cited_in": cited[code], "stated_all": stated.get(code, []),
                        "source": f"nucleation@{commit}:record/{SCHEMES[scheme]}.d/{code}.md"})
    for s in sections:
        s.pop("text")
        s["source"] = f"nucleation@{commit}:{WORK}/{s['file']}"
    result = {"pin": {"nucleation": commit, "work": WORK}, "sections": sections, "entries": entries,
              "relations_outside_the_cited_set": dict(sorted(dangling.items()))}
    path = Path(out or Path(__file__).parent / "data" / "import.json")
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    logger.info(f"{len(entries)} entries, {len(sections)} parts, pinned at {commit[:12]} -> {path}")


if __name__ == "__main__":
    fire.Fire(main)
