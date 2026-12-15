"""A single Oxigraph authority with staged, atomic graph/material writes.

One owning Store handle; synchronous, serialized access. The private
Oxigraph handle is not a public escape hatch for writes. No full graph
copy, second database, query cache or rule engine.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import json
from threading import RLock, get_ident
from uuid import UUID, uuid4

from pyoxigraph import Store as RDFStore, NamedNode, Literal, Quad, Triple, DefaultGraph, QuerySolutions, QueryBoolean, QueryTriples
from .material import (
    Fragment, FragmentAddress, CompositionAddress, CompositionRevision,
    Interval, Placement, Origin, Selection, Material, SourceSpan, cut,
    SubstrateError, Conflict, Missing, text_value,
)

NS = "urn:simple-substrate:v3:"
TYPE = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
META = NamedNode(NS+"store")
G = DefaultGraph()


def term(name):
    return NamedNode(NS+name)


HISTORY = term("history")
DELTA_PREFIX = NS+"delta/"


def delta_graph(number,kind):
    return term(f"delta/{number}/{kind}")


def commit_iri(number):
    return term(f"commit/{number}")


@dataclass(frozen=True,slots=True)
class Commit:
    generation:int
    id:UUID
    actor:str|None
    message:str|None
    additions:int
    removals:int


@dataclass(frozen=True,slots=True)
class Changes:
    added:frozenset[Triple]
    removed:frozenset[Triple]


def uid(value):
    if not isinstance(value,UUID):
        raise TypeError("expected UUID")
    return value


def entity_iri(id):
    return term("entity/"+str(uid(id)))


def fragment_iri(id):
    return term("fragment/"+str(uid(id)))


def composition_iri(id):
    return term("composition/"+str(uid(id)))


def revision_iri(address):
    return term("composition/"+str(address.composition)+"/revision/"+str(address.revision))


def placement_iri(composition,id):
    return term("composition/"+str(uid(composition))+"/placement/"+str(uid(id)))


def address_iri(address):
    if isinstance(address,FragmentAddress):
        return fragment_iri(address.fragment)
    if isinstance(address,CompositionAddress):
        return revision_iri(address)
    raise TypeError("expected exact material address")


def decode_address(iri):
    parts=iri.value.removeprefix(NS).split("/")
    if len(parts)==2 and parts[0]=="fragment":
        return FragmentAddress(UUID(parts[1]))
    if len(parts)==4 and parts[0]=="composition" and parts[2]=="revision":
        return CompositionAddress(UUID(parts[1]),int(parts[3]))
    raise SubstrateError("invalid stored material address")


def packed(value):
    return Literal(json.dumps(value,ensure_ascii=True,separators=(",",":")))


def iri(value):
    if isinstance(value,str):
        value=NamedNode(value)
    if not isinstance(value,NamedNode):
        raise TypeError("expected named IRI")
    return value


def property_iri(value):
    value=iri(value)
    if value==TYPE or value.value.startswith(NS):
        raise SubstrateError("reserved structural predicate")
    return value


def rdf_value(value):
    if isinstance(value,(NamedNode,Literal)):
        return value
    if type(value) in (str,bool,int,float):
        return Literal(value)
    raise TypeError("expected RDF named node, literal, str, bool, int or float")


@dataclass(frozen=True,slots=True)
class Entity:
    id:UUID


@dataclass(frozen=True,slots=True)
class Assertion(Entity):
    source:UUID
    predicate:NamedNode
    target:UUID
    retired:bool=False


@dataclass(frozen=True,slots=True)
class MaterialReference(Entity):
    owner:UUID
    role:NamedNode
    address:FragmentAddress|CompositionAddress
    intervals:tuple[Interval,...]|None
    retired:bool=False

    @property
    def selection(self):
        return None if self.intervals is None else Selection(self.address,self.intervals)


class Reader:
    """Host resolver and graph read operations. Only valid in its scope."""
    def __init__(self,host):
        self._host=host
        self._active=True
        self._thread=get_ident()

    def _check(self):
        if not self._active:
            raise SubstrateError("scope closed")
        if get_ident()!=self._thread:
            raise SubstrateError("scope belongs to another thread")
        self._host._check()

    def _pairs(self,s):
        self._check()
        return {(q.predicate,q.object) for q in self._host._db.quads_for_pattern(s,None,None,G)}

    def _values(self,s,p):
        return {o for k,o in self._pairs(s) if k==p}

    def _one(self,s,p,*,optional=False):
        values=self._values(s,p)
        if not values and optional:return None
        if len(values)!=1:raise SubstrateError(f"expected exactly one {p} on {s}")
        return next(iter(values))

    def _kind(self,s):
        return self._one(s,TYPE,optional=True)

    @property
    def generation(self):
        return int(self._one(META,term("generation")).value)

    def _commit_number(self,number):
        self._check()
        if type(number) is not int or not 1<=number<=self.generation:
            raise Missing(f"commit unavailable: {number}")

    def commit(self,number):
        """Return the immutable commit descriptor; metadata is asserted, not authenticated."""
        self._commit_number(number)
        s=commit_iri(number)
        pairs=dict((q.predicate,q.object) for q in self._host._db.quads_for_pattern(s,None,None,HISTORY))
        if pairs.get(TYPE)!=term("Commit"):raise SubstrateError("missing commit metadata")
        def optional(key):
            v=pairs.get(term(key))
            return None if v is None else v.value
        return Commit(number,UUID(pairs[term("id")].value),optional("actor"),optional("message"),
                      int(pairs[term("additions")].value),int(pairs[term("removals")].value))

    def find_commit(self,id):
        """Find a committed UUID within this read scope, or return None."""
        self._check()
        nodes={q.subject for q in self._host._db.quads_for_pattern(
            None,term("id"),Literal(str(uid(id))),HISTORY)}
        if not nodes:return None
        if len(nodes)!=1:raise SubstrateError("duplicate commit identity")
        node=next(iter(nodes))
        number=int(node.value.removeprefix(NS+"commit/"))
        return self.commit(number) if number<=self.generation else None

    def changes(self,number):
        """Exact committed domain triples, excluding store metadata and history."""
        commit=self.commit(number)
        def get(kind):
            return frozenset(Triple(q.subject,q.predicate,q.object) for q in
                             self._host._db.quads_for_pattern(None,None,None,delta_graph(number,kind)))
        result=Changes(get("add"),get("remove"))
        if len(result.added)!=commit.additions or len(result.removed)!=commit.removals:
            raise SubstrateError("commit delta count mismatch")
        return result

    def entity(self,id):
        s=entity_iri(id)
        kind=self._kind(s)
        if kind is None:raise Missing(f"unknown entity: {id}")
        def ref(name):
            return UUID(self._one(s,term(name)).value.removeprefix(NS+"entity/"))
        if kind==term("Object"):
            return Entity(id)
        if kind in (term("Assertion"),term("RetiredAssertion")):
            return Assertion(id,ref("source"),self._one(s,term("predicate")),ref("target"),kind==term("RetiredAssertion"))
        if kind in (term("MaterialReference"),term("RetiredMaterialReference")):
            raw=self._one(s,term("intervals"),optional=True)
            intervals=None if raw is None else tuple(Interval(*v) for v in json.loads(raw.value))
            return MaterialReference(id,ref("owner"),self._one(s,term("role")),
                                     decode_address(self._one(s,term("material"))),intervals,kind==term("RetiredMaterialReference"))
        raise SubstrateError("unrecognized entity kind")

    def values(self,id,predicate):
        self.entity(id)
        return frozenset(self._values(entity_iri(id),property_iri(predicate)))

    def fragment(self,id):
        s=fragment_iri(id)
        if self._kind(s)!=term("Fragment"):
            raise Missing(f"fragment unavailable: {id}")
        source=self._one(s,term("sourceLocator"),optional=True)
        return Fragment(id,self._one(s,term("text")).value,
                        tuple(json.loads(self._one(s,term("authors")).value)),
                        None if source is None else source.value)

    def head(self,id):
        s=composition_iri(id)
        n=self._one(s,term("headNumber"),optional=True)
        return None if n is None else int(n.value)

    def _placement(self,composition,id):
        s=placement_iri(composition,id)
        if self._kind(s) is None:return None
        if self._kind(s)!=term("Placement"):raise SubstrateError("invalid placement kind")
        f=UUID(self._one(s,term("fragment")).value.removeprefix(NS+"fragment/"))
        interval=Interval(int(self._one(s,term("start")).value),int(self._one(s,term("end")).value))
        raw=self._one(s,term("origin"),optional=True)
        origin=None
        if raw is not None:
            c,r,p,a,b=json.loads(raw.value)
            origin=Origin(CompositionAddress(UUID(c),r),UUID(p),Interval(a,b))
        return Placement(id,f,interval,origin)

    def composition(self,address):
        s=revision_iri(address)
        if self._kind(s)!=term("Revision"):
            raise Missing(f"revision unavailable: {address}")
        # Ordered occurrence membership is encoded once in the revision.
        # Individual descriptors and fragment text are never duplicated.
        ids=json.loads(self._one(s,term("order")).value)
        placements=tuple(self._placement(address.composition,UUID(id)) for id in ids)
        if any(p is None for p in placements):raise SubstrateError("missing placement descriptor")
        return CompositionRevision(address,placements)

    def current(self,id):
        n=self.head(id)
        if n is None:raise Missing(f"composition unavailable: {id}")
        return self.composition(CompositionAddress(id,n))

    def _target(self,target):
        """Resolve exact target and ordered ranges, distinguishing empty/missing."""
        address=target.target if isinstance(target,Selection) else target
        if isinstance(address,FragmentAddress):
            size=len(self.fragment(address.fragment).text)
            placements=None
        elif isinstance(address,CompositionAddress):
            revision=self.composition(address)
            size=len(revision)
            placements=revision.placements
        else:raise TypeError("expected exact material address or selection")
        ranges=target.intervals if isinstance(target,Selection) else ((Interval(0,size),) if size else ())
        if ranges and ranges[-1].end>size:raise SubstrateError("selection outside target")
        return address,placements,ranges

    def _pieces(self,target):
        address,placements,ranges=self._target(target)
        for interval in ranges:
            if placements is None:
                yield address.fragment,interval,None
            else:
                for p,absolute,leaf in cut(placements,interval.start,interval.end):
                    yield p.fragment,leaf,Origin(address,p.id,absolute)

    def resolve(self,target):
        """Return detached text and exact leaf/occurrence correspondence."""
        chunks=[];spans=[];cache={};offset=0
        for fragment,interval,origin in self._pieces(target):
            if fragment not in cache:cache[fragment]=self.fragment(fragment).text
            text=cache[fragment]
            if interval.end>len(text):raise SubstrateError("placement outside fragment")
            chunks.append(text[interval.start:interval.end])
            spans.append(SourceSpan(Interval(offset,offset+len(interval)),fragment,interval,origin))
            offset+=len(interval)
        return Material("".join(chunks),tuple(spans))

    def material(self,reference):
        ref=self.entity(reference)
        if not isinstance(ref,MaterialReference):raise SubstrateError("not a material reference")
        return self.resolve(ref.address if ref.selection is None else ref.selection)

    def query(self,sparql,**options):
        """Native committed SPARQL; detach all results before releasing lock.

        Trusted local queries only. No sandboxing of SERVICE or custom
        functions. Material and graph structural triples are visible.
        """
        self._check()
        result=self._host._db.query(sparql,**options)
        if isinstance(result,QueryBoolean):return bool(result)
        if isinstance(result,QuerySolutions):
            names=tuple(v.value for v in result.variables)
            return tuple({n:row[n] for n in names} for row in result)
        if isinstance(result,QueryTriples):return tuple(result)
        raise SubstrateError("unsupported query result")


class HistoricalReader(Reader):
    """Subject-local temporal lookup over immutable delta graphs.

    For each requested triple, find the latest event at or before the
    selected generation. No whole-store replay or materialized snapshot.
    """
    def __init__(self,host,at):
        super().__init__(host)
        latest=Reader(host).generation
        if type(at) is not int or not 0<=at<=latest:
            raise Missing(f"generation unavailable: {at}")
        self._at=at

    @property
    def generation(self):
        self._check()
        return self._at

    def _pairs(self,s):
        self._check()
        latest={}
        for q in self._host._db.quads_for_pattern(s,None,None,None):
            g=q.graph_name
            if not isinstance(g,NamedNode) or not g.value.startswith(DELTA_PREFIX):
                continue
            number,kind=g.value[len(DELTA_PREFIX):].split("/")
            number=int(number)
            if number>self._at:continue
            if kind not in ("add","remove"):raise SubstrateError("invalid history graph")
            key=q.predicate,q.object
            if key not in latest or latest[key][0]<number:
                latest[key]=(number,kind)
        return {key for key,(_,kind) in latest.items() if kind=="add"}

    def query(self,*args,**kwargs):
        raise SubstrateError("historical SPARQL is not supported; use historical structured reads")


class CapabilityUnavailable(SubstrateError):
    """The installed Oxigraph binding lacks a requested capability."""


class Rejected(SubstrateError):
    """A checked candidate was discarded. Results describe the candidate."""
    def __init__(self,results):
        super().__init__("candidate check failed; transaction discarded")
        self.results=results


class Transaction(Reader):
    def __init__(self,host,*,actor=None,message=None,expected_generation=None,id=None):
        super().__init__(host)
        self._before={}
        self._after={}
        self._changed_compositions=set()
        self._failed=False
        self._checks=[]
        self._results=None
        self._accepted=None
        if expected_generation is not None and (type(expected_generation) is not int or
                                                expected_generation!=self.generation):
            raise Conflict("stale store generation")
        self.id=uuid4() if id is None else uid(id)
        if actor is not None:text_value(actor)
        if message is not None:text_value(message)
        self._actor=actor
        self._message=message
        if any(host._db.quads_for_pattern(None,term("id"),Literal(str(self.id)),HISTORY)):
            raise Conflict("commit identity already used")

    def _pairs(self,s):
        self._check()
        if s in self._after:return self._after[s]
        return super()._pairs(s)

    def _edit(self,s):
        self._check()
        if s not in self._after:
            old=super()._pairs(s)
            self._before[s]=old
            self._after[s]=set(old)
        return self._after[s]

    def _put(self,s,p,o):
        self._edit(s).add((p,o))

    def _set(self,s,p,values):
        target=self._edit(s)
        target.difference_update({(k,o) for k,o in target if k==p})
        target.update((p,o) for o in values)

    def _new(self,s,kind):
        if self._pairs(s):raise Conflict(f"identity already exists: {s}")
        self._put(s,TYPE,term(kind))

    def query(self,*args,**kwargs):
        raise SubstrateError("interactive candidate SPARQL is not supported; register final-state checks")

    def check(self,query,*,expect=None):
        """Register a native query over the final candidate at scope exit.

        None observes; empty/nonempty checks SELECT or graph results;
        true/false checks ASK. Every query is fully evaluated even on
        rejection. Requires a binding with native checked_update.
        """
        if not callable(getattr(self._host._db,"checked_update",None)):
            raise CapabilityUnavailable("installed PyOxigraph lacks native checked_update")
        if not isinstance(query,str) or not query.strip():
            raise SubstrateError("expected nonempty SPARQL query")
        if expect not in (None,"empty","nonempty","true","false"):
            raise SubstrateError("unknown check expectation")
        self._checks.append((query,expect))

    @property
    def results(self):
        """Detached results in registration order, or None before acknowledgement."""
        return self._results

    @property
    def accepted(self):
        """True after acknowledged success, False after veto, None otherwise."""
        return self._accepted

    def _publish(self,update):
        try:
            if self._checks:
                accepted,results=self._host._db.checked_update(update,self._checks)
                if type(accepted) is not bool or len(results)!=len(self._checks):
                    raise SubstrateError("invalid checked update acknowledgement")
                self._results=tuple(results)
                self._accepted=accepted
            else:
                self._host._db.update(update)
                self._accepted=True
        except BaseException:
            # The binding may fail after native commit but before returning
            # detached Python values. Do not infer rollback from an error.
            self._host._uncertain=True
            raise
        if self._accepted is False:
            raise Rejected(self._results)

    def create(self,*,id=None):
        id=uuid4() if id is None else uid(id)
        self._new(entity_iri(id),"Object")
        return id

    def connect(self,source,predicate,target,*,id=None):
        self.entity(source);self.entity(target)
        predicate=iri(predicate)
        id=uuid4() if id is None else uid(id)
        s=entity_iri(id)
        self._new(s,"Assertion")
        self._put(s,term("source"),entity_iri(source))
        self._put(s,term("predicate"),predicate)
        self._put(s,term("target"),entity_iri(target))
        return id

    def retire(self,id):
        """Retire a live assertion or material reference without erasing it."""
        ref=self.entity(id)
        if not isinstance(ref,(Assertion,MaterialReference)):
            raise SubstrateError("only assertions and material references can be retired")
        if ref.retired:raise Conflict("already retired")
        kind="RetiredAssertion" if isinstance(ref,Assertion) else "RetiredMaterialReference"
        self._set(entity_iri(id),TYPE,[term(kind)])

    def set_values(self,id,predicate,values):
        self.entity(id)
        predicate=property_iri(predicate)
        values={rdf_value(v) for v in values}
        # Oxigraph uses encoded value forms for several XSD datatypes.
        # Round-trip typed literals through the native dataset evaluator
        # before comparing staged and persisted RDF terms. This is a read
        # of constants, not a second store or candidate graph query.
        typed={v for v in values if isinstance(v,Literal) and
               v.datatype.value not in ("http://www.w3.org/2001/XMLSchema#string",
                                        "http://www.w3.org/1999/02/22-rdf-syntax-ns#langString")}
        if typed:
            rows=self._host._db.query("SELECT DISTINCT ?v WHERE { VALUES ?v { "+
                                      " ".join(sorted(map(str,typed)))+" } }")
            values=(values-typed)|{row["v"] for row in rows}
        self._set(entity_iri(id),predicate,values)

    def attach(self,owner,role,target,*,id=None):
        self.entity(owner)
        role=iri(role)
        address,_,_=self._target(target)
        id=uuid4() if id is None else uid(id)
        s=entity_iri(id)
        self._new(s,"MaterialReference")
        self._put(s,term("owner"),entity_iri(owner))
        self._put(s,term("role"),role)
        self._put(s,term("material"),address_iri(address))
        if isinstance(target,Selection):
            self._put(s,term("intervals"),packed([[i.start,i.end] for i in target.intervals]))
        return id

    def introduce(self,text,authors,*,source=None,id=None):
        """Persist an independent immutable fragment; no composition required."""
        id=uuid4() if id is None else uid(id)
        authors=(authors,) if isinstance(authors,str) else tuple(authors)
        fragment=Fragment(id,text,authors,source)
        s=fragment_iri(id)
        if self._pairs(s):
            if self.fragment(id)!=fragment:raise Conflict("immutable fragment identity collision")
            return FragmentAddress(id)
        self._new(s,"Fragment")
        self._put(s,term("text"),Literal(text))
        self._put(s,term("authors"),packed(list(authors)))
        if source is not None:self._put(s,term("sourceLocator"),Literal(source))
        return FragmentAddress(id)

    def _copy_parts(self,parts):
        return tuple(Placement(uuid4(),f,r,origin)
                     for part in parts for f,r,origin in self._pieces(part))

    def compose(self,parts,*,id=None):
        """Create a composition from exact fragments, revisions or selections."""
        id=uuid4() if id is None else uid(id)
        if self.head(id) is not None:raise Conflict("composition already exists")
        return self._publish_revision(CompositionAddress(id,1),self._copy_parts(parts))

    def replace(self,base,start,end,parts):
        """Replace a range of the expected current revision, preserving whole
        untouched occurrences. Split/copy origins are generated by the store.
        """
        if not isinstance(base,CompositionAddress):raise TypeError("expected composition address")
        if self.head(base.composition)!=base.revision:raise Conflict("stale composition revision")
        old=self.composition(base)
        if type(start) is not int or type(end) is not int or not 0<=start<=end<=len(old):
            raise SubstrateError("replacement outside composition")
        inserted=self._copy_parts(parts)
        if start==end and not inserted:raise SubstrateError("empty edit")
        def retained(a,b):
            for p,absolute,leaf in cut(old.placements,a,b):
                if leaf==p.interval:yield p
                else:yield Placement(uuid4(),p.fragment,leaf,Origin(base,p.id,absolute))
        placements=tuple(retained(0,start))+inserted+tuple(retained(end,len(old)))
        return self._publish_revision(CompositionAddress(base.composition,base.revision+1),placements)

    def _publish_revision(self,address,placements):
        id=address.composition
        if id in self._changed_compositions:raise Conflict("one revision per composition per transaction")
        if len({p.id for p in placements})!=len(placements):raise Conflict("duplicate placement identity")
        for p in placements:
            s=placement_iri(id,p.id)
            old=self._placement(id,p.id)
            if old is not None:
                if old!=p:raise Conflict("immutable occurrence collision")
                continue
            self._new(s,"Placement")
            self._put(s,term("fragment"),fragment_iri(p.fragment))
            self._put(s,term("start"),Literal(p.interval.start))
            self._put(s,term("end"),Literal(p.interval.end))
            if p.origin is not None:
                o=p.origin
                self._put(s,term("origin"),packed([str(o.address.composition),o.address.revision,
                    str(o.placement),o.interval.start,o.interval.end]))
                self._put(s,term("originRevision"),revision_iri(o.address))
                self._put(s,term("originPlacement"),placement_iri(o.address.composition,o.placement))
        s=revision_iri(address)
        self._new(s,"Revision")
        comp=composition_iri(id)
        if self._kind(comp) is None:self._new(comp,"Composition")
        self._put(s,term("composition"),comp)
        self._put(s,term("revisionNumber"),Literal(address.revision))
        self._put(s,term("order"),packed([str(p.id) for p in placements]))
        for p in placements:self._put(s,term("placement"),placement_iri(id,p.id))
        self._set(comp,term("headNumber"),[Literal(address.revision)])
        self._set(comp,term("head"),[s])
        self._changed_compositions.add(id)
        return address

    def _commit(self):
        self._check()
        if self._failed:raise SubstrateError("failed transaction cannot commit")
        if not any(self._after[s]!=self._before[s] for s in self._after):
            if self._checks:
                # Evaluate the existing state without creating a generation.
                self._publish("INSERT DATA {}")
            else:self._accepted=True
            return
        number=self.generation+1
        # History captures the net domain delta, not transient operations.
        # Current-state generation and commit metadata are excluded.
        deletes=[];inserts=[]
        for subject,after in self._after.items():
            before=self._before[subject]
            deletes.extend(f"{subject} {p} {o} ." for p,o in before-after)
            inserts.extend(f"{subject} {p} {o} ." for p,o in after-before)
        deletes.sort();inserts.sort()
        old_gen=f"{META} {term('generation')} {Literal(number-1)} ."
        new_gen=f"{META} {term('generation')} {Literal(number)} ."
        commit=commit_iri(number)
        metadata=[f"{commit} {TYPE} {term('Commit')} .",
                  f"{commit} {term('id')} {Literal(str(self.id))} .",
                  f"{commit} {term('generation')} {Literal(number)} .",
                  f"{commit} {term('additions')} {Literal(len(inserts))} .",
                  f"{commit} {term('removals')} {Literal(len(deletes))} ."]
        for key,value in (("actor",self._actor),("message",self._message)):
            if value is not None:metadata.append(f"{commit} {term(key)} {Literal(value)} .")
        def graph(name,lines):
            return f"GRAPH {name} {{\n"+"\n".join(lines)+"\n}"
        update=["DELETE DATA {\n"+"\n".join(deletes+[old_gen])+"\n}",
                "INSERT DATA {\n"+"\n".join(inserts+[new_gen,graph(HISTORY,metadata)]+
                 ([graph(delta_graph(number,"add"),inserts)] if inserts else [])+
                 ([graph(delta_graph(number,"remove"),deletes)] if deletes else []))+"\n}"]
        # One atomic SPARQL Update publishes current values, exact delta
        # graphs and commit descriptor. No separate replay journal.
        self._publish(";\n".join(update))


def guarded(method):
    """If a staged operation fails, forbid committing any earlier writes."""
    from functools import wraps
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        self._check()
        if self._failed:raise SubstrateError("failed transaction")
        try:return method(self,*args,**kwargs)
        except BaseException:
            self._failed=True
            raise
    return wrapped


for _name in ("create","connect","retire","set_values","attach","introduce","compose","replace","check"):
    setattr(Transaction,_name,guarded(getattr(Transaction,_name)))


class Store:
    """Own exactly one embedded Oxigraph store.

    Use read()/transaction() contexts for coherent multi-operation access.
    Public scopes are non-reentrant; no direct store mutation or independent
    connection may bypass the host lock. Persistent open is exclusive per
    Oxigraph's writable-store contract. Not an authentication boundary.
    """
    def __init__(self,path=None):
        self._lock=RLock()
        self._scope=False
        self._uncertain=False
        self._db=RDFStore(str(path)) if path is not None else RDFStore()
        try:
            with self.read() as r:
                kind=r._kind(META)
                if kind is None:
                    if len(self._db):raise SubstrateError("not an empty or initialized substrate")
                    self._db.update(f"INSERT DATA {{ {META} {TYPE} {term('Store')} ; {term('schemaVersion')} 3 ; {term('generation')} 0 . }}")
                elif kind!=term("Store") or r._one(META,term("schemaVersion"))!=Literal(3):
                    raise SubstrateError("unsupported substrate schema")
                if r.generation<0:raise SubstrateError("invalid generation")
        except BaseException:
            self.close()
            raise

    def _check(self):
        if self._db is None:raise SubstrateError("store closed")
        if self._uncertain:raise SubstrateError("uncertain commit; close and reopen")

    @contextmanager
    def _session(self,cls,**kwargs):
        with self._lock:
            self._check()
            if self._scope:raise SubstrateError("nested scope not supported")
            self._scope=True
            view=None
            try:
                view=cls(self,**kwargs)
                yield view
                if isinstance(view,Transaction):view._commit()
            finally:
                if view is not None:view._active=False
                self._scope=False

    def read(self,*,at=None):
        return self._session(Reader) if at is None else self._session(HistoricalReader,at=at)

    def transaction(self,*,actor=None,message=None,expected_generation=None,id=None):
        return self._session(Transaction,actor=actor,message=message,
                             expected_generation=expected_generation,id=id)

    def query(self,sparql,**options):
        with self.read() as view:return view.query(sparql,**options)

    def flush(self):
        with self._lock:
            self._check()
            if self._scope:raise SubstrateError("cannot flush inside scope")
            self._db.flush()

    def close(self):
        with self._lock:
            if self._scope:raise SubstrateError("cannot close inside scope")
            self._db=None

    def __enter__(self):
        self._check()
        return self

    def __exit__(self,*exc):self.close()
