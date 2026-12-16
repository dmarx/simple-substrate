"""Pinned, historical mechanism inputs; never the authoritative live record."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests/fixtures/profile-reconciliation"
LIVE = REPO / "project-record"
EXPECTED = {
    "format": 1,
    "generation": 17,
    "head": "f9f024f7-4290-48cd-a913-3f64b37f6d72",
    "profile": "e14bf3ec54c92aa73462e9f850de4f1bf0c1b04580f971a0dddb4481676699a9",
    "schema": "urn:simple-substrate:v3:",
    "sha256": "da3e75aa3abbb71e01431d04e5e3add2c5ae8c2368a55bcfcc76bac8553ca65f",
}


def describe(record=FIXTURE):
    desc = json.loads((record / "baseline/base.json").read_text())
    data = (record / "baseline/base.nq").read_bytes()
    assert sha256(data).hexdigest() == desc["sha256"], "fixture snapshot digest differs"
    if record.resolve() == FIXTURE.resolve():
        assert desc == EXPECTED, "pinned G17 descriptor differs"
    return {"generation": desc["generation"], "snapshot_sha256": desc["sha256"],
            "snapshot_bytes": len(data), "profile": desc["profile"]}


def copy_record(destination, source=FIXTURE):
    """Copy the exact baseline/config, excluding historical pending submissions."""
    describe(source)
    shutil.copytree(source, destination)
    if (destination / "submitted").exists():
        shutil.rmtree(destination / "submitted")
    return destination
