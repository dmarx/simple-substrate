"""Git sensor acceptance: separate native journal, no persisted source bytes."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sensor import (git, make_pin, resolve_slice, observe, correspond, init_sensor, persist,
                    attach_source_pin, findings, RELIANCE, ACTOR, PIN, RECORD)
from simple_substrate import Store, Conflict, entity_iri
from luria_sdk import restore, snapshot, invoke, load
from luria_sdk.runtime import checks, canonical, field

REPO_ID = "42870308-d7db-4bca-91fb-0224c62f2070"
SENSOR_ID = "6ec6872c-269f-4f37-86ad-7ececf760c86"
REF = "refs/heads/main"
SECRET = "π exact external source slice 🧪"
ROOT = Path(__file__).resolve().parents[2]

def commit(repo, body, message):
    if body is None:
        (repo/"source.txt").unlink()
    else:
        (repo/"source.txt").write_bytes(body.encode("utf-8"))
    git(repo,"add","-A")
    git(repo,"commit","-m",message)
    return git(repo,"rev-parse","HEAD").stdout.decode().strip()

def reject(fn):
    try:fn()
    except Conflict:return
    raise AssertionError("expected refusal")

def main(root):
    repo=root/"git"
    repo.mkdir()
    git(repo,"init","-b","main")
    git(repo,"config","user.email","fixture@example.invalid")
    git(repo,"config","user.name","Git sensor fixture")
    original="prefix\n"+SECRET+"\nsuffix\n"
    first=commit(repo,original,"Initial source")
    intervals=[[len("prefix\n"),len("prefix\n")+len(SECRET)]]
    file_pin=make_pin(repo,REPO_ID,first,"source.txt",intervals)
    slice_pin=make_pin(repo,REPO_ID,first,"source.txt",intervals,"slice")
    assert resolve_slice(repo,REPO_ID,file_pin)==(SECRET,)
    reject(lambda:resolve_slice(repo,"wrong-repo",file_pin))
    reject(lambda:resolve_slice(repo,REPO_ID,{**file_pin,"slice_sha256":["0"*64]}))
    reject(lambda:make_pin(repo,REPO_ID,first,"../source.txt",intervals))
    initial=observe(repo,REPO_ID,file_pin,REF)
    assert initial["state"]=="unchanged" and not initial["review_required"]
    (repo/"unrelated.txt").write_text("unrelated")
    second=commit(repo,original,"Unrelated change")
    same=observe(repo,REPO_ID,file_pin,REF)
    assert same["state"]=="unchanged" and not same["review_required"]
    third=commit(repo,original+"new context\n","Context change")
    context=observe(repo,REPO_ID,file_pin,REF)
    scoped=observe(repo,REPO_ID,slice_pin,REF)
    assert context["state"]=="context-changed" and context["review_required"]
    assert scoped["state"]=="slice-content-unchanged" and not scoped["review_required"]
    fourth=commit(repo,original.replace("exact","edited"),"Slice change")
    changed=observe(repo,REPO_ID,file_pin,REF)
    assert changed["state"]=="slice-changed" and changed["review_required"]
    shifted=commit(repo,"inserted\n"+original,"Offset shift")
    shifted_file=observe(repo,REPO_ID,file_pin,REF)
    shifted_slice=observe(repo,REPO_ID,slice_pin,REF)
    mapped=[[intervals[0][0]+len("inserted\n"),intervals[0][1]+len("inserted\n")]]
    assert shifted_file["state"]=="context-changed" and shifted_file["review_required"]
    assert shifted_slice["state"]=="slice-relocated" and not shifted_slice["review_required"]
    assert shifted_slice["correspondence"]["mapped_intervals"]==mapped
    assert shifted_slice["same_slice_at_original_offsets"] is False
    assert resolve_slice(repo,REPO_ID,slice_pin)==(SECRET,)
    # Repeated content is not evidence that the original occurrence survived.
    duplicate=commit(repo,original+SECRET+"\n","Duplicate selected content")
    ambiguous=observe(repo,REPO_ID,slice_pin,REF)
    assert ambiguous["state"]=="slice-ambiguous" and ambiguous["review_required"]
    assert ambiguous["same_slice_at_original_offsets"] is True
    assert ambiguous["correspondence"]["mapped_intervals"] is None
    dup_pin=make_pin(repo,REPO_ID,duplicate,"source.txt",intervals,"slice")
    commit(repo,original+"new context\n","Remove one duplicate")
    assert observe(repo,REPO_ID,dup_pin,REF)["state"]=="slice-ambiguous"
    # A selected span that crosses an inserted line has no contiguous mapping.
    old="one\nunique two\nthree\n"
    new="one\ninserted\nunique two\nthree\n"
    assert correspond(old,new,[[0,len(old)]])["status"]=="not-found"
    # Two disjoint ranges must both map, in order, through unchanged blocks.
    old="before\nα first\nseparator\nβ second\nafter\n"
    new="insert\n"+old.replace("separator\n","different separator\n")
    intervals2=[[old.index("α"),old.index("α")+len("α first")],
                [old.index("β"),old.index("β")+len("β second")]]
    c2=correspond(old,new,intervals2)
    assert c2["status"]=="relocated"
    assert c2["mapped_intervals"]==[[new.index("α"),new.index("α")+len("α first")],
                                     [new.index("β"),new.index("β")+len("β second")]]
    assert len(c2["witnesses"])==2
    assert correspond("prefix token suffix\n","new token suffix\n",[[7,12]])["status"]=="unresolved"
    assert correspond("a\n"*2001,"a\n"*2001,[[0,1]])["status"]=="limit-exceeded"
    deleted=commit(repo,None,"Remove file")
    absent=observe(repo,REPO_ID,file_pin,REF)
    assert absent["state"]=="source-missing" and absent["review_required"]
    unknown=observe(repo,REPO_ID,file_pin,"refs/heads/missing")
    assert unknown["state"]=="unknown" and unknown["review_required"]
    git(repo,"checkout","--detach",first)
    fork=commit(repo,original+"fork\n","Diverged source")
    # Relative to a pin from the original branch after the fork point.
    later_pin=make_pin(repo,REPO_ID,third,"source.txt",intervals)
    assert observe(repo,REPO_ID,later_pin,REF,head=fork)["state"]=="history-diverged"
    assert resolve_slice(repo,REPO_ID,file_pin)==(SECRET,)

    init_sensor(root/"sensor",SENSOR_ID)
    with Store(root/"sensor") as db:
        ids=[persist(db,SENSOR_ID,o) for o in (initial,same,context,scoped,changed,absent,unknown,shifted_file,shifted_slice,ambiguous)]
        with db.read() as r: state=snapshot(r)
        assert persist(db,SENSOR_ID,changed)==ids[4]
        with db.read() as r:
            assert snapshot(r)==state
            for id,o in zip(ids,(initial,same,context,scoped,changed,absent,unknown,shifted_file,shifted_slice,ambiguous)):
                assert json.loads(next(iter(r.values(id,field("observation_payload")))).value)==o
            assert SECRET.encode("utf-8") not in state[1]
            assert b"exact external source slice" not in state[1]

    record=ROOT/"project-record"/"baseline"
    base=json.loads((record/"base.json").read_text())
    data=(record/"base.nq").read_bytes()
    restore(root/"project",base,data,trusted_sha256=base["sha256"])
    with Store(root/"project") as db:
        owner=invoke(db,"observe-auto",{"title":"Source-dependent knowledge","body":"An interpretation depends on an external source selection.","source":"fixture"},actor=ACTOR,reason="Test external material reliance")
        downstream=invoke(db,"observe-auto",{"title":"Downstream dependent knowledge","body":"A second interpretation depends on the first.","source":"fixture"},actor=ACTOR,reason="Test transitive reliance")
        unrelated=invoke(db,"observe-auto",{"title":"Unrelated knowledge","body":"No declared reliance.","source":"fixture"},actor=ACTOR,reason="Test negative control")
        pin_id=attach_source_pin(db,owner,file_pin)
        slice_id=attach_source_pin(db,unrelated,slice_pin)
        with db.read() as r:p=load(r)
        with db.transaction(actor=ACTOR,message="Fixture explicit reliance edges") as tx:
            edge=tx.connect(downstream,RELIANCE,owner)
            # A cycle must not cause nontermination or duplicate affected objects.
            cycle=tx.connect(owner,RELIANCE,downstream)
            checks(tx,p)
        with db.read() as r:
            before=snapshot(r)
            expected={entity_iri(owner).value,entity_iri(downstream).value}
            bad=findings(r,pin_id,changed,fourth,REF)
            assert bad["review_required"] and set(bad["affected"])==expected
            assert len(bad["reliance_witnesses"])==3
            assert entity_iri(unrelated).value not in bad["affected"]
            assert not findings(r,pin_id,same,second,REF)["review_required"]
            assert findings(r,pin_id,same,fourth,REF)["state"]=="unknown"
            assert findings(r,pin_id,{**same,"format":1},second,REF)["state"]=="unknown"
            assert not findings(r,slice_id,shifted_slice,shifted,REF)["review_required"]
            assert findings(r,slice_id,ambiguous,duplicate,REF)["affected"]==[entity_iri(unrelated).value]
            assert set(findings(r,pin_id,None,fourth,REF)["affected"])==expected
            assert findings(r,pin_id,changed,fourth,"refs/heads/other")["state"]=="unknown"
            assert json.loads(next(iter(r.values(pin_id,PIN))).value)==file_pin
            assert snapshot(r)==before
            assert SECRET.encode("utf-8") not in before[1]
            assert b"exact external source slice" not in before[1]
        with db.transaction(actor=ACTOR,message="Retire dependency") as tx:
            tx.retire(edge)
            checks(tx,p)
        with db.read() as r:
            assert findings(r,pin_id,changed,fourth,REF)["affected"]==[entity_iri(owner).value]
    assert (record/"base.nq").read_bytes()==data
    print("GIT_FILE_SENSOR_OK metadata_only=true exact_historical_slice=true transitive_findings=true",flush=True)
    print("GIT_SELECTION_CORRESPONDENCE_OK relocated=true ambiguous_refused=true file_scope_conservative=true metadata_only=true",flush=True)

if __name__=="__main__":
    with TemporaryDirectory() as tmp:main(Path(tmp))
