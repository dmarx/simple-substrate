"""Prepare a native code-to-rationale attribution from metadata-only Git pins.

No code ingestion, repinning, automatic publication, or implication that
implementation verifies a theory. The authoritative rationale entries must
exist before an actual contribution is prepared.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sensor import git, resolve_slice, make_pin, blob_text
from simple_substrate import Store, Conflict
from luria_sdk import restore, snapshot, load, contribution, review, apply
from luria_sdk.concurrent import first_identity
from luria_sdk.runtime import PREFIX, SCHEME, field, canonical, live_links, uid
from pyoxigraph import Literal

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEME_NAME = "IMPLEMENTATION_ATTRIBUTION"
ACTION = "attribute-implementation"
ACTOR = "Assistant (project-record contribution; owner rationale attributed)"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def checked_manifest(repo, m):
    if m["format"] != 1 or m["attribution_kind"] != "motivated-by":
        raise Conflict("unsupported attribution manifest")
    repository = m["repository"]
    expected_id = str(uuid5(NAMESPACE_URL, "https://api.github.com/repositories/" + str(repository["provider_id"])))
    if repository["repository_id"] != expected_id:
        raise Conflict("repository identity does not match manifest binding")
    if not m["selections"] or not m["rationale"]:
        raise Conflict("attribution requires selections and rationale")
    for row in m["selections"]:
        pin = row["pin"]
        if pin["commit"] != m["source_commit"]:
            raise Conflict("selection commit differs")
        selected = resolve_slice(repo, expected_id, pin)
        if len(selected) != 1:
            raise Conflict("this manifest requires one exact interval per selection")
        # Cross-check the human display line range against the same native
        # codepoint intervals. Text is transient and never in the output.
        text = blob_text(repo, pin["blob"])
        a, b = pin["intervals"][0]
        start, end = row["lines"]
        lines = text.splitlines(keepends=True)
        if not 1 <= start <= end <= len(lines):
            raise Conflict("invalid display line range")
        if (a,b) != (sum(map(len,lines[:start-1])),sum(map(len,lines[:end]))):
            raise Conflict("display lines differ from exact pin")
    seen = set()
    for r in m["rationale"]:
        if r["scheme"] not in ("HYPOTHESIS","OBSERVATION","DECISION"):
            raise Conflict("unsupported rationale scheme")
        if str(first_identity(r["contribution"])) != r["entry"] or r["entry"] in seen:
            raise Conflict("rationale identity differs or repeats")
        seen.add(r["entry"])
    return m

def extend(old):
    p = deepcopy(old)
    fields = {
        "code":{"kind":"text","many":False,"required":False},
        "status":{"kind":"vocabulary","many":False,"closed":True,"terms":{"Attributed":{}}},
        "source_selections":{"kind":"text","many":True,"required":True,
            "blurb":"Canonical metadata-only external Git pins with scope and role; validated by the project adapter, not a generic SDK material type."},
        "motivated_by":{"kind":"reference","many":True,"required":True,
            "targets":["HYPOTHESIS","OBSERVATION","DECISION"],
            "blurb":"Design provenance: knowledge that motivated implementation. Not epistemic reliance, authorship, proof, or automatic endorsement."},
        "verification":{"kind":"text","many":False,"required":True,
            "blurb":"Observed implementation checks and their scope; not verification of the motivating hypothesis."},
        "provenance":{"kind":"text","many":False,"required":True},
    }
    s = {"title":"Implementation attribution","blurb":"An independently addressable account linking exact code selections to motivating knowledge without owning or copying code.","fields":fields}
    a = {"operation":"create","scheme":SCHEME_NAME,"label":"Attribute implementation to rationale",
         "inputs":["source_selections","motivated_by","verification","provenance"],
         "required":["source_selections","motivated_by","verification","provenance"],
         "fixed":{"status":"Attributed"},"allocate_label":{"field":"code","prefix":"ATTR-","width":3}}
    v = {"parameters":{"role":["reader","contributor"]},
         "query":PREFIX+'SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme "'+SCHEME_NAME+'" ; <'+field("code")+'> ?code . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } ORDER BY ?code ?ref',
         "template":"implementation-attributions"}
    template = "## Implementation attribution (design provenance, not governing instructions)\n{% for e in entries %}\n{{ e.text }}\nReference: {{ e.reference }}\n{% endfor %}"
    additions = [(p["catalog"]["schemes"],SCHEME_NAME,s),(p["actions"],ACTION,a),
        (p["views"],"implementation-attributions",v),(p["templates"],"implementation-attributions",template)]
    for family,k,value in additions:
        if k in family and family[k] != value:
            raise Conflict("incompatible existing attribution declaration: "+k)
        family[k] = value
    return p

def prepare(db, m):
    """Derive exactly one contribution against the actually installed base."""
    with db.read() as r:
        old = load(r)
        base,_ = snapshot(r)
        for source in m["rationale"]:
            if r.find_commit(UUID(source["contribution"])) is None:
                raise Conflict("rationale contribution is not published in this record: "+source["contribution"])
            if r.values(UUID(source["entry"]), SCHEME) != frozenset([Literal(source["scheme"])]):
                raise Conflict("rationale target scheme or identity differs")
    p = extend(old)
    body = ["# Git file sensor implementation attribution",
        "Motivated by the following independently addressable rationale (not proof of it):"]
    for x in m["rationale"]:
        body.append("- "+x["entry"]+" ("+x["scheme"]+"): "+x["role"])
    body += ["","Exact code selections (source remains in Git):"]
    for s in m["selections"]:
        pin = s["pin"]
        a,b = s["lines"]
        url = "https://github.com/"+m["repository"]["full_name"]+"/blob/"+pin["commit"]+"/"+pin["path"]+"#L"+str(a)+"-L"+str(b)
        body.append("- ["+s["title"]+"]("+url+"): "+s["role"])
    body += ["","Verification: https://github.com/"+m["repository"]["full_name"]+"/actions/runs/"+str(m["verification"]["run_id"]),
             m["verification"]["scope"],"",m["provenance"],
             "A later source revision is not automatically attributed by this historical selection. Review a new selection explicitly; a change finding is not a withdrawal of the rationale."]
    inputs = {"title":"Git file sensor realizes the proposed sensory coupling",
              "body":"\n".join(body),
              "source_selections":[canonical(s) for s in m["selections"]],
              "motivated_by":[x["entry"] for x in m["rationale"]],
              "verification":canonical(m["verification"]),
              "provenance":m["provenance"]}
    return contribution(base, id=UUID(m["attribution_id"]), actor=ACTOR,
                        reason="Preserve exact code-to-rationale design provenance without ingesting external source bytes.",
                        action=ACTION, inputs=inputs, profile=None if p==old else p)

def historical_file(commit, path):
    return git(ROOT,"show",commit+":"+path).stdout

def rehearse(m):
    """Replay the two pending rationale drafts on an isolated historical replica."""
    pinned = m["source_commit"]
    base = json.loads(historical_file(pinned,"project-record/baseline/base.json"))
    data = historical_file(pinned,"project-record/baseline/base.nq")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"db"
        restore(path,base,data,trusted_sha256=base["sha256"])
        with Store(path) as db:
            try:
                prepare(db,m)
            except Conflict as e:
                assert "not published" in str(e)
            else:
                raise AssertionError("unpublished rationale accepted")
            # Apply source request first, then its theoretical hypothesis/profile.
            # These disposable applications are not owner authorization.
            for target in reversed(m["rationale"]):
                draft = json.loads(historical_file(pinned,"project-record/submitted/"+target["contribution"]+".json"))
                v = review(db,draft)
                assert v["eligible"] and all(c["satisfied"] for c in v["checks"])
                apply(db,draft,v)
                assert v["identity"] == target["entry"]
            c = prepare(db,m)
            v = review(db,c)
            assert v["eligible"] and all(x["satisfied"] for x in v["checks"])
            assert v["amendment"]["added_schemes"] == [SCHEME_NAME]
            apply(db,c,v)
            identity = first_identity(c["id"])
            with db.read() as r:
                assert r.values(identity,SCHEME)==frozenset([Literal(SCHEME_NAME)])
                links = live_links(r,identity,"motivated_by")
                assert len(links)==len(m["rationale"])
                assert {str(uid(x["t"])) for x in links}=={x["entry"] for x in m["rationale"]}
                stored = json.loads(next(iter(r.values(identity,field("source_selections")))).value)
                assert stored == [canonical(x) for x in m["selections"]]
                desc, raw = snapshot(r)
                for s in m["selections"]:
                    for text in resolve_slice(ROOT,m["repository"]["repository_id"],s["pin"]):
                        assert text.encode("utf-8") not in raw
                assert r.find_commit(UUID(c["id"])) is not None
            print("CODE_RATIONALE_ATTRIBUTION_OK "+json.dumps({"entry":str(identity),
                "selections":len(m["selections"]),"rationale_links":len(links),
                "checks":len(v["checks"]),"generation":desc["generation"]},sort_keys=True),flush=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["rehearse","prepare"])
    parser.add_argument("--record",type=Path,default=ROOT/"project-record"/"baseline")
    parser.add_argument("--manifest",type=Path,default=HERE/"attribution.json")
    args = parser.parse_args()
    m = checked_manifest(ROOT,read(args.manifest))
    if args.command=="rehearse":
        rehearse(m)
        return
    base = read(args.record/"base.json")
    data = (args.record/"base.nq").read_bytes()
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"db"
        restore(path,base,data,trusted_sha256=base["sha256"])
        with Store(path) as db:
            c = prepare(db,m)
            v = review(db,c)
            if not v["eligible"] or not all(x["satisfied"] or x.get("severity") == "advisory" for x in v["checks"]):
                raise Conflict("attribution candidate not eligible")
            print(json.dumps(c,ensure_ascii=False,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
