# scripts/test_record_documents.py
"""Generated record documents: rendering, publication, verification and refresh."""
import io
import json
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_record import generate, validate_pr, verify_baseline, read, write
from mechanism_fixture import FIXTURE, copy_record
from test_publish_record import rejected, observation, submit
from luria_sdk import restore, load, preview
from luria_sdk.documents import render_documents, check_documents
from simple_substrate import Store

DOCUMENTS = [
    {"path": "STATE.md", "title": "Record state", "sections": [
        {"kind": "descriptor", "label": "Published state"},
        {"kind": "entries", "label": "Awaiting decision", "status": ["Proposed"]},
        {"kind": "entries", "label": "Nothing here", "status": ["Nonexistent"],
         "empty": "No entries."},
        {"kind": "entries", "label": "All entries"},
    ]},
    {"path": "ROADMAP.md", "title": "Roadmap", "sections": [
        {"kind": "view", "name": "roadmap", "parameters": {"role": "contributor"},
         "optional": True},
        {"kind": "view", "name": "proposals", "parameters": {"role": "contributor"}},
    ]},
]


def quiet(fn):
    buf = io.StringIO()
    with redirect_stdout(buf):
        fn()
    return buf.getvalue()


def rendering(tmp):
    base = read(FIXTURE / "baseline/base.json")
    index = read(FIXTURE / "baseline/index.json")
    db = tmp / "render-db"
    restore(db, base, (FIXTURE / "baseline/base.nq").read_bytes(), trusted_sha256=base["sha256"])
    with Store(db) as store, store.read() as r:
        entries = [{"code": "OBS-1", "scheme": "OBSERVATION", "status": "Observed",
                    "title": "A | pipe", "id": "00000000-0000-0000-0000-000000000001"},
                   {"code": "PROP-9", "scheme": "DECISION", "status": "Proposed",
                    "title": "Pending", "id": "00000000-0000-0000-0000-000000000002"}]
        docs = render_documents(r, base, entries, DOCUMENTS)
        assert list(docs) == ["STATE.md", "ROADMAP.md"], list(docs)
        state = docs["STATE.md"]
        assert state.startswith("# Record state\n"), state
        assert "| Generation | 17 |" in state and base["head"] in state and base["sha256"] in state
        assert "| PROP-9 | DECISION | Proposed | Pending |" in state, state
        assert "OBS-1" not in state.split("## Awaiting decision")[1].split("## Nothing")[0]
        assert "No entries." in state
        assert "| DECISION | Proposed | 1 |" in state, state
        roadmap = docs["ROADMAP.md"]
        # An optional uninstalled view is omitted; installed views render exactly.
        assert preview(r, "proposals", {"role": "contributor"})["text"] in roadmap
        assert "roadmap" not in load(r)["views"]
        # Escaping keeps a table row intact.
        assert "| OBS-1 | OBSERVATION | Observed | A \\| pipe |" in state, state
        required = deepcopy(DOCUMENTS)
        required[1]["sections"][0]["optional"] = False
        rejected(lambda: render_documents(r, base, entries, required), "view is not installed")
    for bad, expect in [
        ([{"path": "CONTEXT.md", "title": "x", "sections": [{"kind": "descriptor"}]}], "reserved"),
        ([{"path": "../x.md", "title": "x", "sections": [{"kind": "descriptor"}]}], "invalid document path"),
        ([{"path": "A.md", "title": "x", "sections": []}], "sections"),
        ([{"path": "A.md", "title": "x", "sections": [{"kind": "other"}]}], "unknown section"),
        (DOCUMENTS + DOCUMENTS[:1], "duplicate document"),
        ([{"path": "A.md", "title": "x", "mirror": "../README.md", "sections": [{"kind": "descriptor"}]}], "invalid document mirror"),
        ([{"path": "A.md", "title": "x", "mirror": "/README.md", "sections": [{"kind": "descriptor"}]}], "invalid document mirror"),
        ([{"path": "A.md", "title": "x", "mirror": "README.txt", "sections": [{"kind": "descriptor"}]}], "invalid document mirror"),
        ([{"path": "A.md", "title": "x", "mirror": "README.md", "sections": [{"kind": "descriptor"}]},
          {"path": "B.md", "title": "x", "mirror": "README.md", "sections": [{"kind": "descriptor"}]}], "duplicate document mirror"),
    ]:
        rejected(lambda: check_documents(bad), expect)
    print("RECORD_DOCUMENTS_RENDER_OK")


