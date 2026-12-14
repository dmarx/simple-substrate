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

from pyoxigraph import Store as RDFStore, NamedNode, Literal, Quad, DefaultGraph, QuerySolutions, QueryBoolean, QueryTriples
from fancydoc import (
    Fragment, FragmentAddress, CompositionAddress, CompositionRevision,
    MaterialRange, Interval, Placement, TraceStep, Selection, MaterialChange,
    UnavailableMaterial, select, resolve,
)
from fancydoc.validation import validate_change

NS = "urn:simple-substrate:v1:"
TYPE = NamedNode("http://www.w3.org/1999/02/22-rdf-syntax-ns#type")
META = NamedNode(NS+"store")
G = DefaultGraph()


def term(name):
    return NamedNode(NS+name)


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
    raise TypeError("expected exact FancyDoc address")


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


class SubstrateError(ValueError):
    pass


class Conflict(SubstrateError):
    pass


class Missing(SubstrateError):
    pass


@dataclass(frozen=True,slots=True)
class Entity:
    id:UUID


@dataclass(frozen=True,slots=True)
class Assertion(Entity):
    source:UUID
    predicate:NamedNode
    target:UUID


@dataclass(frozen=True,slots=True)
class MaterialReference(Entity):
    owner:UUID
    role:NamedNode
    address:FragmentAddress|CompositionAddress
    intervals:tuple[Interval,...]|None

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

    def entity(self,id):
        s=entity_iri(id)
        kind=self._kind(s)
        if kind is None:raise Missing(f"unknown entity: {id}")
        def ref(name):
            return UUID(self._one(s,term(name)).value.removeprefix(NS+"entity/"))
        if kind==term("Object"):
            return Entity(id)
        if kind==term("Assertion"):
            return Assertion(id,ref("source"),self._one(s,term("predicate")),ref("target"))
        if kind==term("MaterialReference"):
            raw=self._one(s,term("intervals"),optional=True)
            intervals=None if raw is None else tuple(Interval(*v) for v in json.loads(raw.value))
            return MaterialReference(id,ref("owner"),self._one(s,term("role")),
                                     decode_address(self._one(s,term("material"))),intervals)
        raise SubstrateError("unrecognized entity kind")

    def values(self,id,predicate):
        self.entity(id)
        return frozenset(self._values(entity_iri(id),property_iri(predicate)))

    def fragment(self,id):
        s=fragment_iri(id)
        if self._kind(s)!=term("Fragment"):
            raise UnavailableMaterial(f"fragment unavailable: {id}")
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
        lineage=tuple(TraceStep(CompositionAddress(UUID(c),r),UUID(p),Interval(a,b))
                      for c,r,p,a,b in json.loads(self._one(s,term("lineage")).value))
        return Placement(id,MaterialRange(f,interval),lineage)

    def composition(self,address):
        s=revision_iri(address)
        if self._kind(s)!=term("Revision"):
            raise UnavailableMaterial(f"revision unavailable: {address}")
        # Ordered occurrence membership is encoded once in the revision.
        # Individual descriptors and fragment text are never duplicated.
        ids=json.loads(self._one(s,term("order")).value)
        placements=tuple(self._placement(address.composition,UUID(id)) for id in ids)
        if any(p is None for p in placements):raise SubstrateError("missing placement descriptor")
        return CompositionRevision(address,placements)

    def current(self,id):
        n=self.head(id)
        if n is None:raise UnavailableMaterial(f"composition unavailable: {id}")
        return self.composition(CompositionAddress(id,n))

    def material(self,reference):
        ref=self.entity(reference)
        if not isinstance(ref,MaterialReference):raise SubstrateError("not a material reference")
        return resolve(ref.address,self) if ref.selection is None else select(ref.selection,self)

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


