"""Read-only-on-main regression of the document sensor on disposable Git refs."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from document_sensor import (HERE, ROOT, checked_manifest, scan, restore_at,
                             SENSOR_ID)
from sensor import git
from simple_substrate import Store, Conflict
from luria_sdk import snapshot
from luria_sdk.runtime import TITLE


def commit(repo, message, *paths):
    git(repo, "add", "--", *paths)
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD").stdout.decode().strip()


def reject(repo, manifest):
    try:
        checked_manifest(repo, manifest)
    except Conflict:
        return
    raise AssertionError("invalid manifest accepted")


def main():
    m = json.loads((HERE/"document-justifications.json").read_text())
    anchor = m["anchor_commit"]
    ref = "refs/heads/test-document-sensor"
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        repo = work/"repo"
        git(ROOT, "clone", "--no-hardlinks", "--no-checkout", str(ROOT), str(repo))
        git(repo, "checkout", "-b", "test-document-sensor", anchor)
        git(repo, "config", "user.name", "Disposable document sensor fixture")
        git(repo, "config", "user.email", "fixture@example.invalid")
        before = (repo/"project-record/baseline/base.nq").read_bytes()
        record_id = str(uuid5(UUID(SENSOR_ID), "disposable-fixture"))
        initial = scan(repo, m, anchor, ref, "fixture", work/"initial", work/"sensor", record_id)
        assert not initial["review_required"]
        assert len(initial["clauses"]) == len(m["clauses"])
        assert all(x["observation"]["state"] == "unchanged" for x in initial["clauses"])
        assert initial["sensor_record"]["id"] == record_id and initial["sensor_id"] == SENSOR_ID
        assert len({x["sensor_entry"] for x in initial["documents"]+initial["clauses"]}) == len(m["clauses"])+len(m["documents"])

        # Check that a legitimate but unselected edit is not silently accepted
        # as full-document freshness, even if each selected text is unchanged.
        path = "docs/acceptance.md"
        original = (repo/path).read_bytes().decode("utf-8")
        (repo/path).write_bytes((original+"\nUnselected fixture sentence.\n").encode())
        unselected = commit(repo, "Unselected document edit", path)
        result = scan(repo, m, unselected, ref, "fixture", work/"unselected")
        assert result["review_required"]
        assert next(x for x in result["documents"] if x["path"] == path)["review_required"]
        assert not any(x["review_required"] for x in result["clauses"])

        # Change a pinned clause but keep its historical pin and other slices.
        clause = next(x for x in m["clauses"] if x["id"] == "acceptance/Q3-engine")
        a, b = clause["interval"]
        revised = original[:a]+"Changed engine statement."+original[b:]
        (repo/path).write_bytes(revised.encode())
        changed = commit(repo, "Change selected statement", path)
        result = scan(repo, m, changed, ref, "fixture", work/"changed")
        found = next(x for x in result["clauses"] if x["id"] == clause["id"])
        assert found["review_required"] and found["observation"]["state"] == "slice-changed"
        assert found["pin"] == next(x for x in initial["clauses"] if x["id"] == clause["id"])["pin"]
        assert (repo/"project-record/baseline/base.nq").read_bytes() == before

        # Restore original document, but change a native evidence entry in a
        # disposable snapshot. A linked clause must be flagged independently
        # of its unchanged Git bytes; unrelated sources remain unchanged.
        (repo/path).write_bytes(original.encode())
        dbpath = work/"changed-native"
        restore_at(repo, anchor, dbpath, m["native_base"])
        uid = UUID(m["sources"]["OBS-002"]["entry"])
        with Store(dbpath) as db:
            with db.transaction(actor="fixture", message="Change evidence title") as tx:
                tx.set_values(uid, TITLE, ["Changed evidence title"])
            with db.read() as view:
                base, data = snapshot(view)
        (repo/"project-record/baseline/base.json").write_text(json.dumps(base, indent=2)+"\n")
        (repo/"project-record/baseline/base.nq").write_bytes(data)
        newhead = commit(repo, "Change native evidence in fixture", path,
                         "project-record/baseline/base.json", "project-record/baseline/base.nq")
        result = scan(repo, m, newhead, ref, "fixture", work/"native")
        assert result["review_required"]
        assert result["sources"]["OBS-002"]["state"] == "changed"
        assert result["sources"]["ADR-001"]["state"] == "unchanged"
        impacted = {x["id"] for x in result["clauses"] if x["review_required"]}
        expected = {x["id"] for x in m["clauses"] if any(
            link["source"] == "OBS-002" for link in x["justifications"])}
        assert impacted == expected and impacted
        assert all(x["observation"]["state"] == "unchanged" for x in result["clauses"])

        # A wrong historical blob or non-governing source never verifies.
        invalid = deepcopy(m)
        invalid["documents"][0]["blob"] = "0"*40
        reject(repo, invalid)
        invalid = deepcopy(m)
        target = next(x for x in invalid["clauses"] if x["id"] == "acceptance/Q3-engine")
        target["justifications"][0]["source"] = "OBS-002"  # an observation never governs
        reject(repo, invalid)
        print("DOCUMENT_SENSOR_REGRESSION_OK selected_edit=true unselected_edit=true "
              "evidence_change=true immutable_pin=true invalid_attribution_refused=true")


if __name__ == "__main__":
    main()
