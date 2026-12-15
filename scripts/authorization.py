"""Content-bound authorization attestations; not authentication or signatures."""
import json
from hashlib import sha256
from uuid import UUID

def digest(data):return sha256(data).hexdigest()

def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf-8")

def require(ok,message):
    if not ok:raise ValueError(message)

def packet(contribution,review,git_head):
    c=json.loads(contribution)
    require(review["eligible"],"cannot authorize ineligible review")
    require(review["contribution_sha256"]==digest(canonical(c)),"review does not describe submission")
    require(str(UUID(c["id"]))==c["id"],"invalid contribution identity")
    require(isinstance(git_head,str) and len(git_head) in (40,64) and all(x in "0123456789abcdef" for x in git_head),"invalid inspected Git head")
    return {"format":1,"authority":"refs/heads/main","git_head":git_head,
            "id":c["id"],"submission_sha256":digest(contribution),
            "integration_base":review["base"],"review":review}

MAX_BATCH = 8


def batch_packet(git_head,steps):
    """One Git target; an ordered chain of exact native reviews and results."""
    p={"format":2,"authority":"refs/heads/main","git_head":git_head,"steps":steps}
    validate_batch_packet(p)
    return p


def validate_batch_packet(p):
    require(isinstance(p,dict) and set(p)=={"format","authority","git_head","steps"}
            and p["format"]==2 and p["authority"]=="refs/heads/main","invalid batch packet")
    steps=p["steps"]
    require(isinstance(steps,list) and 2<=len(steps)<=MAX_BATCH,"batch must have 2–8 steps")
    seen=set();previous=None
    for step in steps:
        require(isinstance(step,dict) and set(step)=={"packet","result"},"invalid batch step")
        item=step["packet"];result=step["result"]
        require(item["format"]==1 and item["authority"]==p["authority"] and item["git_head"]==p["git_head"],"batch target differs")
        id=item["id"];require(str(UUID(id))==id and id not in seen,"duplicate or invalid batch identity");seen.add(id)
        base=item["integration_base"];review=item["review"]
        require(review["eligible"] and review["base"]==base,"invalid batch review")
        require(previous is None or previous==base,"discontinuous batch native base")
        require(result["head"]==id and result["generation"]==base["generation"]+1
                and review["candidate_generation"]==result["generation"]
                and review["candidate_profile"]==result["profile"],"invalid batch successor")
        previous=result
    return steps


def authorize(packet,*,actor,reason):
    require(isinstance(actor,str) and actor.strip() and isinstance(reason,str) and reason.strip(),"authorizer and rationale required")
    if packet.get("format")==2:
        validate_batch_packet(packet)
        return {"format":2,"decision":"authorize-batch","actor":actor,"reason":reason,
                "packet":packet,"packet_sha256":digest(canonical(packet))}
    return {"format":1,"decision":"authorize-integration","actor":actor,"reason":reason,
            "packet":packet,"packet_sha256":digest(canonical(packet))}

def verify_batch(auth):
    require(set(auth)=={"format","decision","actor","reason","packet","packet_sha256"}
            and auth["format"]==2 and auth["decision"]=="authorize-batch","invalid batch authorization")
    require(isinstance(auth["actor"],str) and auth["actor"].strip() and isinstance(auth["reason"],str) and auth["reason"].strip(),"authorizer and rationale required")
    p=auth["packet"]
    steps=validate_batch_packet(p)
    require(auth["packet_sha256"]==digest(canonical(p)),"authorization packet digest differs")
    return steps


def verify(auth,contribution,review):
    if auth.get("format")==2:
        steps=verify_batch(auth)
        p=packet(contribution,review,auth["packet"]["git_head"])
        require(any(step["packet"]==p for step in steps),"authorization does not match exact batch member")
        return p
    require(set(auth)=={"format","decision","actor","reason","packet","packet_sha256"} and auth["format"]==1 and auth["decision"]=="authorize-integration","invalid authorization")
    require(isinstance(auth["actor"],str) and auth["actor"].strip() and isinstance(auth["reason"],str) and auth["reason"].strip(),"authorizer and rationale required")
    p=auth["packet"]
    require(p==packet(contribution,review,p["git_head"]),"authorization does not match exact submission or fresh review")
    require(auth["packet_sha256"]==digest(canonical(p)),"authorization packet digest differs")
    return p