class Transaction(Reader):
    def __init__(self,host):
        super().__init__(host)
        self._before={}
        self._after={}
        self._changed_compositions=set()
        self._failed=False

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
        raise SubstrateError("candidate SPARQL is not supported; use staged structured reads")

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

    def set_values(self,id,predicate,values):
        self.entity(id)
        predicate=property_iri(predicate)
        values={rdf_value(v) for v in values}
        self._set(entity_iri(id),predicate,values)

    def attach(self,owner,role,target,*,id=None):
        self.entity(owner)
        role=iri(role)
        address=target.target if isinstance(target,Selection) else target
        # Validate exact target and bounds before allocating a reference.
        if isinstance(address,FragmentAddress):length=len(self.fragment(address.fragment).text)
        elif isinstance(address,CompositionAddress):length=len(self.composition(address))
        else:raise TypeError("expected exact FancyDoc address or selection")
        if isinstance(target,Selection) and target.intervals[-1].end>length:
            raise SubstrateError("selection outside target")
        id=uuid4() if id is None else uid(id)
        s=entity_iri(id)
        self._new(s,"MaterialReference")
        self._put(s,term("owner"),entity_iri(owner))
        self._put(s,term("role"),role)
        self._put(s,term("material"),address_iri(address))
        if isinstance(target,Selection):
            self._put(s,term("intervals"),packed([[i.start,i.end] for i in target.intervals]))
        return id

    def apply(self,change):
        if not isinstance(change,MaterialChange):raise TypeError("expected FancyDoc MaterialChange")
        if change.composition in self._changed_compositions:
            raise Conflict("one revision per composition per transaction")
        # All semantic validation is FancyDoc's. Previously staged material
        # is visible; no forward references to not-yet-staged changes.
        validate_change(change,self.fragment,self.composition,self._placement,self.head)
        for f in change.new_fragments:
            s=fragment_iri(f.id)
            if self._kind(s) is not None:continue
            self._new(s,"Fragment")
            self._put(s,term("text"),Literal(f.text))
            self._put(s,term("authors"),packed(list(f.authors)))
            if f.source is not None:self._put(s,term("sourceLocator"),Literal(f.source))
        for p in change.placements:
            s=placement_iri(change.composition,p.id)
            if self._kind(s) is not None:continue
            self._new(s,"Placement")
            self._put(s,term("fragment"),fragment_iri(p.material.fragment))
            self._put(s,term("start"),Literal(p.material.interval.start))
            self._put(s,term("end"),Literal(p.material.interval.end))
            self._put(s,term("lineage"),packed([[str(t.address.composition),t.address.revision,str(t.placement),
                      t.interval.start,t.interval.end] for t in p.lineage]))
        address=change.address
        s=revision_iri(address)
        self._new(s,"Revision")
        comp=composition_iri(change.composition)
        if self._kind(comp) is None:self._new(comp,"Composition")
        self._put(s,term("composition"),comp)
        self._put(s,term("revisionNumber"),Literal(address.revision))
        self._put(s,term("order"),packed([str(p.id) for p in change.placements]))
        for p in change.placements:
            self._put(s,term("placement"),placement_iri(change.composition,p.id))
        self._set(comp,term("headNumber"),[Literal(address.revision)])
        self._set(comp,term("head"),[s])
        self._changed_compositions.add(change.composition)
        return address

    def _commit(self):
        self._check()
        if self._failed:raise SubstrateError("failed transaction cannot commit")
        if not any(self._after[s]!=self._before[s] for s in self._after):return
        self._set(META,term("generation"),[Literal(self.generation+1)])
        deletes=[];inserts=[]
        for s,after in self._after.items():
            before=self._before[s]
            deletes.extend(f"{s} {p} {o} ." for p,o in before-after)
            inserts.extend(f"{s} {p} {o} ." for p,o in after-before)
        # Oxigraph applies a SPARQL Update request atomically. Only trusted
        # RDF terms serialized by PyOxigraph are interpolated, not raw syntax.
        update=[]
        if deletes:update.append("DELETE DATA {\n"+"\n".join(sorted(deletes))+"\n}")
        if inserts:update.append("INSERT DATA {\n"+"\n".join(sorted(inserts))+"\n}")
        try:
            self._host._db.update(";\n".join(update))
        except BaseException:
            # A failed acknowledgement must not be mistaken for a known
            # rollback. Reopen persistent storage to establish actual state.
            self._host._uncertain=True
            raise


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


for _name in ("create","connect","set_values","attach","apply"):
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
                    self._db.update(f"INSERT DATA {{ {META} {TYPE} {term('Store')} ; {term('schemaVersion')} 1 ; {term('generation')} 0 . }}")
                elif kind!=term("Store") or r._one(META,term("schemaVersion"))!=Literal(1):
                    raise SubstrateError("unsupported substrate schema")
                if r.generation<0:raise SubstrateError("invalid generation")
        except BaseException:
            self.close()
            raise

    def _check(self):
        if self._db is None:raise SubstrateError("store closed")
        if self._uncertain:raise SubstrateError("uncertain commit; close and reopen")

    @contextmanager
    def _session(self,cls):
        with self._lock:
            self._check()
            if self._scope:raise SubstrateError("nested scope not supported")
            self._scope=True
            view=cls(self)
            try:
                yield view
                if isinstance(view,Transaction):view._commit()
            finally:
                view._active=False
                self._scope=False

    def read(self):return self._session(Reader)
    def transaction(self):return self._session(Transaction)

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
