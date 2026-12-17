"""Reuse the create allocator on existing identities, with exact replay."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import json
from pyoxigraph import Literal
from simple_substrate import Store, Conflict
from luria_sdk import install, invoke, load, snapshot, restore, revision_contribution, review, apply
from luria_sdk.runtime import field, SCHEME
from luria_sdk.revision import expected_profile

ROOT=Path(__file__).resolve().parents[1]/"project-record"
def read(path):return json.loads(path.read_text(encoding="utf-8"))
def rejected(fn):
    try:fn()
    except (Conflict,ValueError):return
    raise AssertionError("expected refusal")

def exercise(root):
    f={"kind":"text","many":False,"required":False}
    p={"format":1,"catalog":{"schemes":{"ITEM":{"title":"Item","fields":{"code":f}},
        "OTHER":{"title":"Other","fields":{"code":f}}},"views":{}},
        "actions":{
            "manual":{"operation":"create","scheme":"ITEM","inputs":["code"],"required":["code"]},
            "file":{"operation":"create","scheme":"ITEM","inputs":[],"allocate_label":{"field":"code","prefix":"NEW-","width":3}},
            "other":{"operation":"create","scheme":"OTHER","inputs":["code"],"required":["code"]}},
        "views":{},"templates":{},"checks":[]}
    migration={"kind":"reallocate-labels","action":"file","retire_actions":["manual"]}
    with Store(root/"synthetic") as db:
        install(db,p,actor="Fixture")
        a=invoke(db,"manual",{"title":"First","body":"A","code":"OLD-2"},actor="Fixture",reason="Create")
        keep=invoke(db,"file",{"title":"Keep","body":"Keep"},actor="Fixture",reason="Create")
        other=invoke(db,"other",{"title":"Other","body":"Other","code":"NEW-009"},actor="Fixture",reason="Occupied elsewhere")
        # Two identities created in one native commit, in reverse UUID order.
        lo=UUID("00000000-0000-4000-8000-000000000001")
        hi=UUID("00000000-0000-4000-8000-000000000002")
        with db.transaction(actor="Fixture",message="Same generation") as tx:
            for id in (hi,lo):
                tx.create(id=id);tx.set_values(id,SCHEME,["ITEM"])
            tx.set_values(hi,field("code"),["OLD-1"])
        with db.read() as r:base,data=snapshot(r)
        new,retired=expected_profile(p,migration)
        assert retired==["manual"] and "manual" not in new["actions"]
        c=revision_contribution(base,actor="Fixture",reason="Reallocate",profile=new,migration=migration)
        v=review(db,c)
        assert v["eligible"]
        labels=v["amendment"]["labels"]
        assert [row["entry"] for row in labels]==list(map(str,(a,lo,hi)))
        assert [row["old"] for row in labels]==["OLD-2",None,"OLD-1"]
        assert [row["new"] for row in labels]==["NEW-010","NEW-011","NEW-012"]
        assert labels[1]["creation_generation"]==labels[2]["creation_generation"]>labels[0]["creation_generation"]
        with db.read() as r:assert snapshot(r)==(base,data)
        wrong=deepcopy(new);wrong["checks"]=[{"query":"ASK {}","expect":"true"}]
        rejected(lambda:review(db,revision_contribution(base,actor="Fixture",reason="Extra edit",profile=wrong,migration=migration)))
        rejected(lambda:expected_profile(p,{**migration,"retire_actions":["other"]}))
        tampered=deepcopy(v);tampered["amendment"]["labels"][0]["new"]="NEW-123"
        rejected(lambda:apply(db,c,tampered))
        receipt=apply(db,c,v)
        with db.read() as r:
            accepted=snapshot(r)
            assert load(r)==new
            assert r.values(keep,field("code"))==frozenset([Literal("NEW-001")])
            assert r.values(other,field("code"))==frozenset([Literal("NEW-009")])
            for row in labels:assert r.values(UUID(row["entry"]),field("code"))==frozenset([Literal(row["new"])])
        with db.read(at=base["generation"]) as r:
            assert load(r)==p
            assert r.values(a,field("code"))==frozenset([Literal("OLD-2")])
            assert not r.values(lo,field("code"))
        rejected(lambda:apply(db,c,v))
        empty={**migration,"retire_actions":[]}
        rejected(lambda:review(db,revision_contribution(accepted[0],actor="Fixture",reason="No-op",profile=new,migration=empty)))
    restore(root/"replay",base,data,trusted_sha256=base["sha256"])
    with Store(root/"replay") as db:
        assert review(db,c)==v and apply(db,c,v)==receipt
        with db.read() as r:assert snapshot(r)==accepted
        id=invoke(db,"file",{"title":"Next","body":"Next"},actor="Fixture",reason="Create")
        with db.read() as r:assert r.values(id,field("code"))==frozenset([Literal("NEW-013")])

def project(root):
    base=read(ROOT/"baseline/base.json")
    restore(root/"project",base,(ROOT/"baseline/base.nq").read_bytes(),trusted_sha256=base["sha256"])
    with Store(root/"project") as db:
        with db.read() as r:
            p=load(r)
            if "propose-decision" not in p["actions"]:return
            before={(str(x["s"]),str(x["p"]),str(x["o"])) for x in r.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o }")}
            retired=[name for name in ("propose","propose-auto") if name in p["actions"]]
        if not retired:return  # normalization already published
        migration={"kind":"reallocate-labels","action":"propose-decision","retire_actions":retired}
        new,_=expected_profile(p,migration)
        c=revision_contribution(base,actor="Fixture",reason="Reallocate decisions",profile=new,migration=migration)
        v=review(db,c)
        # Advisory checks report without blocking (live record: e.g. unrelayed upstream tags).
        assert v["eligible"] and all(x["satisfied"] or x.get("severity")=="advisory" for x in v["checks"])
        rows=v["amendment"]["labels"]
        assert rows and all(x["new"].startswith("DEC-") for x in rows)
        apply(db,c,v)
        with db.read() as r:
            after={(str(x["s"]),str(x["p"]),str(x["o"])) for x in r.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o }")}
            changed=r.changes(r.generation)
            permitted={field("code"),"urn:luria:surface:v1:definition","urn:luria:surface:v1:digest"}
            assert all(t.predicate.value in permitted for t in changed.added|changed.removed)
            assert load(r)==new
            for row in rows:assert r.values(UUID(row["entry"]),field("code"))==frozenset([Literal(row["new"])])
            # Compare every non-label/non-profile domain triple exactly.
            ignore={"<"+x+">" for x in permitted|{"urn:simple-substrate:v3:generation"}}
            assert {t for t in before if t[1] not in ignore}=={t for t in after if t[1] not in ignore}
        with db.read(at=base["generation"]) as r:
            for row in rows:
                expected=frozenset() if row["old"] is None else frozenset([Literal(row["old"])])
                assert r.values(UUID(row["entry"]),field("code"))==expected

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        root=Path(tmp);exercise(root);project(root)
    print("LABEL_REALLOCATION_OK",flush=True)
