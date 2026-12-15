"""Bounded selective interchange experiment, using only public native APIs.

Trusted local snapshots; no network, distributed writes or authority transfer.
Supports plain objects, direct internal assertions and fragment-backed refs.
Fail closed on boundary dependencies, meta assertions, composition material
or unsupported properties rather than silently trimming them.
"""
from collections import defaultdict
from copy import deepcopy
from uuid import UUID, NAMESPACE_URL, uuid5
from pyoxigraph import Literal, NamedNode
from simple_substrate import (NS, Entity, Assertion, MaterialReference, FragmentAddress,
                              Interval, Selection, Conflict, entity_iri)
from luria_sdk import snapshot, load, install
from luria_sdk.runtime import PREFIX, SCHEME, PROFILE, DIGEST, TITLE, checks, canonical, digest, uid

TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
META = "urn:luria:experiment:records:v1:"
RECORD_ID = META + "record-id"
IMPORT = META + "import-manifest"
PIN = META + "remote-pin"
ACTOR = "Local selective interchange experiment"

def record_node(record_id):
    return uuid5(UUID(record_id), "record-descriptor/v1")

def identify(db, record_id):
    """Install a scoped record identity outside the project's entry schemes."""
    id = record_node(record_id)
    with db.read() as r:
        n = r.generation
        rows = r.query("SELECT ?id ?record WHERE { ?id <" + RECORD_ID + "> ?record }")
        if rows:
            if len(rows) != 1 or rows[0]["id"] != entity_iri(id) or rows[0]["record"] != Literal(record_id):
                raise Conflict("different or ambiguous record identity")
            return
    with db.transaction(actor=ACTOR, message="Identify experimental record", expected_generation=n) as tx:
        tx.create(id=id)
        tx.set_values(id, RECORD_ID, [record_id])

def require_record(view, record_id):
    rows = view.query("SELECT ?id ?record WHERE { ?id <" + RECORD_ID + "> ?record }")
    if len(rows) != 1 or rows[0]["id"] != entity_iri(record_node(record_id)) or rows[0]["record"] != Literal(record_id):
        raise Conflict("record identity differs")

def properties(view, id):
    """Only writable nonstructural literal properties in this first slice."""
    rows = view.query("SELECT ?p ?o WHERE { " + str(entity_iri(id)) + " ?p ?o } ORDER BY ?p ?o")
    result = defaultdict(list)
    for row in rows:
        pred, value = row["p"].value, row["o"]
        if pred == TYPE or pred.startswith(NS):
            continue
        if not isinstance(value, Literal) or value.language is not None or value.datatype.value not in (
            "http://www.w3.org/2001/XMLSchema#string", "http://www.w3.org/2001/XMLSchema#integer",
        ):
            raise Conflict("unsupported property value for bounded export: " + pred)
        result[pred].append({"value": value.value, "datatype": value.datatype.value})
    return dict(result)

def set_properties(tx, id, props):
    for pred, terms in props.items():
        tx.set_values(id, pred, [Literal(t["value"], datatype=NamedNode(t["datatype"])) for t in terms])

