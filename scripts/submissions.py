# scripts/submissions.py
"""Rules for submitted contributions: one file per contribution, keyed by its UUID.

`project-record/submitted/<uuid>.json` holds one contribution as drafted.
Any number may be open at once. These rules need no binding: they decide
which submissions a PR adds, changes or withdraws, and whether an
integration PR is shaped correctly. Review and apply live in
publish_record.py.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from uuid import UUID

SUBMITTED="submitted"
LEGACY_PENDING="pending"


class SubmissionError(ValueError):
    """A submission file or PR shape that the publication rules reject."""


def submission_id(name:str,data:bytes)->str:
    """The contribution id a submission file carries; it must match the file name."""
    if not name.endswith(".json"):raise SubmissionError(f"{SUBMITTED}/{name}: not a .json file")
    stem=name.removesuffix(".json")
    try:canonical=str(UUID(stem))
    except ValueError:raise SubmissionError(f"{SUBMITTED}/{name}: file name is not a UUID") from None
    if canonical!=stem:raise SubmissionError(f"{SUBMITTED}/{name}: file name must be the canonical lowercase UUID")
    try:c=json.loads(data)
    except json.JSONDecodeError as e:raise SubmissionError(f"{SUBMITTED}/{name}: not JSON ({e})") from None
    if not isinstance(c,dict) or c.get("id")!=stem:
        raise SubmissionError(f"{SUBMITTED}/{name}: contribution id does not match the file name")
    return stem


def load(record:Path)->dict[str,bytes]:
    """Submission bytes by contribution id. A leftover pending/ directory is an error."""
    if (record/LEGACY_PENDING).exists():
        raise SubmissionError("pending/ is no longer read; submit as submitted/<contribution id>.json")
    root=record/SUBMITTED
    if not root.exists():return {}
    out={}
    for p in sorted(root.iterdir()):
        if not p.is_file():raise SubmissionError(f"{SUBMITTED}/{p.name}: unexpected directory")
        data=p.read_bytes()
        out[submission_id(p.name,data)]=data
    return out


@dataclass
class Changes:
    """How a PR's submissions differ from its target's."""
    added:list[str]=field(default_factory=list)
    changed:list[str]=field(default_factory=list)
    withdrawn:list[str]=field(default_factory=list)
    unchanged:list[str]=field(default_factory=list)

    @property
    def touched(self)->list[str]:
        return sorted(self.added+self.changed)


def compare(base:dict[str,bytes],head:dict[str,bytes])->Changes:
    c=Changes()
    for id in sorted(set(base)|set(head)):
        if id not in base:c.added.append(id)
        elif id not in head:c.withdrawn.append(id)
        elif base[id]!=head[id]:c.changed.append(id)
        else:c.unchanged.append(id)
    return c


def check_integration(id:str,changes:Changes,base:dict[str,bytes],archived:bytes)->None:
    """An integration PR integrates one contribution and nothing else.

    If the contribution was submitted on the target, its submission must be
    removed and the archived bytes must be exactly what was submitted.
    """
    if changes.touched:
        raise SubmissionError("an integration PR cannot also add or change submissions: "+", ".join(changes.touched))
    others=[w for w in changes.withdrawn if w!=id]
    if others:raise SubmissionError("an integration PR cannot withdraw other submissions: "+", ".join(others))
    if id in base:
        if id not in changes.withdrawn:raise SubmissionError(f"integrated contribution {id} is still in {SUBMITTED}/")
        if base[id]!=archived:raise SubmissionError(f"archived contribution {id} differs from its submission")

def validate_dependencies(submissions:dict[str,bytes])->None:
    """Reject cycles among present intents, allow missing dependencies."""
    edges={}
    for id,data in submissions.items():
        c=json.loads(data)
        if c.get("format")==3:
            from luria_sdk.concurrent import validate
            validate(c)
            edges[id]=c["depends_on"]
        elif c.get("format")==1 and "depends_on" in c:
            from luria_sdk.transport import validate_amendment_dependencies
            edges[id]=validate_amendment_dependencies(c)
        else:edges[id]=[]
    visited=set();active=set()
    def visit(id):
        if id in active:raise SubmissionError("contribution dependency cycle: "+id)
        if id in visited:return
        active.add(id)
        for d in edges.get(id,[]):visit(d)
        active.remove(id);visited.add(id)
    for id in edges:visit(id)


def dependency_order(raw,id):
    """Present dependency closure in deterministic predecessor-first order.

    Missing external dependencies remain subject to native commit checks.
    Call after validate_dependencies; no inferred edges or implicit authority.
    """
    seen=set();order=[]
    def visit(member):
        if member in seen or member not in raw:return
        seen.add(member)
        for dep in json.loads(raw[member]).get("depends_on",[]):visit(dep)
        order.append(member)
    visit(id)
    return order
