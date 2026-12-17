# experiments/git-file-sensor/test_fingerprint.py
"""A source fingerprint tracks the entry and the scheme parts it relies on, not unrelated scheme growth."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_sources import ROOT, native_entry, restore_at
from sensor import git
from span_sensor import Sources
from simple_substrate import Store
from luria_sdk import load
from luria_sdk.runtime import PROFILE, DEFINITION, DIGEST, canonical, digest, field


def amend(db, change):
    with db.read() as view:
        p = deepcopy(load(view))
    change(p["catalog"]["schemes"]["OBSERVATION"])
    with db.transaction(actor="fixture", message="Amend OBSERVATION in fixture") as tx:
        tx.set_values(PROFILE, DEFINITION, [canonical(p)])
        tx.set_values(PROFILE, DIGEST, [digest(p)])


def main():
    head = git(ROOT, "rev-parse", "HEAD").stdout.decode().strip()
    source = {"entry": Sources(ROOT, head).index()["OBS-002"]["entry"]}
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"db"
        restore_at(ROOT, head, path)
        with Store(path) as db:
            def fingerprint():
                with db.read() as view:
                    return native_entry(view, source)["fingerprint"]
            before = fingerprint()
            # Additive growth the entry does not use: no finding.
            amend(db, lambda s: s["fields"].__setitem__("fixture_note", {"kind": "text", "many": False, "required": False}))
            assert fingerprint() == before, "unused new field changed the fingerprint"
            # Changing the definition of a field the entry uses: a finding.
            used = next(name for name in ("source", "status") if name in load_fields(db))
            amend(db, lambda s: s["fields"][used].__setitem__("blurb", "Redefined in fixture."))
            redefined = fingerprint()
            assert redefined != before, "redefining a used field went unnoticed"
            # The scheme's own description is relied on too.
            amend(db, lambda s: s.__setitem__("blurb", "Rescoped in fixture."))
            assert fingerprint() != redefined, "rescoping the scheme went unnoticed"
            # The entry starting to use the new field is an entry change.
            rescoped = fingerprint()
            with db.transaction(actor="fixture", message="Use the new field") as tx:
                tx.set_values(UUID(source["entry"]), field("fixture_note"), ["Fixture note."])
            assert fingerprint() != rescoped, "a new value on the entry went unnoticed"
    print("SOURCE_FINGERPRINT_OK unused_growth_ignored=true used_field_change=true scheme_blurb=true entry_change=true")


def load_fields(db):
    with db.read() as view:
        return load(view)["catalog"]["schemes"]["OBSERVATION"]["fields"]


if __name__ == "__main__":
    main()