def describe(view, ids):
    """Exact selected objects, refs, fragments and directly internal assertions.

    Inventory boundary edges separately and refuse before any import.
    The source reader remains open for the whole coherent export.
    """
    ids = set(ids)
    objects = []
    for id in sorted(ids):
        if type(view.entity(id)) is not Entity or id == PROFILE:
            raise Conflict("selection must contain ordinary entry objects")
        objects.append({"id": str(id), "properties": properties(view, id)})
    refs = []
    fragments = {}
    refrows = view.query(PREFIX + "SELECT ?r WHERE { ?r a ?kind . VALUES ?kind { ss:MaterialReference ss:RetiredMaterialReference } }")
    for row in refrows:
        r = view.entity(uid(row["r"]))
        if r.owner not in ids:
            continue
        if not isinstance(r.address, FragmentAddress):
            raise Conflict("composition-backed reference needs a wider interchange contract")
        f = view.fragment(r.address.fragment)
        fragments[str(f.id)] = {"id": str(f.id), "text": f.text,
                                "authors": list(f.authors), "source": f.source}
        refs.append({"id": str(r.id), "owner": str(r.owner), "role": r.role.value,
                     "fragment": str(f.id), "intervals": None if r.intervals is None else
                     [[i.start, i.end] for i in r.intervals], "retired": r.retired,
                     "properties": properties(view, r.id)})
    edges = []
    boundaries = []
    all_edges = [view.entity(uid(row["a"])) for row in view.query(
        PREFIX + "SELECT ?a WHERE { ?a a ?kind . VALUES ?kind { ss:Assertion ss:RetiredAssertion } }")]
    for a in all_edges:
        if a.source in ids and a.target in ids:
            edges.append({"id": str(a.id), "source": str(a.source), "target": str(a.target),
                          "predicate": a.predicate.value, "retired": a.retired,
                          "properties": properties(view, a.id)})
        elif a.source in ids or a.target in ids:
            boundaries.append({"id": str(a.id), "source": str(a.source), "target": str(a.target),
                               "predicate": a.predicate.value, "retired": a.retired})
    closure = ids | {UUID(r["id"]) for r in refs} | {UUID(a["id"]) for a in edges}
    # Meta-assertions on selected occurrences are not supported yet.
    for a in all_edges:
        if (a.source in closure or a.target in closure) and (a.source not in ids or a.target not in ids):
            if not any(b["id"] == str(a.id) for b in boundaries):
                boundaries.append({"id": str(a.id), "source": str(a.source), "target": str(a.target),
                                   "predicate": a.predicate.value, "retired": a.retired})
    # Unsupported nested material and property-level references fail closed.
    for row in refrows:
        r = view.entity(uid(row["r"]))
        if r.owner in closure - ids:
            raise Conflict("nested material needs a wider interchange contract")
    # Native structural endpoint triples are already inventoried. Arbitrary
    # named-node-valued property references crossing *into* the closure are
    # not native assertions, and must not be silently lost.
    for row in view.query("SELECT ?s ?p ?o WHERE { ?s ?p ?o FILTER(isIRI(?o)) }"):
        if row["p"].value == TYPE or row["p"].value.startswith(NS):
            continue
        if row["o"] in {entity_iri(id) for id in closure}:
            raise Conflict("named-node property reference needs explicit interchange semantics")
    return {"objects": objects, "references": sorted(refs, key=lambda x: x["id"]),
            "fragments": sorted(fragments.values(), key=lambda x: x["id"]),
            "assertions": sorted(edges, key=lambda x: x["id"]),
            "boundary_assertions": sorted(boundaries, key=lambda x: x["id"])}

def selection(view, scheme):
    return {uid(row["id"]) for row in view.query(PREFIX + "SELECT ?id WHERE { ?id sf:scheme " + str(Literal(scheme)) + " }")}

def export_scheme(view, record_id, scheme):
    require_record(view, record_id)
    source, _ = snapshot(view)
    profile = load(view)
    ids = selection(view, scheme)
    if not ids:
        raise Conflict("empty selection")
    content = describe(view, ids)
    return {"format": 1, "source_record": record_id, "source": source,
            "source_profile": profile, "scheme": scheme, "selection": content,
            "scope": "current state, including selected retired occurrences; original history remains at source"}

