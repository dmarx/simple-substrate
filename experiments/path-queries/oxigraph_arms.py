# experiments/path-queries/oxigraph_arms.py
"""Arms A0, A1 and A2: one Oxigraph store, three ways to hold a relation (WS-022).

- A0: today's shape. A relation is an Assertion entity (`ss:source`,
  `ss:predicate`, `ss:target`); retirement retypes it `RetiredAssertion`. A
  property path cannot test `ss:predicate` or the type at each step, so a
  walk is one SPARQL fetch of the live edges and a closure in Python.
- A1: A0 plus a derived graph holding one direct triple per relation some
  live assertion holds (candidate remedy 1). Walks are property paths over it.
- A2: RDF 1.2. The relation is an asserted triple while some live assertion
  holds it; every assertion is a reifier (`rdf:reifies <<( s p o )>>`), its
  URN unchanged, so retirement removes the triple and keeps the reifier.

`argument` needs `argued_from`, which tests the ARG between two steps; no
property path can. A1 and A2 materialise it as derived triples (remedy 3),
in the derived graph, which a walk reads with the default graph as union.
"""
from uuid import NAMESPACE_URL, uuid5

from pyoxigraph import Literal, NamedNode, Quad, Store, Triple

import oracle
from corpus import LINES, RELIANCE, SUPERSESSION

NS = "urn:simple-substrate:v3:"
REL = NS + "relation/"
TYPE = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
REIFIES = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#reifies")
DERIVED = NamedNode(NS + "derived")
PREFIX = f"PREFIX ss: <{NS}> PREFIX rel: <{REL}>\n"


def term(name):
    return NamedNode(NS + name)


def entity(key):
    return term("entity/" + str(uuid5(NAMESPACE_URL, "path-queries/" + key)))


def rel(field):
    return NamedNode(REL + field)


def path(fields):
    return "|".join(f"rel:{f}" for f in fields)


class Arm:
    name = ""

    def __init__(self, corpus):
        self.corpus = corpus
        self.store = Store()
        quads = []
        for code, (scheme, status) in corpus.docs.items():
            e = entity(code)
            quads += [Quad(e, term("code"), Literal(code)), Quad(e, term("scheme"), Literal(scheme)),
                      Quad(e, term("status"), Literal(status))]
        quads += self.relations()
        self.store.bulk_extend(quads)
        self.derive()

    def derive(self):
        pass

    def relations(self):
        raise NotImplementedError

    def held_triples(self):
        return {(s, f, t) for _, s, f, t, live in self.corpus.assertions if live}

    def rows(self, text, union=False):
        return [tuple(v.value for v in r) for r in self.store.query(PREFIX + text, use_default_graph_as_union=union)]


class A0(Arm):
    name = "A0-assertion-entities"

    def relations(self):
        out = []
        for ident, s, f, t, live in self.corpus.assertions:
            a = entity("assertion/" + ident)
            out += [Quad(a, TYPE, term("Assertion" if live else "RetiredAssertion")),
                    Quad(a, term("source"), entity(s)), Quad(a, term("predicate"), rel(f)),
                    Quad(a, term("target"), entity(t))]
        return out

    def edges(self, fields):
        values = " ".join(f"rel:{f}" for f in fields)
        return set(self.rows(f"""SELECT ?s ?t WHERE {{ VALUES ?p {{ {values} }}
            ?a a ss:Assertion ; ss:predicate ?p ; ss:source ?x ; ss:target ?y .
            ?x ss:code ?s . ?y ss:code ?t }}"""))

    def argument_steps(self):
        rests = self.rows("""SELECT ?c ?p WHERE {
            ?a a ss:Assertion ; ss:predicate rel:rests_on ; ss:source ?x ; ss:target ?y .
            ?x ss:scheme "CLAIM" ; ss:code ?c . ?y ss:scheme "CLAIM" ; ss:code ?p }""")
        argued = self.rows("""SELECT ?c ?p WHERE {
            ?k a ss:Assertion ; ss:predicate rel:concludes ; ss:source ?g ; ss:target ?x .
            ?r a ss:Assertion ; ss:predicate rel:rests_on ; ss:source ?g ; ss:target ?y .
            ?g ss:scheme "ARG" ; ss:status ?st . FILTER(?st != "Rejected")
            ?x ss:scheme "CLAIM" ; ss:code ?c . ?y ss:scheme "CLAIM" ; ss:code ?p }""")
        return set(rests) | set(argued)

    def run(self, feature):
        if feature == "F1-supersession":
            return oracle.closure(self.edges(SUPERSESSION))
        if feature == "F2-reliance":
            counts = {}
            for a, b in oracle.closure({(a, b) for a, b in self.edges(RELIANCE) if a != b}):
                if a != b:
                    counts.setdefault(b, set()).add(a)
            return {b: len(v) for b, v in counts.items()}
        if feature == "F3-lines":
            return oracle.closure(self.edges(LINES))
        if feature == "F4-argument":
            return oracle.closure(self.argument_steps())
        raise KeyError(feature)


