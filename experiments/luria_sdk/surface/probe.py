"""Exercise three real schema catalogs with different declared interactions."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from pyoxigraph import Store as NativeStore, Literal
from simple_substrate import Store, Rejected, Conflict, CapabilityUnavailable, entity_iri
from catalog import normalize
from runtime import *

HERE=Path(__file__).parent
CONFIGS=json.loads((HERE/"profiles.json").read_text())
ACTOR="Synthetic pilot"


def profile(name,catalog,strict=False):
    cfg=CONFIGS[name]
    # Example parameterized role brief over a project-specific selection.
    query=PREFIX+"SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme ?scheme ; sf:title ?title . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?title ?ref"
    p={"format":1,"catalog":catalog,"actions":cfg["actions"],
       "views":{"brief":{"parameters":{"scheme":[cfg["view_scheme"]],"role":["reader","writer"]},
                        "query":query,"template":"brief"}},
       "templates":{"brief":"{% include 'standing' %}\n{% for e in entries %}{{ e.text }}\n{% endfor %}",
                    "standing":"Role: {{ parameters.role }}. {% if parameters.role == 'reader' %}Read only.{% else %}File contributions for review.{% endif %}"},
       "checks":[]}
    if strict:
        p["checks"]=[{"query":PREFIX+"SELECT ?title WHERE { ?a sf:scheme ?s ; sf:title ?title . ?b sf:scheme ?s ; sf:title ?title . FILTER(?a != ?b) }","expect":"empty"}]
    return p


def term(catalog,scheme,name,preferred=None):
    spec=catalog["schemes"][scheme]["fields"][name]
    terms=spec["terms"]
    if preferred in terms:return preferred
    if not terms:raise AssertionError("missing vocabulary: "+name)
    return sorted(terms)[0]


def author(db,name,cat):
    def create(action,**kwargs):return invoke(db,action,kwargs,actor=ACTOR,reason="Synthetic action")
    if name=="luria":
        tags=[term(cat,"ADR","tags")]
        a=create("file-decision",title="Decision",body="Decision text.",tags=tags)
        create("file-principle",title="Principle",body="Principle text.",tags=[term(cat,"DP","tags")])
        return a
    if name=="anthology":
        tags=[term(cat,"LIT","tags")]
        a=create("register-work",title="Work A",body="Work A text.",published="2026-01-01",tags=tags)
        b=create("register-work",title="Work B",body="Work B text.",published="2026-02-01",tags=tags)
        params={"title":"Practice","body":"Practice text.","source":[str(b),str(a)],
                "tags":[term(cat,"SOTA","tags")],"consensus":term(cat,"SOTA","consensus","unassessed")}
        c=create("recommend-practice",**params)
        with db.read() as r:
            rows=r.query(PREFIX+"SELECT ?target WHERE { ?a a ss:Assertion ; ss:source "+str(entity_iri(c))+" ; ss:predicate <"+predicate("source")+"> ; ss:target ?target ; sf:index ?n } ORDER BY ?n")
            assert [uid(x["target"]) for x in rows]==[b,a]
        params["source"]=[str(c)]
        try:create("recommend-practice",**params)
        except ValueError:pass
        else:raise AssertionError("wrong target accepted")
        params["source"]=[str(a)];params["consensus"]="__not_declared__"
        try:create("recommend-practice",**params)
        except ValueError:pass
        else:raise AssertionError("unknown closed vocabulary accepted")
        return c
    args={"role":term(cat,"CLAIM","role","thesis"),"warrant":term(cat,"CLAIM","warrant","interpretive"),
          "tags":[term(cat,"CLAIM","tags")],"defeated_if":"A contrary observation."}
    a=create("file-claim",title="Claim A",body="Claim A text.",**args)
    b=create("file-claim",title="Claim B",body="Claim B text.",**args)
    c=create("file-claim",title="Claim C",body="Claim C text.",**args)
    create("record-reliance",source=str(b),target=str(a))
    return a,b,c


def run(name,root,native):
    cat=normalize(root)
    expected={"luria":2,"anthology":6,"nucleation":16}
    assert len(cat["schemes"])==expected[name]
    original=deepcopy(cat)
    if name=="nucleation":removed=cat["schemes"]["CLAIM"]["fields"].pop("corroborates")
    p=profile(name,cat,native)
    with TemporaryDirectory() as tmp,Store(Path(tmp)/"db") as db:
        install(db,p,actor=ACTOR)
        made=author(db,name,cat)
        params={"scheme":CONFIGS[name]["view_scheme"],"role":"reader"}
        with db.read() as r:
            surface=discover(r);base=preview(r,"brief",params)
            other=preview(r,"brief",{**params,"role":"writer"})
            assert "Read only." in base["text"] and "File contributions for review." in other["text"]
            assert base["entries"]==other["entries"] and base["entries"]
            assert r.generation==base["generation"]
        id,source,output=capture(db,"brief",params,actor=ACTOR)
        amendment=None
        if name=="nucleation":
            a,b,c=made
            try:invoke(db,"record-corroboration",{"source":str(c),"target":str(a)},actor=ACTOR,reason="Before amendment")
            except ValueError:pass
            else:raise AssertionError("undeclared action accepted")
            new=deepcopy(p);new["catalog"]["schemes"]["CLAIM"]["fields"]["corroborates"]=removed
            new["actions"]["record-corroboration"]={"label":"Record independent evidence","operation":"link","scheme":"CLAIM","field":"corroborates"}
            with db.read() as r:
                amendment=review_amendment(r,new)
                assert amendment["added_fields"]["CLAIM"]["existing_entries"]==3
                before=r.generation
            amend(db,new,amendment,actor=ACTOR,reason="Represent independent evidence without dependence")
            invoke(db,"record-corroboration",{"source":str(c),"target":str(a)},actor=ACTOR,reason="Independent evidence")
            with db.read() as r:
                q=PREFIX+"SELECT ?s ?p ?t WHERE { ?edge a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t }"
                actual={(uid(x["s"]),x["p"].value,uid(x["t"])) for x in r.query(q)}
                assert actual=={(b,predicate("rests_on"),a),(c,predicate("corroborates"),a)}
                assert r.material(output).text==base["text"]
                assert r.material(source).text=="".join(e["text"] for e in base["entries"])
            with db.read(at=before) as r:assert "record-corroboration" not in load(r)["actions"]
            try:amend(db,new,amendment,actor=ACTOR,reason="Stale review")
            except Conflict:pass
            else:raise AssertionError("stale review accepted")
        if native:
            # Run a new action that would duplicate a title within its scheme.
            # Use the Luria sample as the strict policy witness.
            if name=="luria":
                with db.read() as r:before=r.generation
                try:invoke(db,"file-decision",{"title":"Decision","body":"Duplicate","tags":[term(cat,"ADR","tags")]},actor=ACTOR,reason="Veto fixture")
                except Rejected:pass
                else:raise AssertionError("candidate check did not veto")
                with db.read() as r:assert r.generation==before
        result={"project":name,"schemes":len(original["schemes"]),"legacy_views":len(original["views"]),
                "actions":sorted(surface["actions"]),"selected":len(base["entries"]),"amendment":amendment,
                "native_checks":native,"mismatches":0}
    if not native:
        with Store() as db:
            try:install(db,profile(name,cat,True),actor=ACTOR)
            except CapabilityUnavailable:pass
            else:raise AssertionError("stock binding did not fail closed")
            with db.read() as r:assert r.generation==0
    return result


if __name__=="__main__":
    a=argparse.ArgumentParser()
    for name in CONFIGS:a.add_argument("--"+name,type=Path,required=True)
    a.add_argument("--native",action="store_true")
    a.add_argument("--output",type=Path,required=True)
    args=a.parse_args()
    if args.native:assert hasattr(NativeStore,"checked_update")
    results=[run(name,getattr(args,name),args.native) for name in CONFIGS]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(results,indent=2)+"\n")
    print("SURFACE_RESULT "+json.dumps(results),flush=True)
