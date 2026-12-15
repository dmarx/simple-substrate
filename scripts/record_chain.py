# scripts/record_chain.py
"""Pure rules for a published project record: no binding, no subprocesses.

A record directory holds a fixed genesis snapshot, archived contributions
(each with a receipt naming its base and result descriptors) and the current
baseline. The archived receipts must form one unbroken chain from genesis to
the current baseline. The chain is derived from the files alone; Git branch
layout and merge order play no part.
"""
import json
from pathlib import Path

PREFIX="PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "
EX="urn:luria:surface:v1:"
INDEX_QUERY=(PREFIX+"SELECT ?id ?code ?scheme ?status ?title WHERE { ?id sf:scheme ?scheme ; <"
             +EX+"field/code> ?code ; <"+EX+"field/status> ?status ; sf:title ?title } ORDER BY ?code")
CONTEXT_VIEWS=("governing","observations","proposals")
ARCHIVE_FILES=("contribution.json","review.json","receipt.json")


class ChainError(ValueError):
    """The archived contributions do not form one chain from genesis to head."""


def read(path:Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dumps(value)->str:
    return json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n"


def order_chain(genesis:dict,receipts:dict[str,dict])->tuple[list[str],list[dict]]:
    """Order archived receipts from genesis. Returns (names, states).

    states[0] is genesis and states[i+1] is the result of names[i]. Two
    receipts on one base (a fork), a receipt that is not reachable from
    genesis, or a generation that does not advance by one is an error.
    """
    by_base={}
    for name,r in receipts.items():
        key=r["base"]["sha256"]
        if key in by_base:
            raise ChainError(f"fork: {by_base[key]} and {name} both apply to generation {r['base']['generation']}")
        by_base[key]=name
    names,states=[],[genesis]
    current=genesis
    while current["sha256"] in by_base:
        name=by_base.pop(current["sha256"])
        r=receipts[name]
        if r["base"]!=current:raise ChainError(f"{name}: base descriptor differs from chain state")
        if r["result"]["generation"]!=current["generation"]+1:
            raise ChainError(f"{name}: result generation {r['result']['generation']} does not follow {current['generation']}")
        names.append(name);states.append(r["result"]);current=r["result"]
    if by_base:
        raise ChainError("not reachable from genesis: "+", ".join(sorted(by_base.values())))
    return names,states


def check_archive(name:str,contribution:dict,review:dict,receipt:dict)->None:
    """One archived contribution must agree with itself about its base."""
    base=receipt["base"]
    if contribution["base"]!=base or review["base"]!=base:
        raise ChainError(f"{name}: contribution, review and receipt name different bases")
    if not review["eligible"]:raise ChainError(f"{name}: archived review is not eligible")
    if receipt["native_receipt"]["commit"]!=contribution["id"]:
        raise ChainError(f"{name}: receipt commit is not the contribution id")


def target_on_chain(states:list[dict],target:dict|None)->None:
    """The baseline a PR targets must be a state of the PR's own chain.

    None means the target has no published record yet (bootstrap).
    """
    if target is not None and target not in states:
        raise ChainError(f"target baseline generation {target['generation']} is not on this record's chain; "
                         "merge the target branch and re-review")


def identities(rows:list[dict])->dict[str,str]:
    """Index identities are derived from the index rows, never stored apart."""
    out={}
    for row in rows:
        code=row["code"].strip('"')
        out[code]=row["id"].strip("<>").rsplit("/",1)[1]
    return out


def index_document(base:dict,rows:list[dict],capture:dict)->dict:
    return {"base":base,"entries":rows,"identities":identities(rows),"governing_capture":capture}


def context_document(generation:int,sections:list[str])->str:
    return ("# Project context\n\nGeneration "+str(generation)+". Proposed entries are not governing "
            "instructions. This publication becomes authoritative only upon reviewed integration.\n\n"
            +"\n".join(sections))


def archive_name(contribution:dict)->str:
    """Directory name for an archived contribution: its code if any, else its id."""
    action=contribution.get("action") or {}
    code=(action.get("inputs") or {}).get("code")
    return code if isinstance(code,str) and code.strip() else contribution["id"]
