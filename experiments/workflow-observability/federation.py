"""Two independently configured records, bounded migration and pinned remote reads."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import UUID, NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ontology import ACTION, SCHEME, VIEW
from rehearse import RECORD, HERE, events, import_events, report
from interchange import (ACTOR, META, PIN, IMPORT, identify, require_record,
    describe, selection, export_scheme, import_selection, initialize, make_pin,
    resolve_pin, attach_pin)
from simple_substrate import Store, Conflict, Missing, entity_iri, Interval, Selection
from luria_sdk import load, snapshot, restore, invoke, preview
from luria_sdk.runtime import digest, canonical, field, DIGEST, PROFILE, PREFIX
from pyoxigraph import Literal

SOURCE = "f3c491c4-73be-4bd4-a7c9-419036f1225c"
TELEMETRY = "dd32084c-7a5d-4a1d-80f0-cfe2fc490845"
PROJECT = "367d57e2-914e-45de-8a31-45abca195772"
DIRECT = "24178e11-b970-4795-abaa-895de531269c"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True)+"\n", encoding="utf-8")

def refused(fn):
    try:
        fn()
    except (Conflict, Missing):
        return
    raise AssertionError("expected refusal")

P = "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "
CODE = "<urn:luria:surface:v1:field/code>"
GENERIC_CHECKS = [
    {"name": "missing-code", "expect": "empty",
     "query": P + "SELECT ?id WHERE { ?id sf:scheme ?scheme . OPTIONAL { ?id " + CODE + " ?code } FILTER(!BOUND(?code)) }"},
    {"name": "duplicate-code", "expect": "empty",
     "query": P + "SELECT ?code WHERE { ?a sf:scheme ?sa ; " + CODE + " ?code . ?b sf:scheme ?sb ; " + CODE + " ?code . FILTER(?a != ?b) }"},
    {"name": "missing-body", "expect": "empty",
     "query": P + "SELECT ?id WHERE { ?id sf:scheme ?scheme ; " + CODE + " ?code . "
                  "OPTIONAL { ?r a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } FILTER(!BOUND(?r)) }"},
    {"name": "ambiguous-body", "expect": "empty",
     "query": P + "SELECT ?id WHERE { ?id sf:scheme ?scheme ; " + CODE + " ?code . ?r a ss:MaterialReference ; ss:owner ?id ; "
                  "ss:role sf:body . ?s a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . FILTER(?r != ?s) }"},
]

def restore_from(path, source):
    base = read(source/"base.json")
    restore(path, base, (source/"base.nq").read_bytes(), trusted_sha256=base["sha256"])

def telemetry_profile(source):
    """An explicit destination policy decision, not automatic schema slicing."""
    p = {"format": 1,
         "catalog": {"schemes": {SCHEME: deepcopy(source["catalog"]["schemes"][SCHEME])}, "views": {}},
         "actions": {ACTION: deepcopy(source["actions"][ACTION])},
         "views": {VIEW: deepcopy(source["views"][VIEW])},
         "templates": {VIEW: source["templates"][VIEW]},
         "checks": []}
    # Only the generic shape checks, with no knowledge-scheme dependency. The
    # source's installed profile no longer carries them (they became native
    # CHECK entries), so the destination states them itself, in GL-019 form.
    p["checks"] = deepcopy(GENERIC_CHECKS)
    return p

def store_snapshot(db, output):
    with db.read() as r:
        state = snapshot(r)
    output.mkdir(parents=True, exist_ok=True)
    write(output/"base.json", state[0])
    (output/"base.nq").write_bytes(state[1])
    return state

def exact_slice(view, content):
    """Read every current triple on selected native subjects, including fragments."""
    subjects = {str(entity_iri(UUID(row["id"]))) for k in ("objects","references","assertions") for row in content[k]}
    subjects |= {"<urn:simple-substrate:v3:fragment/" + row["id"] + ">" for row in content["fragments"]}
    return {(str(r["s"]), str(r["p"]), str(r["o"])) for r in view.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o }") if str(r["s"]) in subjects}

def strip_profile_digest(content):
    c = deepcopy(content)
    for family in ("objects", "references", "assertions"):
        for row in c[family]:
            row["properties"].pop(DIGEST, None)
    return c

def occurrence_fixture(root, profile, rows):
    """Test transferable internal occurrences, selections and attribution."""
    source = str(uuid5(NAMESPACE_URL, "fixture-interchange-source"))
    dest = str(uuid5(NAMESPACE_URL, "fixture-interchange-destination"))
    initialize(root/"occurrence-source", source, profile)
    with Store(root/"occurrence-source") as db:
        assert import_events(db, rows[:2]) == 2
        with db.read() as r:
            a,b = sorted(selection(r, SCHEME))
        with db.transaction(actor=ACTOR, message="Fixture internal occurrences") as tx:
            edge = tx.connect(a, META+"related-to", b)
            tx.set_values(edge, META+"note", ["attributed occurrence"])
            retired = tx.connect(b, META+"previously-related-to", a)
            tx.retire(retired)
            fragment = tx.introduce("0123456789", ["Original author"], source="fixture:source")
            ref = tx.attach(a, META+"excerpt", Selection(fragment, (Interval(2,5), Interval(7,9))))
            tx.set_values(ref, META+"note", ["selection metadata"])
            obsolete = tx.attach(b, META+"old-excerpt", fragment)
            tx.retire(obsolete)
        with db.read() as r:
            bundle = export_scheme(r, source, SCHEME)
            expected = exact_slice(r, bundle["selection"])
            assert len(bundle["selection"]["assertions"]) == 2
            assert r.material(ref).text == "23478"
        initialize(root/"occurrence-dest", dest, profile)
        with Store(root/"occurrence-dest") as other:
            with other.read() as r: base = snapshot(r)[0]
            import_selection(other, dest, bundle, trusted_digest=digest(bundle), expected_base=base)
            with other.read() as r:
                assert describe(r, selection(r, SCHEME)) == bundle["selection"]
                assert exact_slice(r, bundle["selection"]) == expected
                assert r.material(ref).text == "23478"
                assert r.entity(retired).retired and r.entity(obsolete).retired
        with db.transaction(actor=ACTOR, message="Fixture unsupported composition") as tx:
            address = tx.compose([fragment])
            tx.attach(a, META+"composition", address)
        with db.read() as r:
            refused(lambda: export_scheme(r, source, SCHEME))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combined", type=Path, required=True, help="Verified first rehearsal output")
    parser.add_argument("--record", type=Path, default=RECORD)
    parser.add_argument("--fixture", type=Path, default=HERE/"github-sample.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    fixture = read(args.fixture)
    correlation = fixture["correlation"]
    source_report = read(args.combined/"report.json")
    rows = events(fixture)
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    timings = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        restore_from(root/"combined", args.combined)
        with Store(root/"combined") as db:
            identify(db, SOURCE)
            t = perf_counter()
            with db.read() as r:
                bundle = export_scheme(r, SOURCE, SCHEME)
                original = exact_slice(r, bundle["selection"])
                assert report(r, correlation) == source_report
                combined_state = snapshot(r)
            timings["export_s"] = perf_counter()-t
            assert not bundle["selection"]["boundary_assertions"]
            assert len(bundle["selection"]["objects"]) == len(rows) == 98
            write(output/"export.json", bundle)
            h = digest(bundle)
            write(output/"export-digest.json", {"sha256": h})
            # Negative fixture: a real cross-scheme assertion cannot disappear
            # during extraction. Reject the resulting bundle at the destination.
            id = UUID(bundle["selection"]["objects"][0]["id"])
            with db.transaction(actor=ACTOR, message="Fixture boundary dependency") as tx:
                tx.connect(id, META+"requires-local", PROFILE)
            with db.read() as r:
                boundary = export_scheme(r, SOURCE, SCHEME)
                assert len(boundary["selection"]["boundary_assertions"]) == 1

        profile = telemetry_profile(bundle["source_profile"])
        occurrence_fixture(root, profile, rows)
        initialize(root/"telemetry", TELEMETRY, profile)
        with Store(root/"telemetry") as db:
            with db.read() as r: before = snapshot(r)
            refused(lambda: import_selection(db, TELEMETRY, bundle, trusted_digest="0"*64, expected_base=before[0]))
            refused(lambda: import_selection(db, TELEMETRY, boundary, trusted_digest=digest(boundary), expected_base=before[0]))
            with db.read() as r: assert snapshot(r) == before
            t = perf_counter()
            receipt = import_selection(db, TELEMETRY, bundle, trusted_digest=h, expected_base=before[0])
            timings["import_s"] = perf_counter()-t
            with db.read() as r:
                result = report(r, correlation)
                assert result == source_report
                assert describe(r, selection(r, SCHEME)) == bundle["selection"]
                assert exact_slice(r, bundle["selection"]) == original
                assert len(preview(r, VIEW, {"role": "reader"})["entries"]) == len(rows)
                assert r.find_commit(UUID(bundle["source"]["head"])) is None
                assert r.values(UUID(receipt), IMPORT)
                target = bundle["selection"]["objects"][0]["id"]
                pin = make_pin(r, TELEMETRY, target)
                pinned_content = resolve_pin(r, pin)
                migrated_state = snapshot(r)
            assert import_events(db, rows) == 0
            refused(lambda: import_selection(db, TELEMETRY, bundle, trusted_digest=h, expected_base=before[0]))
            refused(lambda: import_selection(db, TELEMETRY, bundle, trusted_digest=h, expected_base=migrated_state[0]))
            with db.read() as r:
                assert snapshot(r) == migrated_state
            store_snapshot(db, output/"telemetry")

        # Independently initialized record with the same event source. Compare
        # the portable content and analytics; the authoring-profile digest is
        # deliberately different, not overwritten on migrated objects.
        initialize(root/"direct", DIRECT, profile)
        with Store(root/"direct") as db:
            t = perf_counter()
            assert import_events(db, rows) == len(rows)
            timings["direct_ingest_s"] = perf_counter()-t
            with db.read() as r:
                assert report(r, correlation) == source_report
                assert strip_profile_digest(describe(r, selection(r, SCHEME))) == strip_profile_digest(bundle["selection"])
                direct_state = snapshot(r)

        # Reconstruct a smaller project-side record from the pre-telemetry
        # baseline. This is a disposable partition simulation, not deletion
        # or compaction of the historical combined record.
        base = read(args.record/"baseline/base.json")
        original_data = (args.record/"baseline/base.nq").read_bytes()
        restore(root/"project", base, original_data, trusted_sha256=base["sha256"])
        with Store(root/"project") as db:
            identify(db, PROJECT)
            observation = invoke(db, "observe-auto", {
                "title": "Workflow cadence evidence from separate telemetry record",
                "body": "The pinned external event is evidence for the measured collaboration episode, not an adoption or authority transfer.",
                "source": "Offline telemetry record " + TELEMETRY + " snapshot " + pin["base"]["sha256"],
            }, actor=ACTOR, reason="Exercise a structured remote citation")
            local_ref = attach_pin(db, observation, pin)
            with db.read() as r:
                assert not selection(r, SCHEME)
                refused(lambda: r.entity(UUID(target)))
                saved = json.loads(next(iter(r.values(local_ref, PIN))).value)
                assert saved == pin
            project_state = store_snapshot(db, output/"project")

        # Mount the exact remote artifact with its independently retained hash,
        # not whatever happens to be latest on a mutable remote.
        restore(root/"mount", pin["base"], migrated_state[1], trusted_sha256=saved["base"]["sha256"])
        with Store(root/"mount") as remote:
            t = perf_counter()
            with remote.read() as r:
                assert resolve_pin(r, saved) == pinned_content
                assert report(r, correlation) == source_report
                refused(lambda: resolve_pin(r, {**saved, "record": DIRECT}))
                refused(lambda: resolve_pin(r, {**saved, "content_sha256": "0"*64}))
                refused(lambda: resolve_pin(r, {**saved, "entry": str(uuid5(NAMESPACE_URL,"nonexistent-event"))}))
            timings["pinned_resolution_and_report_s"] = perf_counter()-t
            # A changed remote state cannot silently satisfy the old pin.
            with remote.transaction(actor=ACTOR, message="Fixture upstream change") as tx:
                tx.set_values(UUID(target), field("outcome"), ["fixture-changed"])
            with remote.read() as r:
                refused(lambda: resolve_pin(r, saved))

        write(output/"remote-pin.json", saved)
        write(output/"report.json", {"format": 1, "identity_preservation": {
            "entries": len(bundle["selection"]["objects"]),
            "references": len(bundle["selection"]["references"]),
            "fragments": len(bundle["selection"]["fragments"]),
            "assertions": len(bundle["selection"]["assertions"]),
            "exact_selected_triples": len(original)},
            "cadence": source_report["totals"], "source": combined_state[0],
            "telemetry": migrated_state[0], "project": project_state[0], "direct": direct_state[0],
            "serialized_snapshot_bytes": {"combined": len(combined_state[1]), "telemetry": len(migrated_state[1]),
                "project_with_pin": len(project_state[1]), "direct_telemetry": len(direct_state[1])},
            "timings_s": timings, "import_receipt": receipt, "local_remote_reference": str(local_ref),
            "scope": "Disposable records; exact fragment-backed current-state selection, not historical migration, physical compaction, live federation or authority transfer."})
        assert (args.record/"baseline/base.nq").read_bytes() == original_data
    print("TELEMETRY_PARTITION_OK entries=98 cadence_s=1610", flush=True)

if __name__ == "__main__":
    main()
