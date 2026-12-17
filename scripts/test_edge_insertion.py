"""Discriminating witness for configured edge subdivision and advisory checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
from copy import deepcopy
import json
from simple_substrate import Store, Conflict, Rejected
from luria_sdk import install, invoke, load, restore, snapshot, contribution, review, apply
from luria_sdk.runtime import PREFIX, SCHEME, field, live_links, uid, predicate, checks
from pyoxigraph import Literal

ROOT=Path(__file__).resolve().parents[1]/"project-record"
MIGRATION="21d47714-0737-4f93-badb-1580392c0d23"
# The pending migration is exact-base (G84). Once the live record advances
# without it, exercise it on its pinned authored baseline instead.
AUTHORED=Path(__file__).resolve().parents[1]/"tests/fixtures/edge-insertion-g84"

def read(path):
    return json.loads(path.read_text())

def rejected(fn):
    try: fn()
    except (Conflict, ValueError, Rejected): return
    raise AssertionError("expected rejection")

def exercise_generic(root, many):
    # Unrelated domain; no new Python or hardcoded semantic names.
    ref=lambda target,required=False:{"kind":"reference","targets":[target],"many":many,"required":required}
    p={"format":1,"catalog":{"schemes":{
        "A":{"title":"A","fields":{"direct":ref("B"),"mediated":ref("X")}},
        "B":{"title":"B","fields":{}},
        "X":{"title":"X","fields":{"explains":ref("B",True)}}},"views":{}},
        "actions":{
            "a":{"scheme":"A","operation":"create","inputs":["direct","mediated"]},
            "b":{"scheme":"B","operation":"create","inputs":[]},
            "x":{"scheme":"X","operation":"create","inputs":["explains"],"required":["explains"]},
            "insert":{"scheme":"A","operation":"insert-intermediary","field":"direct",
                      "incoming":"mediated","outgoing":"explains","create":"x"}},
        "views":{},"templates":{},"checks":[]}
    def file(db,name,**kw):
        return invoke(db,name,{"title":name,"body":"Fixture",**kw},actor="Fixture",reason="Fixture")
    with Store(root) as db:
        install(db,p,actor="Fixture")
        b=file(db,"b"); other=file(db,"b")
        a=file(db,"a",direct=[str(b),str(other)] if many else str(b))
        with db.read() as r:
            edges=live_links(r,a,"direct")
            selected=uid(next(e for e in edges if uid(e["t"])==b)["a"])
            before=snapshot(r)
        inputs={"assertion":str(selected),"intermediary":{"title":"Bridge","body":"Authored interpretation"}}
        bad={**inputs,"intermediary":{**inputs["intermediary"],"explains":[str(other)] if many else str(other)}}
        rejected(lambda:invoke(db,"insert",bad,actor="Fixture",reason="Conflicting endpoint"))
        c=contribution(before[0],actor="Fixture",reason="Exact selected edge",action="insert",inputs=inputs)
        reviewed=review(db,c)
        assert reviewed["eligible"]
        with db.read() as r: assert snapshot(r)==before
        receipt=apply(db,c,reviewed); x=UUID(receipt["identity"])
        with db.read() as r:
            assert r.generation==before[0]["generation"]+1
            assert r.entity(selected).retired
            assert [uid(e["t"]) for e in live_links(r,a,"mediated")]==[x]
            assert [uid(e["t"]) for e in live_links(r,x,"explains")]==[b]
            assert [uid(e["t"]) for e in live_links(r,a,"direct")]==([other] if many else [])
            successor=snapshot(r)
        with db.read(at=before[0]["generation"]) as r:assert not r.entity(selected).retired
        rejected(lambda:invoke(db,"insert",inputs,actor="Fixture",reason="Stale selected edge"))
        with db.read() as r:assert snapshot(r)==successor
    print("GENERIC_INSERTION_OK",many,flush=True)

def project(root):
    pending=ROOT/"submitted"/(MIGRATION+".json")
    archived=ROOT/"contributions"/MIGRATION/"contribution.json"
    if not pending.exists() and not archived.exists():return
    c=read(pending if pending.exists() else archived)
    base=ROOT/"baseline"
    desc=read(base/"base.json")
    if pending.exists() and desc!=c["base"]:
        base=AUTHORED;desc=read(base/"base.json")
        assert desc==c["base"],"pinned authored baseline differs from the migration base"
    restore(root,desc,(base/"base.nq").read_bytes(),trusted_sha256=desc["sha256"])
    with Store(root) as db:
        with db.read() as r: initial=snapshot(r);p=load(r)
        if "articulate-judgement" not in p["actions"]:
            assert desc==c["base"]
            rv=review(db,c)
            assert rv["eligible"] and rv["delta"]["added"]==rv["delta"]["removed"]==2
            apply(db,c,rv)
        with db.read() as r:
            p=load(r)
            rule=next(q for q in p["checks"] if q["name"]=="opportunity-GUIDELINE-evidence")
            assert rule["expect"] is None
            rows=r.query(rule["query"])
            assert rows
            selected=uid(rows[0]["a"]);source=uid(rows[0]["id"]);target=uid(rows[0]["target"])
            before=snapshot(r);count=len(rows)
            direct=set(uid(e["a"]) for e in live_links(r,source,"evidence"))
        payload={"assertion":str(selected),"intermediary":{"title":"Fixture judgement","body":"Interpretation",
                 "scope":"Fixture scope","source":"Fixture attribution"}}
        intent=contribution(before[0],actor="Fixture",reason="Clarify one edge",action="articulate-judgement",inputs=payload)
        rv=review(db,intent);assert rv["eligible"]
        advisory=next(x for i,x in enumerate(rv["checks"]) if p["checks"][i]["name"]==rule["name"])
        assert advisory["expect"] is None and advisory["satisfied"] and len(advisory["result"]["rows"])==count-1
        with db.read() as r:assert snapshot(r)==before
        new=UUID(apply(db,intent,rv)["identity"])
        with db.read() as r:
            assert r.entity(selected).retired
            assert set(uid(e["a"]) for e in live_links(r,source,"evidence"))==direct-{selected}
            assert [uid(e["t"]) for e in live_links(r,new,"evidence")]==[target]
            assert len(r.query(rule["query"]))==count-1
            assert r.generation==before[0]["generation"]+1
            stable=snapshot(r)
        rejected(lambda:invoke(db,"articulate-judgement",payload,actor="Fixture",reason="Retired edge"))
        def bad_ground():
            with db.transaction(actor="Fixture",message="Mistyped",expected_generation=stable[0]["generation"]) as tx:
                tx.connect(source,predicate("grounds"),target)
                checks(tx,p)
        rejected(bad_ground)
        with db.read() as r:assert snapshot(r)==stable
        data={"title":"Fixture guideline","body":"Test","condition":"Fixture"}
        rejected(lambda:invoke(db,"propose-guideline",data,actor="Fixture",reason="Missing all grounds"))
        g=invoke(db,"propose-guideline",{**data,"evidence":[str(target)]},actor="Fixture",reason="Direct is valid")
        with db.read() as r:assert any(uid(e["id"])==g for e in r.query(rule["query"]))
        g2=invoke(db,"propose-guideline",{**data,"grounds":[str(new)]},actor="Fixture",reason="Mediated is valid")
        with db.read() as r:assert not any(uid(e["id"])==g2 for e in r.query(rule["query"]))
    print("ADVISORY_MEDIATION_OK",flush=True)

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        exercise_generic(root/"scalar",False);exercise_generic(root/"plural",True);project(root/"project")