def with_documents(record):
    config = read(record / "publication.json")
    config["documents"] = DOCUMENTS
    write(record / "publication.json", config)
    return config


def publication(tmp):
    plain = copy_record(tmp / "plain")
    documented = copy_record(tmp / "documented")
    config = with_documents(documented)
    desc = read(documented / "baseline/base.json")
    c = observation(desc, "TEST-DOC")
    submit(documented, c)
    out = tmp / "doc-out"
    generate(documented / "baseline", config, documented / "submitted" / (c["id"] + ".json"), out)
    index = read(out / "baseline/index.json")
    assert set(index["documents"]) == {"STATE.md", "ROADMAP.md"}, index.get("documents")
    for name, digest in index["documents"].items():
        assert sha256((out / "baseline" / name).read_bytes()).hexdigest() == digest
    assert "| Generation | 18 |" in (out / "baseline/STATE.md").read_text()
    assert verify_baseline(out / "baseline", config)["generation"] == 18
    # A stale, edited or missing generated document is refused.
    stale = tmp / "stale";shutil.copytree(out / "baseline", stale)
    (stale / "STATE.md").write_text("hand edited\n", encoding="utf-8")
    rejected(lambda: verify_baseline(stale, config), "derived document differs")
    (stale / "STATE.md").unlink()
    rejected(lambda: verify_baseline(stale, config), "derived document")
    # Without documents configured, publication output is unchanged.
    plain_out = tmp / "plain-out"
    submit(plain, c)
    generate(plain / "baseline", read(plain / "publication.json"), plain / "submitted" / (c["id"] + ".json"), plain_out)
    assert not (plain_out / "baseline/STATE.md").exists()
    assert "documents" not in read(plain_out / "baseline/index.json")
    for name in ("base.nq", "base.json", "CONTEXT.md"):
        assert (plain_out / "baseline" / name).read_bytes() == (out / "baseline" / name).read_bytes(), name
    print("RECORD_DOCUMENTS_PUBLICATION_OK")


def refresh(record, config):
    """Regenerate derived projections in place, as a config-change PR would."""
    from publish_record import projections, open_base
    with TemporaryDirectory() as t:
        desc, index = open_base(record / "baseline", Path(t) / "db")
        with Store(Path(t) / "db") as store, store.read() as r:
            new_index, context, docs = projections(r, desc, config, index)
    write(record / "baseline/index.json", new_index)
    (record / "baseline/CONTEXT.md").write_text(context, encoding="utf-8")
    for name, text in docs.items():
        (record / "baseline" / name).write_text(text, encoding="utf-8")


def projection_refresh(tmp):
    base = copy_record(tmp / "refresh-base")
    head = copy_record(tmp / "refresh-head")
    config = with_documents(head)
    # Config changed but projections left stale: refused.
    log = lambda: quiet(lambda: validate_pr(base, head, tmp / "refresh-stale"))
    rejected(log, "derived")
    refresh(head, config)
    out = quiet(lambda: validate_pr(base, head, tmp / "refresh-out"))
    assert "PROJECTION_REFRESH_VERIFIED" in out, out
    # A refresh cannot carry a native change, archive or submission.
    tampered = tmp / "refresh-tampered";shutil.copytree(head, tampered)
    desc = read(tampered / "baseline/base.json")
    submit(tampered, observation(desc, "TEST-SNEAK"))
    rejected(lambda: quiet(lambda: validate_pr(base, tampered, tmp / "refresh-t1")), "projection refresh")
    forged = tmp / "refresh-forged";shutil.copytree(head, forged)
    (forged / "baseline/STATE.md").write_text("forged\n", encoding="utf-8")
    rejected(lambda: quiet(lambda: validate_pr(base, forged, tmp / "refresh-t2")), "derived document differs")
    # An unchanged config with unchanged projections remains a no-op.
    out = quiet(lambda: validate_pr(head, head, tmp / "refresh-noop"))
    assert "BASELINE_UNCHANGED" in out, out
    print("RECORD_DOCUMENTS_REFRESH_OK")


