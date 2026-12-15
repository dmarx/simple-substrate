"""Pinned Nucleation pattern subset on native held semantics.

The source guards are inherited from the earlier pilot, now translated
against the actual configurable profile and authored relation witnesses.
No general Cypher compiler or legacy dependency in the query executor.
"""
from collections import Counter,defaultdict
from time import perf_counter
from urllib.parse import unquote
from luria_sdk.runtime import PREFIX,EX,uid
from held import held_query,hop,rows

SPECS={
"current_account_on_superseded_claim":("SYNTHESIS","Current","integrates","CLAIM","Superseded",False),
"current_account_on_superseded_account":("SYNTHESIS","Current","integrates","SYNTHESIS","Superseded",False),
"inverted_premise":("CLAIM","Active","rests_on","CLAIM","Proposed",False),
"inverted_ground":("CLAIM","Active","grounds","THEORY","Proposed",False),
"answered_but_open":("CLAIM","Active","answers","QUESTION","Open",True),
"answered_but_open_reading":("THEORY","Active","answers","QUESTION","Open",True),
"read_but_unreached":("NOTE","Read","paper","LIT","Unavailable",False),
"read_but_unfetched":("NOTE","Read","paper","LIT","Unfetched",False),
"read_but_unreviewed":("NOTE","Read","paper","LIT","Deferred",False),
}
DERIVED={
"supersedes_claim":("(c:CLAIM)-[:supersedes]->(p:CLAIM)",("c","p"),(("c","CLAIM"),("p","CLAIM")),(("c","supersedes","p"),),""),
"argued_from":("(c:CLAIM)<-[:concludes]-(g:ARG)-[:rests_on]->(p:CLAIM) WHERE NOT (g {status: 'Rejected'})",("c","g","p"),(("c","CLAIM"),("g","ARG"),("p","CLAIM")),(("g","concludes","c"),("g","rests_on","p")),'FILTER NOT EXISTS { ?g <urn:luria:surface:v1:field/status> "Rejected" }'),
"argued_for":("(c:CLAIM)<-[:concludes]-(g:ARG)",("c","g"),(("c","CLAIM"),("g","ARG")),(("g","concludes","c"),),""),
"argued_for_undercut":("(c:CLAIM)<-[:concludes]-(g:ARG)<-[:undercuts]-(u:CLAIM)",("c","g","u"),(("c","CLAIM"),("g","ARG"),("u","CLAIM")),(("g","concludes","c"),("u","undercuts","g")),""),
}


def queries(cfg,catalog):
    result={}
    def edge(i,s,f,t,types):return hop(catalog,i,s,types[s],f,t,types[t])
    def query(variables,body):
        return PREFIX+"SELECT DISTINCT "+" ".join("?"+v for v in variables)+" WHERE { "+body+" }"
    for name,(a,sa,f,b,sb,rev) in SPECS.items():
        # The exact original variable names are immaterial to witness order;
        # assert parsed source text against known literal rule below.
        variables=("t","s") if rev else ("s","t")
        result[name]=(variables,query(variables,f'?s sf:scheme "{a}" ; <urn:luria:surface:v1:field/status> "{sa}" . ?t sf:scheme "{b}" ; <urn:luria:surface:v1:field/status> "{sb}" . '+edge(0,"s",f,"t",{"s":a,"t":b})))
    guards={
        "current_account_on_superseded_claim":"(s:SYNTHESIS {status: 'Current'})-[:integrates]->(c:CLAIM {status: 'Superseded'})",
        "current_account_on_superseded_account":"(s:SYNTHESIS {status: 'Current'})-[:integrates]->(p:SYNTHESIS {status: 'Superseded'})",
        "inverted_premise":"(c:CLAIM {status: 'Active'})-[:rests_on]->(p:CLAIM {status: 'Proposed'})",
        "inverted_ground":"(c:CLAIM {status: 'Active'})-[:grounds]->(t:THEORY {status: 'Proposed'})",
        "answered_but_open":"(q:QUESTION {status: 'Open'})<-[:answers]-(c:CLAIM {status: 'Active'})",
        "answered_but_open_reading":"(q:QUESTION {status: 'Open'})<-[:answers]-(t:THEORY {status: 'Active'})",
        "read_but_unreached":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unavailable'})",
        "read_but_unfetched":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Unfetched'})",
        "read_but_unreviewed":"(n:NOTE {status: 'Read'})-[:paper]->(l:LIT {status: 'Deferred'})",
    }
    for name,(source,variables,types,edges,extra) in DERIVED.items():
        guards[name]=source
        body=" ".join(f'?{v} sf:scheme "{s}" .' for v,s in types)+" "+" ".join(edge(i,*e,dict(types)) for i,e in enumerate(edges))+extra
        result[name]=(variables,query(variables,body))
    assert set(cfg.patterns)==set(guards),"pattern inventory changed"
    for name,source in guards.items():
        assert " ".join(cfg.patterns[name].match.split())==" ".join(source.split()),name
    return result