def import_selection(db, destination_id, bundle, *, trusted_digest, expected_base):
    """Import reviewed/externally trusted bytes against an exact destination base.

    No merge or implicit authority change; collisions fail, including exact
    duplicate imports. Import provenance is persisted in a native object.
    """
    if digest(bundle) != trusted_digest or bundle["format"] != 1:
        raise Conflict("export digest or format differs")
    if bundle["source_record"] == destination_id:
        raise Conflict("source and destination must be different records")
    if digest(bundle["source_profile"]) != bundle["source"]["profile"]:
        raise Conflict("source profile digest differs")
    content = bundle["selection"]
    if content["boundary_assertions"]:
        raise Conflict("selection crosses assertion boundary; explicit disposition required")
    scheme = bundle["scheme"]
    with db.read() as r:
        require_record(r, destination_id)
        actual, _ = snapshot(r)
        if actual != expected_base:
            raise Conflict("destination changed")
        p = load(r)
        if p["catalog"]["schemes"].get(scheme) != bundle["source_profile"]["catalog"]["schemes"][scheme]:
            raise Conflict("destination scheme differs")
    commit = uuid5(UUID(destination_id), "import/" + trusted_digest)
    receipt = uuid5(commit, "import-receipt")
    with db.transaction(id=commit, actor=ACTOR, message="Import selection " + trusted_digest,
                        expected_generation=expected_base["generation"]) as tx:
        for row in content["objects"]:
            id = tx.create(id=UUID(row["id"]))
            set_properties(tx, id, row["properties"])
            if tx.values(id, SCHEME) != frozenset([Literal(scheme)]):
                raise Conflict("entry outside selected scheme")
        for row in content["fragments"]:
            tx.introduce(row["text"], tuple(row["authors"]), source=row["source"], id=UUID(row["id"]))
        for row in content["references"]:
            address = FragmentAddress(UUID(row["fragment"]))
            target = address if row["intervals"] is None else Selection(address, tuple(Interval(*i) for i in row["intervals"]))
            id = tx.attach(UUID(row["owner"]), row["role"], target, id=UUID(row["id"]))
            set_properties(tx, id, row["properties"])
            if row["retired"]:tx.retire(id)
        for row in content["assertions"]:
            id = tx.connect(UUID(row["source"]), row["predicate"], UUID(row["target"]), id=UUID(row["id"]))
            set_properties(tx, id, row["properties"])
            if row["retired"]:tx.retire(id)
        tx.create(id=receipt)
        tx.set_values(receipt, IMPORT, [canonical({"source_record": bundle["source_record"],
            "source": bundle["source"], "source_profile": bundle["source_profile"],
            "selection_sha256": digest(content), "export_sha256": trusted_digest,
            "destination_record": destination_id, "destination_base": expected_base})])
        checks(tx, p)
    return str(receipt)

def initialize(path, record_id, profile):
    if path.exists():
        raise Conflict("initialization requires an unused database path")
    from simple_substrate import Store
    with Store(path) as db:
        install(db, profile, actor=ACTOR)
        identify(db, record_id)

def make_pin(remote, record_id, entry):
    require_record(remote, record_id)
    base, _ = snapshot(remote)
    content = describe(remote, {UUID(entry)})
    # A single-entry pin binds that entry and its attached material. Any
    # assertion boundary is retained in the pin's content digest, not imported.
    return {"format": 1, "record": record_id, "entry": entry, "base": base,
            "content_sha256": digest(content)}

def resolve_pin(remote, pin):
    """Offline only: caller mounts a snapshot independently trusted by hash."""
    if pin["format"] != 1:
        raise Conflict("unknown remote reference format")
    require_record(remote, pin["record"])
    base, _ = snapshot(remote)
    if base != pin["base"]:
        raise Conflict("remote snapshot differs from pin")
    content = describe(remote, {UUID(pin["entry"])})
    if digest(content) != pin["content_sha256"]:
        raise Conflict("remote content differs from pin")
    return content

def attach_pin(db, owner, pin):
    """A local assertion to a remote-address object, not imported ownership."""
    with db.read() as r:
        generation = r.generation
        p = load(r)
    id = uuid5(owner, "remote-pin/" + digest(pin))
    with db.transaction(actor=ACTOR, message="Record pinned external evidence",
                        expected_generation=generation) as tx:
        tx.create(id=id)
        tx.set_values(id, PIN, [canonical(pin)])
        tx.connect(owner, META + "references-remote", id, id=uuid5(id, "assertion"))
        checks(tx, p)
    return id
