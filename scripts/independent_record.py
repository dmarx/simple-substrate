# scripts/independent_record.py
"""Bootstrap and verify an independently governed record colocated in this repository.

Generalised from the SDK journal's script so further records (the telemetry
record of DEC-010) reuse one replayable bootstrap: genesis installs the record's
own profile and identity, then each seed entry is published as a contribution.
The primary record is never modified.
"""
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_substrate import Store
from luria_sdk import snapshot, contribution
from luria_sdk.runtime import PROFILE, DEFINITION, DIGEST, canonical, digest, validate_profile, checks
from luria_sdk.concurrent import first_identity
from publish_record import (read, write, require, files, projections, generate,
                            verify_baseline, validate_pr, print_chunks, committed_checks)

BOOTSTRAP = ("record.json", "genesis-profile.json", "seed.json")


@dataclass(frozen=True)
class Spec:
    """What distinguishes one independent record's bootstrap; changing it changes its genesis."""
    identity_predicate: str
    genesis_message: str
    seed_reason: str
    marker: str
    actor: str


def bootstrap(record, out, spec):
    manifest = read(record/"record.json")
    seed = read(record/"seed.json")
    p = read(record/"genesis-profile.json")
    config = read(record/"publication.json")
    identity = UUID(manifest["id"])
    require(seed["record_id"] == str(identity), "seed record identity differs")
    validate_profile(p)
    out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        db = root/"db"
        baseline = root/"genesis"
        baseline.mkdir()
        with Store(db) as store:
            with store.transaction(id=uuid5(identity, "genesis"), actor=spec.actor,
                                   message=spec.genesis_message, expected_generation=0) as tx:
                tx.create(id=PROFILE)
                tx.set_values(PROFILE, DEFINITION, [canonical(p)])
                tx.set_values(PROFILE, DIGEST, [digest(p)])
                tx.create(id=identity)
                tx.set_values(identity, spec.identity_predicate, [str(identity)])
                checks(tx, p)
            with store.read() as r:
                committed_checks(r)
                desc, data = snapshot(r)
                idx, context, docs = projections(r, desc, config, {})
        (baseline/"base.nq").write_bytes(data)
        write(baseline/"base.json", desc); write(baseline/"index.json", idx)
        (baseline/"CONTEXT.md").write_text(context, encoding="utf-8")
        for name, text in docs.items():
            (baseline/name).write_text(text, encoding="utf-8")
        known = {}
        for entry in seed["entries"]:
            key = entry["key"]
            require(key not in known, "duplicate seed key")
            cid = uuid5(identity, "seed/" + key)
            inputs = dict(entry["inputs"])
            for field, refs in entry.get("refs", {}).items():
                require(field not in inputs, "ambiguous seed reference")
                inputs[field] = [known[k] for k in refs]
            c = contribution(read(baseline/"base.json"), actor=spec.actor,
                             reason=spec.seed_reason + key, action=entry["action"],
                             inputs=inputs, id=cid)
            draft = root/(str(cid) + ".json")
            write(draft, c)
            dest = root/str(cid)
            generate(baseline, config, draft, dest)
            shutil.copytree(dest/"contributions", out/"contributions", dirs_exist_ok=True)
            known[key] = str(first_identity(cid))
            baseline = dest/"baseline"
        shutil.copytree(baseline, out/"baseline")
        desc = verify_baseline(out/"baseline", config)
    print(spec.marker + "_BOOTSTRAP_OK " + json.dumps({"record": str(identity), "result": desc, "entries": len(known)},
                                                      sort_keys=True), flush=True)


def verify(base, head, out, base_sha, spec):
    if not base.exists() and not head.exists():
        return
    require(head.exists(), "independent record cannot disappear")
    if not (base/"baseline").exists():
        require(not base.exists(), "unpublished bootstrap on target; recover explicitly")
        require(not files(head/"submitted"), "bootstrap must not contain submissions")
        bootstrap(head, out, spec)
        if (head/"baseline").exists():
            if files(head/"baseline") == files(out/"baseline"):
                require(files(head/"contributions") == files(out/"contributions"), "genesis archive differs")
            else:  # the head already carries contributions published after genesis
                _replays_onto(out, head, base_sha)
            print(spec.marker + "_GENESIS_REPLAY_VERIFIED", flush=True)
        else:
            require(not files(head/"contributions"), "archive without baseline")
            print(spec.marker + "_BOOTSTRAP_CANDIDATE_ONLY", flush=True)
            print_chunks(out)
        return
    for name in BOOTSTRAP:
        require((base/name).read_bytes() == (head/name).read_bytes(), "genesis input changed: " + name)
    validate_pr(base, head, out, base_sha=base_sha)
    print(spec.marker + "_PUBLICATION_VERIFIED", flush=True)


def _replays_onto(genesis, head, base_sha):
    """A head that adds direct contributions after genesis: replay them from the bootstrapped genesis."""
    archive = files(genesis/"contributions")
    require(all(files(head/"contributions").get(k) == v for k, v in archive.items()), "genesis archive differs")
    with TemporaryDirectory() as tmp:
        start = Path(tmp)/"start"
        start.mkdir()
        for name in BOOTSTRAP + ("publication.json",):
            shutil.copy(head/name, start/name)
        shutil.copytree(genesis/"baseline", start/"baseline")
        if (genesis/"contributions").exists():
            shutil.copytree(genesis/"contributions", start/"contributions")
        validate_pr(start, head, Path(tmp)/"replay", base_sha=base_sha)
    return True
