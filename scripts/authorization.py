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

def authorize(packet,*,actor,reason):
    require(isinstance(actor,str) and actor.strip() and isinstance(reason,str) and reason.strip(),"authorizer and rationale required")
    return {"format":1,"decision":"authorize-integration","actor":actor,"reason":reason,
            "packet":packet,"packet_sha256":digest(canonical(packet))}

def verify(auth,contribution,review):
    require(set(auth)=={"format","decision","actor","reason","packet","packet_sha256"} and auth["format"]==1 and auth["decision"]=="authorize-integration","invalid authorization")
    require(isinstance(auth["actor"],str) and auth["actor"].strip() and isinstance(auth["reason"],str) and auth["reason"].strip(),"authorizer and rationale required")
    p=auth["packet"]
    require(p==packet(contribution,review,p["git_head"]),"authorization does not match exact submission or fresh review")
    require(auth["packet_sha256"]==digest(canonical(p)),"authorization packet digest differs")
    return p
