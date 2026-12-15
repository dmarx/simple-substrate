"""Native query-time held relation projection, not authored assertions.

Supports the legacy relation rule over explicit local native reference
occurrences. Catalog declarations are trusted and predicates are encoded.
Sourced vocabulary/effective reference computations are not handled.
"""
from pyoxigraph import Literal, NamedNode
from luria_sdk.runtime import PREFIX, predicate

def term(s):return str(Literal(s))
def iri(f):return str(NamedNode(predicate(f)))

def declared(catalog,source,f,target):
    spec=catalog["schemes"][source]["fields"].get(f,{})
    return spec.get("kind")=="reference" and target in spec["targets"]

def rows(catalog):
    direct=set();reverse=set()
    for source,scheme in catalog["schemes"].items():
        for f,spec in scheme["fields"].items():
            if spec["kind"]!="reference":continue
            for target in spec["targets"]:
                if target not in catalog["schemes"]:continue
                direct.add((source,f,target))
                back=spec.get("converse")
                if back and declared(catalog,target,back,source):
                    reverse.add((source,f,target,back))
    return sorted(direct),sorted(reverse)

def reference_held_query(catalog):
    """Return source, predicate, target, authored witness, orientation.

    Rows preserve distinct supports. DISTINCT projection of s,p,t is the
    held set. No assertion UUID is allocated for a computed relation.
    """
    direct,reverse=rows(catalog)
    d=" ".join(f"({term(s)} {iri(f)} {term(t)})" for s,f,t in direct)
    b=" ".join(f"({term(s)} {iri(f)} {term(t)} {iri(back)})" for s,f,t,back in reverse)
    return PREFIX+"""SELECT DISTINCT ?s ?p ?t ?a ?orientation WHERE {
      ?s sf:scheme ?sscheme . ?t sf:scheme ?tscheme .
      { VALUES (?sscheme ?p ?tscheme) { """+d+""" }
        ?a a ss:Assertion ; ss:source ?s ; ss:predicate ?p ; ss:target ?t .
        BIND("written" AS ?orientation)
      } UNION {
        VALUES (?sscheme ?p ?tscheme ?back) { """+b+""" }
        ?a a ss:Assertion ; ss:source ?t ; ss:predicate ?back ; ss:target ?s .
        BIND("converse" AS ?orientation)
      }
    }"""

def held_query(catalog):
    """Assertion-first join: deduplicate typed live edges before mapping.

    Orient the small declaration table relative to the written assertion,
    then project the requested direction. The subquery bounds its input
    by actual assertion occurrences rather than all pairs of scheme members.
    Same standard SPARQL result, no persisted derived triples.
    """
    direct,reverse=rows(catalog)
    mappings={(s,f,t,f,"written") for s,f,t in direct}
    mappings.update((t,back,s,f,"converse") for s,f,t,back in reverse)
    values=" ".join(f"({term(s)} {iri(w)} {term(t)} {iri(p)} {term(o)})"
                    for s,w,t,p,o in sorted(mappings))
    return PREFIX+"""SELECT DISTINCT
      (IF(?orientation = "written", ?x, ?y) AS ?s) ?p
      (IF(?orientation = "written", ?y, ?x) AS ?t) ?a ?orientation
      WHERE {
        { SELECT DISTINCT ?a ?x ?written ?y ?xs ?ys WHERE {
            ?a a ss:Assertion ; ss:source ?x ; ss:predicate ?written ; ss:target ?y .
            ?x sf:scheme ?xs . ?y sf:scheme ?ys .
        } }
        VALUES (?xs ?written ?ys ?p ?orientation) { """+values+""" }
      }"""

def hop(catalog,i,s,source,f,t,target):
    """Fixed typed hop. Caller binds endpoint scheme constraints."""
    if not declared(catalog,source,f,target):raise ValueError("undeclared pattern hop")
    spec=catalog["schemes"][source]["fields"][f]
    a=f"?a{i}"
    direct=f"{a} a ss:Assertion ; ss:source ?{s} ; ss:predicate {iri(f)} ; ss:target ?{t} ."
    back=spec.get("converse")
    if back and declared(catalog,target,back,source):
        reverse=f"{a} a ss:Assertion ; ss:source ?{t} ; ss:predicate {iri(back)} ; ss:target ?{s} ."
        return "{ { "+direct+" } UNION { "+reverse+" } } "
    return direct+" "
