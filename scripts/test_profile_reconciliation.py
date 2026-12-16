"""Exercise the two real original G17 submissions in both orders."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_record import read, validate_pr
from test_publish_record import integrate, rejected, quiet
from luria_sdk import restore, load, review, apply, first_identity, snapshot, contribution
from luria_sdk.reconciliation import reconcile_profiles
from luria_sdk.runtime import field
from simple_substrate import Store

FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/profile-reconciliation"
LABEL = "5ba28774-cdb0-4cf9-b6bd-f88d7a84df41"
CONCEPT = "c349f271-1633-42f9-945c-359bbe3017a7"


def main():
    base = read(FIXTURE / "baseline/base.json")
    labels, concept = (read(FIXTURE / "submitted" / (id + ".json")) for id in (LABEL, CONCEPT))
    assert labels["base"] == concept["base"] == base
    original_ids = read(FIXTURE / "baseline/index.json")["identities"]
    results = []
    with TemporaryDirectory() as temp:
        root = Path(temp)
        for i, order in enumerate(((LABEL, CONCEPT), (CONCEPT, LABEL))):
            arm = root / str(i)
            arm.mkdir()
            record = arm / "record"
            shutil.copytree(FIXTURE, record)
            first, second = order
            accepted = integrate(arm, record, first, "accepted")
            log = quiet(lambda: validate_pr(record, accepted, arm / "first-replay", review_unchanged=True))
            assert "SUBMISSION_ELIGIBLE " + second in log, log
            final = integrate(arm, accepted, second, "final")
            quiet(lambda: validate_pr(accepted, final, arm / "second-replay"))
            for id in order:
                archive = final / "contributions" / id
                assert (archive / "contribution.json").read_bytes() == (FIXTURE / "submitted" / (id + ".json")).read_bytes()
            fresh = read(final / "contributions" / second / "review.json")
            receipt = read(final / "contributions" / second / "receipt.json")["native_receipt"]
            assert fresh["reconciled"] and fresh["authored_base"] == base
            assert fresh["base"]["generation"] == base["generation"] + 1
            assert receipt["authored_base"] == base and receipt["integration_base"] == fresh["base"]
            account = fresh["amendment"]["reconciliation"]
            assert account["intervening"] and all(x["disposition"] == "add" for x in account["incoming"])
            index = read(final / "baseline/index.json")["identities"]
            assert all(index[k] == v for k, v in original_ids.items())
            assert index["CON-001"] == str(first_identity(CONCEPT))
            desc = read(final / "baseline/base.json")
            assert desc["generation"] == base["generation"] + 2
            restore(arm / "native", desc, (final / "baseline/base.nq").read_bytes(), trusted_sha256=desc["sha256"])
            with Store(arm / "native") as db, db.read() as r:
                p = load(r)
                assert {"observe-auto", "propose-auto", "define-concept", "correct-concept"} <= p["actions"].keys()
                assert "CONCEPT" in p["catalog"]["schemes"] and "concepts" in p["views"]
                assert next(iter(r.values(first_identity(CONCEPT), field("code")))).value == "CON-001"
                results.append(p)
        assert results[0] == results[1]

        restore(root / "native", base, (FIXTURE / "baseline/base.nq").read_bytes(), trusted_sha256=base["sha256"])
        with Store(root / "native") as db:
            with db.read() as r:
                original = load(r)
            before = review(db, concept)
            apply(db, labels, review(db, labels))
            with db.read() as r:
                state = snapshot(r)
            rejected(lambda: apply(db, concept, before), "review differs")
            forged = deepcopy(concept)
            forged["base"]["sha256"] = "0" * 64
            rejected(lambda: review(db, forged), "inspected snapshot")
            bad = deepcopy(concept)
            bad["profile"]["actions"]["observe"]["label"] = "Different meaning"
            rejected(lambda: review(db, bad), "nonadditive")
            bad = deepcopy(concept)
            bad["action"] = {"name": "observe", "inputs": {"title": "x", "body": "x", "code": "TEST-X", "source": "fixture"}}
            rejected(lambda: review(db, bad), "newly introduced scheme")
            already = contribution(base, actor="Fixture", reason="Already present", profile=labels["profile"])
            rejected(lambda: review(db, already), "already satisfied")
            with db.read() as r:
                assert snapshot(r) == state

        both, account = reconcile_profiles(original, labels["profile"], labels["profile"])
        assert both == labels["profile"]
        assert all(x["disposition"] == "already-present" for x in account["incoming"])
        conflict = deepcopy(labels["profile"])
        conflict["actions"]["observe-auto"]["label"] = "Different"
        rejected(lambda: reconcile_profiles(original, conflict, labels["profile"]), "incompatible profile additions")
        changed = deepcopy(labels["profile"])
        changed["checks"] = []
        rejected(lambda: reconcile_profiles(original, concept["profile"], changed), "nonadditive")
    print("ADDITIVE_PROFILE_RECONCILIATION_OK", flush=True)


if __name__ == "__main__":
    main()
