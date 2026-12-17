"""Exact-base, reviewed contributions, not an authoritative replay log.

Trusted, small snapshot publication only. No merge, external arbitrary RDF
import, signature/authentication or general synchronization.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4, uuid5
from pyoxigraph import Store as NativeStore, RdfFormat, NamedNode, Literal
from simple_substrate import Store, Conflict, Rejected, CapabilityUnavailable, NS
from .runtime import (PROFILE, DEFINITION, DIGEST, PREFIX, canonical, digest, load,
                     plan_action, stage_action, review_amendment, checks, native)
from .revision import plan_revision, stage_revision
from .concurrent import verify_intent, Blocked, canonical_uuid
from .reconciliation import reconcile_amendment


def hash_bytes(data):return sha256(data).hexdigest()


def snapshot(view):
    """Canonical sorted N-Quads for this named-node-only substrate subset.

    Complete current and history graphs; no blank nodes or empty graphs
    supported. This scans the entire dataset and is not a bulk export API.
    """
    lines=[]
    for suffix,body in (("", "?s ?p ?o"),(" ?g","GRAPH ?g { ?s ?p ?o }")):
        for row in view.query("SELECT ?s ?p ?o"+suffix+" WHERE { "+body+" }"):
            terms=[row["s"],row["p"],row["o"]]+([row["g"]] if suffix else [])
            if not isinstance(terms[0],NamedNode) or not isinstance(terms[1],NamedNode) or not isinstance(terms[2],(NamedNode,Literal)) or (suffix and not isinstance(terms[3],NamedNode)):
                raise ValueError("snapshot contains unsupported RDF terms")
            lines.append(" ".join(map(str,terms))+" .\n")
    data="".join(sorted(lines)).encode("utf-8")
    generation=view.generation
    return {"format":1,"schema":NS,"generation":generation,
            "head":str(view.commit(generation).id) if generation else None,
            "profile":digest(load(view)),"sha256":hash_bytes(data)},data


def restore(path,descriptor,data,*,trusted_sha256):
    """Restore an already trusted published snapshot into a NEW database.

    The expected hash is obtained out of band (e.g. reviewed Git tree).
    A digest alone is not a signature or structural validity proof.
    """
    path=Path(path)
    if path.exists():raise Conflict("restore target already exists")
    if descriptor.get("format")!=1 or descriptor.get("schema")!=NS:
        raise ValueError("unsupported snapshot")
    if hash_bytes(data)!=trusted_sha256 or descriptor.get("sha256")!=trusted_sha256:
        raise Conflict("snapshot digest mismatch")
    with TemporaryDirectory(dir=path.parent,prefix=".restore-") as tmp:
        staging=Path(tmp)/"db"
        native=NativeStore(str(staging))
        native.load(input=data,format=RdfFormat.N_QUADS)
        native.flush()
        del native
        with Store(staging) as db,db.read() as r:
            actual,roundtrip=snapshot(r)
            if actual!=descriptor or roundtrip!=data:raise Conflict("snapshot roundtrip differs")
        if path.exists():raise Conflict("restore target already exists")
        staging.rename(path)


def contribution(base,*,actor,reason,action=None,inputs=None,profile=None,id=None,depends_on=()):
    """An editable proposal, not a commit, which may be authored offline."""
    if action is None and profile is None:raise ValueError("empty contribution")
    result={"format":1,"id":str(uuid4() if id is None else UUID(str(id))),
            "base":base,"actor":actor,"reason":reason,
            "action":None if action is None else {"name":action,"inputs":inputs},
            "profile":profile}
    if depends_on:
        result["depends_on"]=list(depends_on)
        validate_amendment_dependencies(result)
    return result


def validate_amendment_dependencies(c):
    """Opt-in dependency ordering for a bounded additive create amendment."""
    deps=c.get("depends_on")
    if c.get("format")!=1 or not isinstance(c.get("profile"),dict) or not isinstance(c.get("action"),dict):
        raise ValueError("amendment dependencies require additive profile and create action")
    if not isinstance(deps,list) or not deps or not all(isinstance(d,str) for d in deps) or len(set(deps))!=len(deps) or c["id"] in deps:
        raise ValueError("invalid amendment dependencies")
    for d in deps:canonical_uuid(d)
    name=c["action"].get("name")
    spec=c["profile"].get("actions",{}).get(name,{})
    if spec.get("operation")!="create":raise ValueError("amendment dependencies require create action")
    return deps


def revision_contribution(base,*,actor,reason,profile,migration,id=None):
    """Explicit v2 bounded migration; v1 artifacts remain unchanged."""
    result=contribution(base,actor=actor,reason=reason,profile=profile,id=id)
    result["format"]=2
    result["migration"]=migration
    return result


def prepare(view,c):
    keys={"format","id","base","actor","reason","action","profile"}
    if c.get("format")==2:keys.add("migration")
    if c.get("format")==1 and "depends_on" in c:
        keys.add("depends_on");validate_amendment_dependencies(c)
    if c.get("format")==3:
        keys.update(("depends_on","requires","rebase"))
        if "allow_profile_extension" in c:keys.add("allow_profile_extension")
    if c.get("format") not in (1,2,3) or set(c)!=keys:
        raise ValueError("unsupported contribution envelope")
    id=UUID(c["id"])
    if str(id)!=c["id"]:raise ValueError("noncanonical contribution UUID")
    if not all(isinstance(c[k],str) and c[k].strip() for k in ("actor","reason")):
        raise ValueError("actor and reason required")
    actual,_=snapshot(view)
    stale_amendment=(c["format"]==1 and c["profile"] is not None and actual!=c["base"])
    intent_account=None
    if c["format"]==3:intent_account=verify_intent(view,c,actual)
    elif actual!=c["base"] and not stale_amendment:raise Conflict("contribution base differs")
    if view.find_commit(id) is not None:raise Conflict("contribution already committed")
    old=load(view)
    amendment=None
    p=old
    if c["format"]==2:
        if c["action"] is not None or c["profile"] is None:raise ValueError("migration must be a separate contribution")
        p=c["profile"]
        amendment=plan_revision(view,p,c["migration"])
        return id,p,amendment,None
    if c["profile"] is not None:
        if stale_amendment:
            p,account=reconcile_amendment(view,c,actual,old)
            amendment=review_amendment(view,p)
            amendment["reconciliation"]=account
        else:
            p=c["profile"]
            amendment=review_amendment(view,p)
            if amendment["candidate_digest"]==amendment["base_digest"]:raise ValueError("empty amendment")
    action=c["action"]
    if c["format"]==1 and "depends_on" in c:
        # In the exact-base case, require the same newly introduced create
        # boundary as stale additive reconciliation. Check before blocking.
        spec=p["actions"][action["name"]]
        if not stale_amendment and (action["name"] in old["actions"] or spec["scheme"] in old["catalog"]["schemes"]):
            raise Conflict("dependent amendment must create in a newly introduced scheme")
        missing=[d for d in c["depends_on"] if view.find_commit(UUID(d)) is None]
        if missing:raise Blocked("awaiting committed dependencies: "+", ".join(missing))
    if action is None:
        if amendment is None:raise ValueError("empty contribution")
        plan=None
    else:
        if set(action)!={"name","inputs"}:raise ValueError("invalid action envelope")
        plan=plan_action(view,p,action["name"],action["inputs"])
        if intent_account is not None:plan["profile_reconciliation"]=intent_account
    return id,p,amendment,plan


def stage(tx,c,p,amendment,plan):
    if amendment:
        tx.set_values(PROFILE,DEFINITION,[canonical(p)])
        tx.set_values(PROFILE,DIGEST,[digest(p)])
    if c["format"]==2:
        stage_revision(tx,amendment,c["actor"])
    if plan is None:return None
    # Allocation order is stable, including plural reference occurrence order.
    namespace=UUID(c["id"])
    counter=0
    def allocate():
        nonlocal counter
        counter+=1
        return uuid5(namespace,"surface-operation/"+str(counter))
    return stage_action(tx,p,plan,c["actor"],allocate)


def graph_query(n,kind):
    return f"CONSTRUCT {{ ?s ?p ?o }} WHERE {{ GRAPH <{NS}delta/{n}/{kind}> {{ ?s ?p ?o }} }}"


def triple_rows(result):
    return sorted([str(t.subject),str(t.predicate),str(t.object)] for t in result)


def detach(result):
    if type(result) is bool:return {"kind":"ask","value":result}
    if isinstance(result,tuple):
        variables,rows=result
        values=[[None if v is None else str(v) for v in row] for row in rows]
        # Policies are compared as bags; order is not a condition.
        values.sort(key=lambda row:tuple((v is not None,v or "") for v in row))
        return {"kind":"select","variables":variables,"rows":values}
    return {"kind":"graph","rows":triple_rows(result)}


def satisfied(expect,result):
    if expect is None:return True
    if result["kind"]=="ask":
        if expect not in ("true","false"):raise ValueError("ASK expectation mismatch")
        return result["value"]==(expect=="true")
    if expect not in ("empty","nonempty"):raise ValueError("result expectation mismatch")
    return bool(result["rows"])==(expect=="nonempty")


def evaluate(db,c):
    """Native candidate review, guaranteed veto. Never publish a preview."""
    with db.read() as r:
        id,p,amendment,plan=prepare(r,c)
        rules=native(r,p,plan)
        reconciled=amendment is not None and "reconciliation" in amendment
        integration_base=snapshot(r)[0] if c["format"]==3 or reconciled else c["base"]
    n=integration_base["generation"]+1
    try:
        with db.transaction(id=id,actor=c["actor"],message=c["reason"],
                            expected_generation=n-1) as tx:
            identity=stage(tx,c,p,amendment,plan)
            for check in p.get("checks",[]):tx.check(check["query"])
            for rule in rules:tx.check(rule["query"])
            tx.check(graph_query(n,"add"));tx.check(graph_query(n,"remove"))
            tx.check("ASK {}",expect="false")  # unconditional veto
        raise AssertionError("review transaction unexpectedly published")
    except Rejected as e:
        result=e.results
    if result[-1] is not True:raise Conflict("review veto did not evaluate")
    policy=[]
    for i,(rule,value) in enumerate(zip(p.get("checks",[])+rules,result[:-3])):
        normalized=detach(value)
        entry={"index":i,"query_sha256":hash_bytes(rule["query"].encode()),
               "expect":rule["expect"],"satisfied":satisfied(rule["expect"],normalized),
               "result":normalized}
        if "severity" in rule:
            # Native check entry; a new one takes the identity this filing creates.
            entry.update(check=rule["check"] or str(identity),severity=rule["severity"])
        policy.append(entry)
    delta={"added":triple_rows(result[-3]),"removed":triple_rows(result[-2])}
    summary={"format":c["format"],"contribution_sha256":digest(c),"base":integration_base,
             "identity":str(identity) if identity else None,"amendment":amendment,
             "action":c["action"],"actor":c["actor"],"reason":c["reason"],
             "candidate_profile":digest(p),"candidate_generation":n,
             "delta":{"sha256":digest(delta),"added":len(delta["added"]),"removed":len(delta["removed"])},
             "checks":policy,"eligible":all(x["satisfied"] or x.get("severity")=="advisory" for x in policy)}
    if rules:
        # The governing native check set is part of what was reviewed.
        summary["check_set"]=digest([{k:x[k] for k in ("check","query_sha256","expect","severity")} for x in policy if "check" in x])
    if c["format"]==3:
        summary.update(authored_base=c["base"],depends_on=c["depends_on"],requires=c["requires"],rebased=integration_base!=c["base"])
    if c["format"]==1 and "depends_on" in c:
        summary["depends_on"]=c["depends_on"]
    if reconciled:
        summary.update(authored_base=c["base"],reconciled=True,rebased=True)
    if plan is not None and "profile_reconciliation" in plan:
        summary["profile_reconciliation"]=plan["profile_reconciliation"]
    return summary,delta


def review(db,c):
    return evaluate(db,c)[0]


def exact_delta_query(n,kind,rows):
    # Terms originate only from the fresh native candidate, not a supplied
    # review file. Native set equality, including removal and empty graphs.
    graph=f"GRAPH <{NS}delta/{n}/{kind}> {{ ?s ?p ?o }}"
    values="VALUES (?s ?p ?o) { "+" ".join("("+ " ".join(row)+")" for row in rows)+" }"
    return "ASK { FILTER NOT EXISTS { "+graph+" MINUS { "+values+" } } FILTER NOT EXISTS { "+values+" MINUS { "+graph+" } } }"


def apply(db,c,reviewed):
    """Re-evaluate exact-base review, then publish only the reviewed delta.

    An explicit call represents integration, not proof of human approval.
    """
    fresh,delta=evaluate(db,c)
    if fresh!=reviewed:raise Conflict("review differs from current candidate")
    if not fresh["eligible"]:raise Conflict("review has failed checks")
    with db.read() as r:
        id,p,amendment,plan=prepare(r,c)
        rules=native(r,p,plan)
    n=fresh["candidate_generation"]
    with db.transaction(id=id,actor=c["actor"],message=c["reason"],
                        expected_generation=n-1) as tx:
        identity=stage(tx,c,p,amendment,plan)
        checks(tx,p,rules)
        tx.check(exact_delta_query(n,"add",delta["added"]),expect="true")
        tx.check(exact_delta_query(n,"remove",delta["removed"]),expect="true")
    receipt={"commit":str(id),"generation":n,"identity":str(identity) if identity else None}
    if c["format"]==3:receipt.update(authored_base=c["base"],integration_base=fresh["base"],intent_sha256=digest(c))
    if c["format"]==1 and "depends_on" in c:
        receipt["depends_on"]=c["depends_on"]
    if fresh.get("reconciled"):
        receipt.update(authored_base=c["base"],integration_base=fresh["base"],
                       intent_sha256=digest(c),
                       reconciliation_sha256=digest(fresh["amendment"]["reconciliation"]))
    if "profile_reconciliation" in fresh:
        receipt["profile_reconciliation_sha256"]=digest(fresh["profile_reconciliation"])
    return receipt
