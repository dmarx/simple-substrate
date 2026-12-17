# experiments/git-file-sensor/test_span_attribution.py
"""Native attribution of citation spans, rehearsed on a disposable replica.

The published record at HEAD is restored, every span in the documentation
at HEAD becomes one SPAN_CITATION contribution, and each is reviewed and
applied in turn. Applying here authorizes nothing: the replica is discarded.
"""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_substrate import Conflict, Store
from luria_sdk import review, apply, load, snapshot
from luria_sdk.concurrent import first_identity
from luria_sdk.runtime import SCHEME, field, live_links, uid
from pyoxigraph import Literal
from native_sources import ROOT, restore_at
import span_attribution as sa
import span_sensor as sp


def refused(fn, expect):
    try:
        fn()
    except Conflict as exc:
        assert expect in str(exc), str(exc)
        return
    raise AssertionError("accepted: " + expect)


def span(*citations, review_required=False):
    return {"path": "docs/x.md", "id": "s", "line": 3, "reason": "why", "text_sha256": "ab" * 32,
            "citations": list(citations), "review_required": review_required}


def native(relation, label, scheme):
    return {"relation": relation, "target": label, "stamp": "0123456789ab", "kind": "native-entry",
            "scheme": scheme, "state": "unchanged"}


INDEX = {"ADR-001": {"entry": "11111111-1111-4111-8111-111111111111", "scheme": "DECISION", "status": "Active"},
         "OBS-002": {"entry": "22222222-2222-4222-8222-222222222222", "scheme": "OBSERVATION", "status": "Observed"},
         "SEC-001": {"entry": "33333333-3333-4333-8333-333333333333", "scheme": "SECTION", "status": "Active"}}


def grammar():
    old = {"catalog": {"schemes": {}}, "actions": {}, "views": {}, "templates": {}}
    p = sa.extend(old)
    assert sa.SCHEME_NAME in p["catalog"]["schemes"] and old["catalog"]["schemes"] == {}
    fields = p["catalog"]["schemes"][sa.SCHEME_NAME]["fields"]
    assert fields["governed_by"] == {**fields["governed_by"], "kind": "reference", "targets": ["DECISION"]}
    assert fields["evidence"]["targets"] == ["OBSERVATION"]
    assert p["actions"][sa.ACTION]["scheme"] == sa.SCHEME_NAME
    assert sa.extend(p) == p, "re-extending an extended profile is a no-op"
    clash = json.loads(json.dumps(p))
    clash["actions"][sa.ACTION]["label"] = "something else"
    refused(lambda: sa.extend(clash), "incompatible")


def inputs():
    ci = {"relation": "evidence", "target": "ci:1/2", "stamp": None, "kind": "ci-observation",
          "state": "historical-reference"}
    test = {"relation": "specified-by", "target": "tests/test_a.py::test_b", "stamp": "abcdefabcdef",
            "kind": "test", "state": "unchanged"}
    s = span(native("governed-by", "ADR-001", "DECISION"), native("evidence", "OBS-002", "OBSERVATION"), ci, test)
    got = sa.inputs_for(s, INDEX, "f" * 40)
    assert got["governed_by"] == [INDEX["ADR-001"]["entry"]]
    assert got["evidence"] == [INDEX["OBS-002"]["entry"]]
    assert "standing_of" not in got, "an empty relation is left out, not sent empty"
    address = json.loads(got["span"])
    assert address == {"commit": "f" * 40, "path": "docs/x.md", "span": "s", "text_sha256": "ab" * 32}
    cited = [json.loads(c) for c in got["citations"]]
    assert [c["target"] for c in cited] == ["ADR-001", "OBS-002", "ci:1/2", "tests/test_a.py::test_b"]
    assert cited[0]["stamp"] == "0123456789ab" and cited[2]["stamp"] is None
    assert "docs/x.md" in got["body"] and "why" in got["body"]
    # The same span always yields the same contribution; a changed span a new one.
    assert sa.contribution_id(s) == sa.contribution_id(json.loads(json.dumps(s)))
    assert sa.contribution_id(s) != sa.contribution_id({**s, "text_sha256": "cd" * 32})
    assert sa.contribution_id(s) != sa.contribution_id({**s, "reason": "another"})
    refused(lambda: sa.inputs_for(span(native("governed-by", "ADR-001", "DECISION"), review_required=True),
                                  INDEX, "f" * 40), "needs review")
    refused(lambda: sa.inputs_for(span(native("evidence", "SEC-001", "SECTION")), INDEX, "f" * 40),
            "SECTION")
    refused(lambda: sa.inputs_for(span(native("governed-by", "ADR-404", "DECISION")), INDEX, "f" * 40),
            "ADR-404")


def states():
    one, two, three = (span(native("governed-by", "ADR-001", "DECISION")) for _ in range(3))
    two["id"], three["id"] = "t", "u"
    report = {"spans": [one, two, three]}
    with TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        archived = repo/sa.ARCHIVE/str(sa.contribution_id(one))
        archived.mkdir(parents=True)
        (archived/"receipt.json").write_text("{}")
        (repo/sa.SUBMITTED).mkdir(parents=True)
        (repo/sa.SUBMITTED/(str(sa.contribution_id(two)) + ".json")).write_text("{}")
        got = sa.standing(repo, None, report)
    assert [got["docs/x.md#" + k]["state"] for k in "stu"] == ["published", "submitted", "unattributed"]
    assert got["docs/x.md#u"]["contribution"] == str(sa.contribution_id(three))


def rehearsal():
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    report = sp.scan(ROOT, head)
    assert report["spans"], "the documentation carries citation spans"
    with TemporaryDirectory() as tmp, sp.Sources(ROOT, head) as sources:
        path = Path(tmp)/"record"
        restore_at(ROOT, head, path)
        with Store(path) as db:
            prepared = sa.prepare(db, report, sources.index())
            assert len(prepared) == len(report["spans"])
            for c in prepared:
                v = review(db, c)
                assert v["eligible"] and all(x["satisfied"] or x.get("severity") == "advisory"
                                             for x in v["checks"]), json.dumps(v, indent=1)[:3000]
                apply(db, c, v)
            with db.read() as r:
                assert sa.SCHEME_NAME in load(r)["catalog"]["schemes"]
                for c, s in zip(prepared, report["spans"]):
                    entry = first_identity(c["id"])
                    assert r.values(entry, SCHEME) == frozenset([Literal(sa.SCHEME_NAME)])
                    for relation, (name, _) in sa.NATIVE.items():
                        wanted = {sources.index()[x["target"]]["entry"] for x in s["citations"]
                                  if x["relation"] == relation and x["kind"] == "native-entry"}
                        assert {str(uid(x["t"])) for x in live_links(r, entry, name)} == wanted
                    stored = json.loads(next(iter(r.values(entry, field("span")))).value)
                    assert (stored["path"], stored["span"]) == (s["path"], s["id"])
                    assert r.find_commit(UUID(c["id"])) is not None
                _, raw = snapshot(r)
                assert b"<!-- cite" not in raw, "documentation text stays in Git"
    print("SPAN_ATTRIBUTION_REHEARSED", json.dumps({"spans": len(prepared)}))


def main():
    grammar()
    inputs()
    states()
    rehearsal()
    print("SPAN_ATTRIBUTION_OK")


if __name__ == "__main__":
    main()
