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

from pyoxigraph import Literal, NamedNode, Quad, RdfFormat, Store, Triple

import oracle
from corpus import LINES, RELIANCE, SUPERSESSION

NS = "urn:simple-substrate:v3:"
REL = NS + "relation/"
TYPE = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
REIFIES = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#reifies")
DERIVED = NamedNode(NS + "derived")
PREFIX = f"PREFIX ss: <{NS}> PREFIX rel: <{REL}> PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>\n"


def term(name):
    return NamedNode(NS + name)


def entity(key):
    return term("entity/" + str(uuid5(NAMESPACE_URL, "path-queries/" + key)))


def rel(field):
    return NamedNode(REL + field)


def path(fields):
    return "|".join(f"rel:{f}" for f in fields)


class Arm:
    """Reads (`run`) and checked writes (`connect`, `retire`, `set_status`).

    A write is one SPARQL update sent with the arm's supersession-cycle
    check through the forked binding's `checked_update`, so derived or
    asserted triples are maintained inside the checked transaction. A0 has
    no such check: no SPARQL query over assertion entities can find a
    cycle of unbounded length, so its writes are unchecked updates.
    """
    name = ""
    check = None
    # Scoped variants keep the check text fixed but scope it to the write: each update
    # first clears `ss:pending`, a supersession write records its new edge there, and
    # `scoped_check` walks only from those edges (the SDK's provisional delta graph
    # can play this role in a native record).
    scoped = False
    scoped_check = None

    def __init__(self, corpus):
        self.corpus = corpus
        self.edge = {i: (s, f, t) for i, s, f, t, _ in corpus.assertions}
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

    def write(self, update, pending=""):
        if self.check is None:
            self.store.update(PREFIX + update)
            return True
        check = self.check
        if self.scoped:
            update = "CLEAR SILENT GRAPH ss:pending ; " + update
            if pending:
                update += f" ; INSERT DATA {{ GRAPH ss:pending {{ {pending} }} }}"
            check = self.scoped_check
        accepted, _ = self.store.checked_update(PREFIX + update, [(PREFIX + check, "false")])
        return accepted

    def connect(self, ident, s, f, t):
        self.edge[ident] = (s, f, t)
        pending = f"{entity(s)} {rel(f)} {entity(t)}" if f in SUPERSESSION else ""
        return self.write(self.connect_update(ident, s, f, t) + self.rederive(s, f), pending)

    def retire(self, ident):
        s, f, t = self.edge[ident]
        return self.write(self.retire_update(ident, s, f, t) + self.rederive(s, f, (t,) if f == "concludes" else ()))

    def set_status(self, code, status):
        e = entity(code)
        return self.write(f"DELETE {{ {e} ss:status ?o }} INSERT {{ {e} ss:status {Literal(status)} }} "
                          f"WHERE {{ {e} ss:status ?o }}" + self.rederive(code, "concludes"))

    def rederive(self, source, field, retired=()):
        return ""

    def unless_held(self, graph, s, f, t, holder):
        """Delete the direct triple unless a live assertion (`holder`, binding ?b) still holds it.

        Shape matters (10x, per retire): `FILTER NOT EXISTS` took about 57 ms even
        with every term constant; `OPTIONAL` plus `!BOUND` takes under 1 ms. `MINUS`
        is as fast but wrong here: with no variable shared, it removes nothing."""
        s, f, t = entity(s), rel(f), entity(t)
        triple = f"GRAPH {graph} {{ {s} {f} {t} }}" if graph else f"{s} {f} {t} ."
        return (f" ; DELETE {{ {triple} }} WHERE {{ {triple} "
                f"OPTIONAL {{ {holder.format(s=s, f=f, t=t)} }} FILTER(!BOUND(?b)) }}")

    def retype(self, ident):
        a = entity("assertion/" + ident)
        return f"DELETE {{ {a} a ss:Assertion }} INSERT {{ {a} a ss:RetiredAssertion }} WHERE {{ {a} a ss:Assertion }}"

    def canonical(self, derived=True):
        """Sorted N-Quads: the input a digest of this arm would hash."""
        text = self.store.dump(format=RdfFormat.N_QUADS).decode("utf-8")
        lines = [ln for ln in text.splitlines() if derived or not ln.endswith(f"{DERIVED} .")]
        return "\n".join(sorted(lines)) + "\n"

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

    def connect_update(self, ident, s, f, t):
        a = entity("assertion/" + ident)
        return (f"INSERT DATA {{ {a} a ss:Assertion ; ss:source {entity(s)} ; ss:predicate {rel(f)} ; "
                f"ss:target {entity(t)} }}")

    def retire_update(self, ident, s, f, t):
        return self.retype(ident)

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
    # A pattern binding ?c to every CLAIM the ARG `{g}` concludes, or concluded through
    # an assertion this write retires (`{retired}`).
    affected = ""

    def rederive(self, source, field, retired=()):
        """Re-run `argued_from` for the claims an ARG concludes, when its edges or status change."""
        if self.corpus.scheme(source) != "ARG" or field not in ("concludes", "rests_on"):
            return ""
        aff = self.affected.format(g=entity(source), retired=" ".join(str(entity(c)) for c in retired))
        return f""" ;
            DELETE {{ GRAPH ss:derived {{ ?c rel:argued_from ?p }} }} WHERE {{ {aff} GRAPH ss:derived {{ ?c rel:argued_from ?p }} }} ;
            INSERT {{ GRAPH ss:derived {{ ?c rel:argued_from ?p }} }} WHERE {{ {aff}
                {self.walk("?h rel:concludes ?c . ?h rel:rests_on ?p")}
                ?h ss:scheme "ARG" ; ss:status ?st . FILTER(?st != "Rejected")
                ?c ss:scheme "CLAIM" . ?p ss:scheme "CLAIM" }}"""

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
    check = ("ASK { GRAPH ss:derived { { SELECT DISTINCT ?x { ?x rel:superseded_by ?a } } "
             "?x rel:superseded_by+ ?x } }")
    affected = "?k ss:source {g} ; ss:predicate rel:concludes ; ss:target ?c ."
    scoped_check = "ASK { GRAPH ss:pending { ?s rel:superseded_by ?t } GRAPH ss:derived { ?t rel:superseded_by* ?s } }"

    def connect_update(self, ident, s, f, t):
        return (A0.connect_update(self, ident, s, f, t) +
                f" ; INSERT DATA {{ GRAPH ss:derived {{ {entity(s)} {rel(f)} {entity(t)} }} }}")

    def retire_update(self, ident, s, f, t):
        return self.retype(ident) + self.unless_held(
            "ss:derived", s, f, t, "?b ss:source {s} ; ss:predicate {f} ; ss:target {t} ; a ss:Assertion")

    def relations(self):
        direct = [Quad(entity(s), rel(f), entity(t), DERIVED) for s, f, t in self.held_triples()]
        return A0.relations(self) + direct

    def walk(self, pattern):
        return f"GRAPH ss:derived {{ {pattern} }}"