def support_set(supports):
    return {(s,f,t,w["assertion"],w["orientation"])
            for (s,f,t),ws in supports.items() for w in ws}

def expected_supports(catalog,docs,edges):
    # Independently enumerate declared supports from the source occurrence
    # inventory (not from the native held query or legacy held output).
    result=set()
    for a in edges:
        s,f,t=a["source"],a["field"],a["target"]
        ss,ts=docs[s]["scheme"],docs[t]["scheme"]
        spec=catalog["schemes"][ss]["fields"][f]
        if spec["kind"]!="reference" or ts not in spec["targets"]:continue
        result.add((s,f,t,a["id"],"written"))
        for back,b in catalog["schemes"][ts]["fields"].items():
            if b["kind"]=="reference" and ss in b["targets"] and b.get("converse")==f:
                result.add((t,back,s,a["id"],"converse"))
    return result

def evaluate(r,catalog,code_by_id,compiled):
    start=perf_counter()
    supports=defaultdict(list)
    for row in r.query(held_query(catalog)):
        key=(code_by_id[str(uid(row["s"]))],unquote(row["p"].value.removeprefix(EX+"relation/")),code_by_id[str(uid(row["t"]))])
        supports[key].append({"assertion":str(uid(row["a"])),"orientation":row["orientation"].value})
    relation_s=perf_counter()-start
    start=perf_counter()
    matches={};pattern_seconds={}
    for n,(variables,q) in compiled.items():
        tick=perf_counter()
        matches[n]={tuple(code_by_id[str(uid(row[v]))] for v in variables) for row in r.query(q)}
        pattern_seconds[n]=perf_counter()-tick
    return supports,matches,{"held_query":relation_s,"patterns":perf_counter()-start,"per_pattern":pattern_seconds}

def oracle(cfg,found,compiled):
    from luria import logic,pattern_rules
    d=logic.derive("relations",found=found,extra=pattern_rules.program({n:cfg.patterns[n].parsed for n in compiled},nodes=True))
    grouped=defaultdict(dict)
    for name,key,i,code in d.get("pattern_node",()):grouped[name,key][i]=code
    matches={n:set() for n in compiled}
    for (n,_),nodes in grouped.items():
        assert set(nodes)==set(range(len(compiled[n][0])))
        matches[n].add(tuple(nodes[i] for i in range(len(nodes))))
    return {(s,f,t) for _,f,s,t in d.get("held",())},matches

def compare(supports,actual,expected_held,expected_patterns,timings):
    actual_held=set(supports)
    diffs={n:{"missing":sorted(expected_patterns[n]-actual[n]),"extra":sorted(actual[n]-expected_patterns[n])} for n in actual}
    return {"held":{"native":len(actual_held),"legacy":len(expected_held),"missing":sorted(expected_held-actual_held),"extra":sorted(actual_held-expected_held),
                    "support_counts":dict(Counter(x["orientation"] for ws in supports.values() for x in ws)),
                    "multiple_supports":sum(len(ws)>1 for ws in supports.values())},
            "patterns":{n:{"native":len(actual[n]),"legacy":len(expected_patterns[n]),**diffs[n]} for n in actual},
            "seconds":timings}