def mirrors(tmp):
    """A document may be mirrored to a repository path; CI requires an exact copy."""
    from refresh_projections import refresh as refresh_record
    root = tmp / "mirror-repo"
    base = copy_record(root / "base" / "project-record")
    head = copy_record(root / "head" / "project-record")
    config = read(head / "publication.json")
    config["documents"] = deepcopy(DOCUMENTS)
    config["documents"][0]["mirror"] = "docs/STATE-COPY.md"
    write(head / "publication.json", config)
    mirror = head.parent / "docs/STATE-COPY.md"
    # The refresh tool regenerates the baseline and writes the mirror.
    quiet(lambda: refresh_record(head))
    assert mirror.read_bytes() == (head / "baseline/STATE.md").read_bytes()
    out = quiet(lambda: validate_pr(base, head, tmp / "mirror-out"))
    assert "PROJECTION_REFRESH_VERIFIED" in out, out
    # A hand edit or a missing mirror is refused on any publication path.
    mirror.write_text("hand edited\n", encoding="utf-8")
    rejected(lambda: quiet(lambda: validate_pr(base, head, tmp / "mirror-t1")), "document mirror differs: docs/STATE-COPY.md")
    mirror.unlink()
    rejected(lambda: quiet(lambda: validate_pr(base, head, tmp / "mirror-t2")), "document mirror missing: docs/STATE-COPY.md")
    quiet(lambda: refresh_record(head))
    out = quiet(lambda: validate_pr(head, head, tmp / "mirror-noop"))
    assert "BASELINE_UNCHANGED" in out, out
    print("RECORD_DOCUMENTS_MIRROR_OK")


def view_fields(tmp):
    """Extra projected view variables reach templates as plain e.fields."""
    from luria_sdk import install, invoke
    profile = {"format": 1, "checks": [], "catalog": {"schemes": {"ITEM": {"title": "Item", "fields": {
        "code": {"kind": "text", "many": False},
        "rank": {"kind": "vocabulary", "many": False, "closed": True, "terms": {"P0": {}, "P1": {}}}}}}},
        "actions": {"add": {"operation": "create", "scheme": "ITEM", "inputs": ["code", "rank"], "required": ["code", "rank"]}},
        "views": {
            "ranked": {"parameters": {"role": ["reader"]}, "template": "ranked", "query":
                "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?ref ?rank ?code WHERE { #PARAMETERS "
                "?id sf:scheme \"ITEM\" ; <urn:luria:surface:v1:field/rank> ?rank ; <urn:luria:surface:v1:field/code> ?code . "
                "?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?rank ?code"},
            "plain": {"parameters": {"role": ["reader"]}, "template": "plain", "query":
                "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> SELECT ?ref WHERE { #PARAMETERS "
                "?id sf:scheme \"ITEM\" . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . }"}},
        "templates": {
            "ranked": "{% for e in entries %}{{ e.fields.rank }} {{ e.fields.code }}: {{ e.text }}\n{% endfor %}",
            "plain": "{% for e in entries %}{{ e.text }}\n{% endfor %}"}}
    with Store(tmp / "fields-db") as db:
        install(db, profile, actor="Test fixture")
        for code, rank in (("B", "P1"), ("A", "P1"), ("C", "P0")):
            invoke(db, "add", {"title": code, "body": "Body " + code, "code": code, "rank": rank},
                   actor="Test fixture", reason="Exercise view fields")
        with db.read() as r:
            ranked = preview(r, "ranked", {"role": "reader"})
            assert ranked["text"] == "P0 C: Body C\nP1 A: Body A\nP1 B: Body B\n", ranked["text"]
            assert ranked["entries"][0]["fields"] == {"rank": "P0", "code": "C"}
            plain = preview(r, "plain", {"role": "reader"})
            assert all(set(e) == {"reference", "text"} for e in plain["entries"]), plain["entries"]
    print("RECORD_DOCUMENTS_VIEW_FIELDS_OK")


def main():
    with TemporaryDirectory() as t:
        tmp = Path(t)
        view_fields(tmp)
        rendering(tmp)
        publication(tmp)
        projection_refresh(tmp)
        mirrors(tmp)
    print("RECORD_DOCUMENTS_OK")


if __name__ == "__main__":
    main()
