"""Cross-profile create intent acceptance on pinned actual G17 inputs."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_record import read, validate_pr
from test_publish_record import integrate, rejected, quiet, submit
from test_profile_reconciliation import FIXTURE, LABEL, CONCEPT
from luria_sdk import contribution, restore, load, review, apply, intent, first_identity, snapshot, review_difference
from luria_sdk.runtime import field, digest
from simple_substrate import Store


def observe(base, code, **kwargs):
    return intent(base, actor="Fixture", reason=code, action="observe",
                  inputs={"code":code,"title":code,"body":"Fixture","source":"CI"},
                  rebase=True, **kwargs)


def main():
    base=read(FIXTURE/"baseline/base.json")
    labels=read(FIXTURE/"submitted"/(LABEL+".json"))
    concept=read(FIXTURE/"submitted"/(CONCEPT+".json"))
    ids=read(FIXTURE/"baseline/index.json")["identities"]
    accepted=observe(base,"TEST-EXTENSION",allow_profile_extension=True,depends_on=[LABEL,CONCEPT])
    old=observe(base,"TEST-OLD")
    invalid=observe(base,"TEST-INVALID")
    invalid["allow_profile_extension"]=True
    invalid["rebase"]=False
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        record=root/"record"
        shutil.copytree(FIXTURE,record)
        submit(record,accepted)
        log=quiet(lambda:validate_pr(FIXTURE,record,root/"submit"))
        # Both profile-amendment predecessors are present in the submitted
        # fixture. Joint review must resolve them on disposable candidates;
        # this does not make accepted independently ready on the base.
        assert "SUBMISSION_DEPENDENCY_CHAIN_OK "+accepted["id"] in log
        assert "SUBMISSION_CANDIDATE_OK "+accepted["id"] not in log
        first=integrate(root,record,CONCEPT,"first")
        log=quiet(lambda:validate_pr(record,first,root/"first-replay",review_unchanged=True))
        assert "SUBMISSION_NOT_READY "+accepted["id"] in log
        second=integrate(root,first,LABEL,"second")
        log=quiet(lambda:validate_pr(first,second,root/"second-replay",review_unchanged=True))
        assert "SUBMISSION_ELIGIBLE "+accepted["id"] in log
        final=integrate(root,second,accepted["id"],"final")
        quiet(lambda:validate_pr(second,final,root/"final-replay"))
        archive=final/"contributions"/accepted["id"]
        assert (archive/"contribution.json").read_bytes()==(record/"submitted"/(accepted["id"]+".json")).read_bytes()
        v=read(archive/"review.json")
        account=v["profile_reconciliation"]
        receipt=read(archive/"receipt.json")["native_receipt"]
        assert v["authored_base"]==base and v["base"]["generation"]==base["generation"]+2
        assert v["rebased"] and v["identity"]==str(first_identity(accepted["id"]))
        assert account["unchanged_schemes"]==["OBSERVATION"] and account["action"]=="observe"
        assert ["catalog","schemes","CONCEPT"] in account["intervening"]
        assert receipt["profile_reconciliation_sha256"]==digest(account)
        assert read(final/"baseline/index.json")["identities"]["CON-001"]==str(first_identity(CONCEPT))

        restore(root/"db",base,(FIXTURE/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
        with Store(root/"db") as db:
            plain=observe(base,"TEST-FRESH",allow_profile_extension=True)
            before=review(db,plain)
            assert "profile_reconciliation" not in before
            rejected(lambda:review(db,invalid),"requires explicit rebase opt-in")
            edit=intent(base,actor="Fixture",reason="Edit",action="record-approval-basis",
                        inputs={"entry":ids["PROP-003"],"value":"Fixture"},rebase=True,
                        allow_profile_extension=True,requires=[{"entry":ids["PROP-003"],"scheme":"DECISION","field":"basis","equals":None}])
            rejected(lambda:review(db,edit),"create actions only")
            apply(db,concept,review(db,concept))
            rejected(lambda:review(db,old),"inspected profile differs")
            rejected(lambda:apply(db,plain,before),"review differs")
            current=review(db,plain)
            assert current["identity"]==before["identity"]
            assert "profile_reconciliation" in review_difference(before,current)["changed"]
            bad=deepcopy(plain);bad["base"]["sha256"]="0"*64
            rejected(lambda:review(db,bad),"inspected snapshot")
            bad=deepcopy(plain);bad["action"]["name"]="define-concept"
            rejected(lambda:review(db,bad),"authored create action")
            # Optional field on source scheme is additive but changes grammar.
            with db.read() as r:
                desc,_=snapshot(r);p=load(r)
            p=deepcopy(p)
            p["catalog"]["schemes"]["OBSERVATION"]["fields"]["fixture-extension"]={"kind":"text","many":False,"required":False}
            amend=contribution(desc,actor="Fixture",reason="Extend observation grammar",profile=p)
            apply(db,amend,review(db,amend))
            rejected(lambda:review(db,plain),"action or guard scheme changed: OBSERVATION")
            # Propose has OBSERVATION as a reference target, DECISION as source.
            propose=intent(base,actor="Fixture",reason="Test target scope",action="propose",
                inputs={"code":"TEST-EXT-PROP","title":"Fixture","body":"Fixture","condition":"Fixture","evidence":[ids["OBS-005"]]},
                rebase=True,allow_profile_extension=True)
            rejected(lambda:review(db,propose),"action or guard scheme changed: OBSERVATION")
            guard={"entry":ids["PROP-003"],"scheme":"DECISION","field":"basis","equals":None}
            with db.read() as r:
                desc,_=snapshot(r);p=load(r)
            guarded=observe(desc,"TEST-GUARD",allow_profile_extension=True,requires=[guard])
            p=deepcopy(p)
            p["catalog"]["schemes"]["DECISION"]["fields"]["fixture-extension"]={"kind":"text","many":False,"required":False}
            amend=contribution(desc,actor="Fixture",reason="Extend guarded grammar",profile=p)
            apply(db,amend,review(db,amend))
            rejected(lambda:review(db,guarded),"action or guard scheme changed: DECISION")
    print("CREATE_PROFILE_EXTENSION_INTENTS_OK",flush=True)


if __name__=="__main__":main()