class Direct(Arm):
    """A walk as one SPARQL property path over direct triples (A1, A2).

    `anchored` binds the walk's start to the distinct nodes with an edge
    to follow (`{ SELECT DISTINCT ?x { ?x p ?a } } ?x p+ ?y`). Unanchored,
    Oxigraph 0.5.14 appears to start an unbound `?x p+ ?y` from every node
    in the graph: an order of magnitude slower for a sparse relation. A
    plain one-hop anchor (`?x p ?a . ?x p+ ?y`) repeats the walk once per
    out-edge and was about 3x slower than unanchored for reliance at 10x.
    Every shape gives the same answer.
    """
    union = False
    anchored = True

    def path_from(self, start, fields, end):
        step = f"({path(fields)})"
        hop = f"{{ SELECT DISTINCT {start} {{ {start} {step} ?anchor }} }} " if self.anchored else ""
        return f"{hop}{start} {step}+ {end}"

    def derive(self):
        """The `argued_from` rule, run in the store over the relations it holds."""
        self.store.update(PREFIX + f"""INSERT {{ GRAPH ss:derived {{ ?x rel:argued_from ?y }} }} WHERE {{
            {self.walk("?g rel:concludes ?x . ?g rel:rests_on ?y")}
            ?g ss:scheme "ARG" ; ss:status ?st . FILTER(?st != "Rejected")
            ?x ss:scheme "CLAIM" . ?y ss:scheme "CLAIM" }}""")

    def pairs(self, fields, where=""):
        return set(self.rows(f"""SELECT DISTINCT ?s ?t WHERE {{ {self.walk(self.path_from("?x", fields, "?y"))}
            {where} ?x ss:code ?s . ?y ss:code ?t }}""", union=self.union))

    def run(self, feature):
        if feature == "F1-supersession":
            return self.pairs(SUPERSESSION)
        if feature == "F2-reliance":
            rows = self.rows(f"""SELECT ?code (COUNT(DISTINCT ?x) AS ?n) WHERE {{
                {self.walk(self.path_from("?x", RELIANCE, "?y"))} FILTER(?x != ?y) ?y ss:code ?code }}
                GROUP BY ?code""", union=self.union)
            return {code: int(n) for code, n in rows}
        if feature == "F3-lines":
            return self.pairs(LINES)
        if feature == "F4-argument":
            return set(self.rows(f"""SELECT DISTINCT ?s ?t WHERE {{ ?x ss:scheme "CLAIM" .
                {self.path_from("?x", ("rests_on", "argued_from"), "?y")} . ?y ss:scheme "CLAIM" .
                ?x ss:code ?s . ?y ss:code ?t }}""", union=True))
        raise KeyError(feature)


class A1(Direct, A0):
    name = "A1-derived-direct-graph"

    def relations(self):
        direct = [Quad(entity(s), rel(f), entity(t), DERIVED) for s, f, t in self.held_triples()]
        return A0.relations(self) + direct

    def walk(self, pattern):
        return f"GRAPH ss:derived {{ {pattern} }}"


class A2(Direct):
    name = "A2-rdf12-reifiers"

    def relations(self):
        out = [Quad(entity(s), rel(f), entity(t)) for s, f, t in self.held_triples()]
        for ident, s, f, t, live in self.corpus.assertions:
            a = entity("assertion/" + ident)
            out += [Quad(a, REIFIES, Triple(entity(s), rel(f), entity(t))),
                    Quad(a, TYPE, term("Assertion" if live else "RetiredAssertion"))]
        return out

    def walk(self, pattern):
        return pattern + " ."


class A1Unanchored(A1):
    name = "A1-derived-direct-graph-unanchored"
    anchored = False


class A2Unanchored(A2):
    name = "A2-rdf12-reifiers-unanchored"
    anchored = False


ARMS = (A0, A1, A1Unanchored, A2, A2Unanchored)
