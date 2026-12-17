"""One checkout-local CLI for configured records and portable contributions."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from uuid import UUID
from simple_substrate import Store, Assertion, MaterialReference, SubstrateError, entity_iri
from pyoxigraph import Store as NativeStore
from . import (install, load, discover, invoke, preview, capture, review_amendment,
               amend, snapshot, restore, contribution, revision_contribution, review, apply)
from .concurrent import intent, first_identity, review_difference
from .runtime import PREFIX, SCHEME, TITLE, BODY, field, uid


def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))


def write(value):print(json.dumps(value,indent=2,ensure_ascii=False,sort_keys=True,default=str))


def query_result(value):
    if type(value) is bool:return value
    return [{k:None if v is None else str(v) for k,v in row.items()} if isinstance(row,dict)
            else [str(row.subject),str(row.predicate),str(row.object)] for row in value]


def inspect(view,id):
    """Inspectable descriptors including retired references and meta-assertions."""
    obj=view.entity(id)
    result={"id":str(id),"kind":type(obj).__name__}
    if isinstance(obj,Assertion):
        result.update(source=str(obj.source),predicate=obj.predicate.value,target=str(obj.target),retired=obj.retired)
    elif isinstance(obj,MaterialReference):
        result.update(owner=str(obj.owner),role=obj.role.value,address=asdict(obj.address),
                      intervals=None if obj.intervals is None else [asdict(i) for i in obj.intervals],
                      retired=obj.retired,text=view.material(id).text)
    else:
        schemes=view.values(id,SCHEME)
        result["scheme"]=[v.value for v in schemes]
        result["title"]=[v.value for v in view.values(id,TITLE)]
        if len(schemes)==1:
            spec=load(view)["catalog"]["schemes"].get(next(iter(schemes)).value,{})
            result["fields"]={k:sorted(str(v) for v in view.values(id,field(k))) for k,s in spec.get("fields",{}).items() if s["kind"]!="reference"}
    return result


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("capabilities")
    q=sub.add_parser("assemble",help="optional legacy Luria schema adapter")
    q.add_argument("--root",type=Path,required=True);q.add_argument("--definitions",type=Path,required=True);q.add_argument("--project",required=True)
    q=sub.add_parser("identity",help="predict first allocated identity of a contribution")
    q.add_argument("id",type=UUID)
    q=sub.add_parser("review-difference");q.add_argument("--previous",required=True);q.add_argument("--current",required=True)
    q=sub.add_parser("draft",help="author offline against an exported baseline")
    q.add_argument("--base",required=True);q.add_argument("--actor",required=True);q.add_argument("--reason",required=True)
    q.add_argument("--action");q.add_argument("--inputs");q.add_argument("--profile");q.add_argument("--migration",help="explicit bounded vocabulary rename or label reallocation (requires --profile, no action)")
    q.add_argument("--concurrent",action="store_true");q.add_argument("--allow-rebase",action="store_true");q.add_argument("--allow-profile-extension",action="store_true",help="opt in to unchanged create grammar across additive profile extensions");q.add_argument("--depends-on",action="append",default=[]);q.add_argument("--requires",help="JSON list of exact field guards");q.add_argument("--id",type=UUID)
    for name in ("init","discover","profile","invoke","preview","capture","review-amendment","amend",
                 "export","restore","review","apply","query","inspect","commit","check"):
        q=sub.add_parser(name);q.add_argument("--db",type=Path,required=True)
        if name in ("init","review-amendment","amend"):q.add_argument("--profile",type=Path,required=True)
        if name in ("init","invoke","capture","amend"):q.add_argument("--actor",required=True)
        if name in ("invoke","amend"):q.add_argument("--reason",required=True)
        if name in ("invoke","preview","capture"):q.add_argument("name");q.add_argument("--inputs",type=Path,required=True)
        if name in ("amend","apply"):q.add_argument("--review",type=Path,required=True)
        if name in ("export","restore"):q.add_argument("--snapshot",type=Path,required=True)
        if name=="restore":q.add_argument("--descriptor",required=True);q.add_argument("--trusted-sha256",required=True)
        if name in ("review","apply"):q.add_argument("--contribution",required=True)
        if name=="query":q.add_argument("--sparql",type=Path,required=True)
        if name=="inspect":q.add_argument("identity",type=UUID)
        if name=="commit":q.add_argument("generation",type=int)
        if name in ("profile","inspect"):q.add_argument("--at",type=int)
    return p


def execute(a):
    cmd=a.command
    if cmd=="capabilities":
        return {"checked_update":callable(getattr(NativeStore,"checked_update",None)),
                "profile_format":1,"transport_format":1,"transport_formats":[1,2,3],"trusted_local_only":True}
    if cmd=="assemble":
        from .catalog import normalize
        c=read(a.definitions)[a.project]
        return {"format":1,"catalog":normalize(a.root),"actions":c["actions"],
                "views":c["views"],"templates":c["templates"],"checks":c.get("checks",[])}
    if cmd=="identity":return {"first_allocated_identity":str(first_identity(a.id))}
    if cmd=="review-difference":return review_difference(read(a.previous),read(a.current))
    if cmd=="draft":
        if a.concurrent:
            if a.profile or a.migration or not a.action or not a.inputs:raise ValueError("concurrent intent requires one action, no profile/migration")
            return intent(read(a.base),actor=a.actor,reason=a.reason,action=a.action,inputs=read(a.inputs),depends_on=a.depends_on,requires=read(a.requires) if a.requires else [],rebase=a.allow_rebase,allow_profile_extension=a.allow_profile_extension,id=a.id)
        if a.allow_rebase or a.allow_profile_extension or a.requires:raise ValueError("concurrent options require --concurrent")
        if a.depends_on and (not a.profile or not a.action or a.migration):raise ValueError("dependencies require --concurrent or an additive profile/create action")
        if a.migration:
            if not a.profile or a.action or a.inputs:raise ValueError("migration requires profile, no action")
            return revision_contribution(read(a.base),actor=a.actor,reason=a.reason,profile=read(a.profile),migration=read(a.migration),id=a.id)
        if (a.action is None)!=(a.inputs is None):raise ValueError("--action and --inputs must accompany each other")
        return contribution(read(a.base),actor=a.actor,reason=a.reason,action=a.action,
              inputs=read(a.inputs) if a.inputs else None,profile=read(a.profile) if a.profile else None,id=a.id,depends_on=a.depends_on)
    if cmd=="restore":
        restore(a.db,read(a.descriptor),a.snapshot.read_bytes(),trusted_sha256=a.trusted_sha256)
        return {"restored":True}
    if cmd=="init":
        if a.db.exists():raise ValueError("init requires nonexistent database path")
        # Reject before creating a database when capability is missing.
        p=read(a.profile)
        from .runtime import validate_profile
        validate_profile(p)
        if p.get("checks") and not callable(getattr(NativeStore,"checked_update",None)):
            raise ValueError("profile requires patched checked_update binding")
    elif not a.db.is_dir():raise ValueError("database not initialized")
    with Store(a.db) as db:
        if cmd=="init":install(db,p,actor=a.actor);return {"installed":True}
        if cmd=="invoke":return {"identity":str(invoke(db,a.name,read(a.inputs),actor=a.actor,reason=a.reason))}
        if cmd=="capture":
            id,source,rendered=capture(db,a.name,read(a.inputs),actor=a.actor)
            return {"identity":str(id),"sources":str(source),"rendered":str(rendered)}
        if cmd=="amend":amend(db,read(a.profile),read(a.review),actor=a.actor,reason=a.reason);return {"amended":True}
        if cmd=="review":return review(db,read(a.contribution))
        if cmd=="apply":return apply(db,read(a.contribution),read(a.review))
        with db.read(at=getattr(a,"at",None)) as r:
            if cmd=="discover":return discover(r)
            if cmd=="profile":return load(r)
            if cmd=="preview":return preview(r,a.name,read(a.inputs))
            if cmd=="review-amendment":return review_amendment(r,read(a.profile))
            if cmd=="export":
                d,data=snapshot(r)
                with a.snapshot.open("xb") as f:f.write(data)
                return d
            if cmd=="query":return query_result(r.query(a.sparql.read_text(encoding="utf-8")))
            if cmd=="inspect":return inspect(r,a.identity)
            if cmd=="commit":
                c=asdict(r.commit(a.generation));delta=r.changes(a.generation)
                c["added"]=sorted(map(str,delta.added));c["removed"]=sorted(map(str,delta.removed));return c
            if cmd=="check":
                # Committed observation, not a guarantee about future candidates.
                from .transport import satisfied
                from .runtime import native
                p=load(r);results=[]
                for rule in p.get("checks",[])+native(r,p):
                    value=r.query(rule["query"])
                    normalized={"kind":"ask","value":value} if type(value) is bool else {"kind":"rows","rows":query_result(value)}
                    result={"expect":rule["expect"],"satisfied":satisfied(rule["expect"],normalized),"result":normalized}
                    if "severity" in rule:result.update(check=rule["check"],severity=rule["severity"])
                    results.append(result)
                return {"generation":r.generation,"checks":results,
                        "eligible":all(x["satisfied"] or x.get("severity")=="advisory" for x in results)}
    raise ValueError("unknown command")


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        write(execute(args))
    except (SubstrateError,ValueError,TypeError,KeyError,ImportError,OSError,SyntaxError) as e:
        print(f"{type(e).__name__}: {e}",file=sys.stderr)
        return 1
    return 0