class A2(Direct):
    name = "A2-rdf12-reifiers"
    check = "ASK { { SELECT DISTINCT ?x { ?x rel:superseded_by ?a } } ?x rel:superseded_by+ ?x }"
    # Not `?k rdf:reifies <<( {g} rel:concludes ?c )>>`: a variable inside a triple term
    # is unindexed here (191 ms against 0.26 ms for the asserted triple, at 10x).
    affected = "{{ {g} rel:concludes ?c }} UNION {{ VALUES ?c {{ {retired} }} }}"
    scoped_check = "ASK { GRAPH ss:pending { ?s rel:superseded_by ?t } ?t rel:superseded_by* ?s }"

    def connect_update(self, ident, s, f, t):
        a, s, f, t = entity("assertion/" + ident), entity(s), rel(f), entity(t)
        return f"INSERT DATA {{ {s} {f} {t} . {a} rdf:reifies <<( {s} {f} {t} )>> ; a ss:Assertion }}"

    def retire_update(self, ident, s, f, t):
        return self.retype(ident) + self.unless_held(
            "", s, f, t, "?b rdf:reifies <<( {s} {f} {t} )>> ; a ss:Assertion")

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


class A1Scoped(A1):
    name = "A1-derived-direct-graph-scoped-check"
    scoped = True


class A2Scoped(A2):
    name = "A2-rdf12-reifiers-scoped-check"
    scoped = True


ARMS = (A0, A1, A1Unanchored, A2, A2Unanchored)
SCOPED = (A1Scoped, A2Scoped)  # writes only: reads are A1's and A2's
