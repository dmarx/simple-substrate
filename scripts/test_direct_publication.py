"""Direct filing experiment, including a live-record comparison with legacy submission."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4
import json
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from mechanism_fixture import FIXTURE,LIVE,copy_record
from publish_record import read,write,files,validate_pr,generate
from direct_publication import prepare
from luria_sdk import restore as chain_restore
from test_publish_record import observation,submit,rejected,quiet
from luria_sdk import intent
from authorization import packet,authorize


def mechanisms():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);base=copy_record(root/"base",FIXTURE)
        desc=read(base/"baseline/base.json")
        def obs(code,deps=()):
            return intent(desc,actor="Fixture",reason="Direct publication experiment",
                          action="observe",inputs={"code":code,"title":code,"body":"Fixture","source":"CI"},
                          rebase=True,depends_on=list(deps))
        a=obs("TEST-DIRECT-A");b=obs("TEST-DIRECT-B",[a["id"]]);c=obs("TEST-DIRECT-C")
        # B and C are preexisting submissions; A was never submitted.
        pa=root/"a.json";write(pa,a);pb=submit(base,b);submit(base,c)
        before=files(base)
        rejected(lambda:prepare(base,[pb,pa],root/"wrong-order"))
        assert not (root/"wrong-order").exists() and files(base)==before
        with patch("publish_record.report",side_effect=AssertionError("unexpected advisory work")), \
                patch("direct_publication.validate_pr",side_effect=AssertionError("redundant preparation replay")):
            result=prepare(base,[pa,pb],root/"candidate")
        candidate=root/"candidate"
        assert result["generation"]==desc["generation"]+2 and result["head"]==b["id"]
        assert files(base)==before
        assert (candidate/"submitted"/(c["id"]+".json")).read_bytes()==before["submitted/"+c["id"]+".json"]
        assert not (candidate/"submitted"/(b["id"]+".json")).exists()
        assert not (candidate/"contributions"/a["id"]/"authorization.json").exists()
        # One replica per chain: byte-identical to generating each step from
        # the previous step's written baseline, with one restore, not one per step.
        stepwise=root/"stepwise";baseline=base/"baseline"
        for n,source in enumerate((pa,pb)):
            generate(baseline,read(base/"publication.json"),source,stepwise/str(n))
            baseline=stepwise/str(n)/"baseline"
        assert files(baseline)==files(candidate/"baseline")
        for n,item in enumerate((a,b)):
            assert files(stepwise/str(n)/"contributions")=={k:v for k,v in files(candidate/"contributions").items()
                                                             if k.startswith(item["id"]+"/")}
        with patch("chain.restore",wraps=chain_restore) as restored:
            prepare(base,[pa,pb],root/"counted")
        assert restored.call_count==1 and files(root/"counted")==files(candidate)
        with patch("chain.restore",wraps=chain_restore) as restored:
            log=quiet(lambda:validate_pr(base,candidate,root/"independent"))
        assert "PUBLICATION_DIRECT_REPLAY_VERIFIED" in log
        assert restored.call_count==1
        diagnostic=root/"diagnostic"
        log=quiet(lambda:prepare(base,[pa,pb],diagnostic,replay=True))
        assert "PUBLICATION_DIRECT_REPLAY_VERIFIED" in log
        assert files(candidate)==files(diagnostic)
        # Verify fresh direct single and reject reuse against advanced state.
        single=root/"single";prepare(base,[pa],single)
        rejected(lambda:validate_pr(candidate,single,root/"backwards"),"existing receipt archive changed")
        # Changed actual target: candidate based on old native state must not pass.
        other=root/"other";pc=root/"c.json";write(pc,c);prepare(base,[pc],other)
        rejected(lambda:validate_pr(other,candidate,root/"stale-target"),"existing receipt archive changed")
        def mutate(name,fn,expect):
            altered=root/name;shutil.copytree(candidate,altered);fn(altered)
            rejected(lambda:validate_pr(base,altered,root/(name+"-out")),expect)
        mutate("hidden-withdrawal",lambda p:(p/"submitted"/(c["id"]+".json")).unlink(),"remove exactly")
        mutate("missing-receipt",lambda p:(p/"contributions"/a["id"]/"receipt.json").unlink(),"archive")
        def change_review(p):
            path=p/"contributions"/a["id"]/"review.json";v=read(path);v["eligible"]=False;write(path,v)
        mutate("altered-review",change_review,"supplied review differs")
        def change_receipt(p):
            path=p/"contributions"/b["id"]/"receipt.json";v=read(path);v["result"]["generation"]+=1;write(path,v)
        mutate("altered-receipt",change_receipt,"receipt differs")
        def fork(p):
            path=p/"contributions"/b["id"]/"receipt.json";v=read(path);v["base"]=desc;write(path,v)
        mutate("fork",fork,"forked")
        def change_snapshot(p):
            path=p/"baseline/base.nq";path.write_bytes(path.read_bytes()+b"\n")
        mutate("altered-snapshot",change_snapshot,"final snapshot")
        def mix(p):
            write(p/"contributions"/b["id"]/"authorization.json",{})
        mutate("mixed-archive",mix,"archive")
    print("DIRECT_PUBLICATION_MECHANISMS_OK",flush=True)


def compare_live():
    # Same authored bytes and actual native base, different admission paths.
    # Elapsed times are descriptive single-run measurements, not a speed claim.
    with TemporaryDirectory() as tmp:
        root=Path(tmp);base=copy_record(root/"base",LIVE)
        desc=read(base/"baseline/base.json")
        c=observation(desc,"TEST-DIRECT-"+uuid4().hex)
        path=root/"intent.json";write(path,c)
        original=files(base);start=perf_counter()
        direct=root/"direct";prepare(base,[path],direct)
        direct_seconds=perf_counter()-start
        start=perf_counter()
        quiet(lambda:validate_pr(base,direct,root/"direct-replay"))
        direct_replay_seconds=perf_counter()-start
        start=perf_counter()
        submitted=root/"submitted";shutil.copytree(base,submitted)
        submit(submitted,c)
        quiet(lambda:validate_pr(base,submitted,root/"legacy-artifact"))
        candidate=root/"legacy";shutil.copytree(submitted,candidate)
        artifact=root/"legacy-artifact"/c["id"]
        shutil.copytree(artifact/"baseline",candidate/"baseline",dirs_exist_ok=True)
        shutil.copytree(artifact/"contributions",candidate/"contributions",dirs_exist_ok=True)
        arc=candidate/"contributions"/c["id"]
        write(arc/"authorization.json",authorize(packet((arc/"contribution.json").read_bytes(),read(arc/"review.json"),"0"*40),actor="Fixture",reason="Legacy comparison"))
        (candidate/"submitted"/(c["id"]+".json")).unlink()
        quiet(lambda:validate_pr(submitted,candidate,root/"legacy-replay",base_sha="0"*40))
        legacy_seconds=perf_counter()-start
        assert files(direct/"baseline")==files(candidate/"baseline")
        assert files(direct/"contributions"/c["id"])=={k:v for k,v in files(arc).items() if k!="authorization.json"}
        assert files(base)==original
        print("DIRECT_PUBLICATION_TIMING "+json.dumps({"generation":desc["generation"],"snapshot_bytes":len(original["baseline/base.nq"]),"direct_seconds":round(direct_seconds+direct_replay_seconds,3),"direct_prepare_seconds":round(direct_seconds,3),"direct_replay_seconds":round(direct_replay_seconds,3),"legacy_seconds":round(legacy_seconds,3),"identical_native_result":True,"note":"One local run per path; direct includes final independent replay, legacy reuses submission candidate; excludes Git and human waiting."},sort_keys=True),flush=True)


if __name__=="__main__":
    mechanisms()
    compare_live()
