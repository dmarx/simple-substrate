"""Local Git source-slice sensor: metadata, not source material ingestion.

Trusted read-only Git mirror; caller supplies a stable repository identity and
an observed commit. No network, working-tree reads, automatic repin or verdict
on the truth of dependent knowledge.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from uuid import UUID, uuid5

from luria_sdk import install, load, snapshot
from luria_sdk.runtime import canonical, digest, field, plan_action, stage_action, checks, PREFIX
from simple_substrate import Store, Conflict, Missing, entity_iri
from pyoxigraph import Literal

SCHEME = "SOURCE_OBSERVATION"
ACTION = "record-source-observation"
ACTOR = "Git source sensor (trusted local adapter)"
META = "urn:luria:experiment:git-source:v1:"
PIN = META + "pin"
RELIANCE = META + "relies-on"
RECORD = META + "sensor-record"
HEX = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def git(repo, *args, allow_failure=False):
    p = subprocess.run(["git", "-C", str(repo), "--no-replace-objects", "--literal-pathspecs", *args],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if p.returncode and not allow_failure:
        raise Conflict("Git object unavailable or command failed: " + p.stderr.decode("utf-8", "replace").strip())
    return p


def commit_id(repo, value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise Conflict("expected full immutable commit ID, not a branch name")
    if git(repo, "cat-file", "-t", value).stdout.strip() != b"commit":
        raise Conflict("not a commit")
    return value


def resolve_ref(repo, name):
    # Only configured fully qualified refs, no arbitrary revision expressions.
    if not name.startswith(("refs/heads/", "refs/remotes/")) or git(repo, "check-ref-format", name, allow_failure=True).returncode:
        raise Conflict("expected configured branch ref")
    value = git(repo, "rev-parse", "--verify", name).stdout.decode("ascii").strip()
    return commit_id(repo, value)


def checked_path(value):
    if not isinstance(value, str) or not value or "\x00" in value or "\n" in value:
        raise Conflict("invalid Git path")
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or p.as_posix() != value or value == ".":
        raise Conflict("expected exact repository-relative path")
    return value


def blob_at(repo, commit, path):
    commit_id(repo, commit)
    checked_path(path)
    rows = git(repo, "ls-tree", "-z", "--full-tree", commit, "--", path).stdout.split(b"\0")
    exact = []
    for row in rows:
        if not row:
            continue
        header, name = row.split(b"\t", 1)
        if name == path.encode("utf-8"):
            exact.append(header.decode("ascii").split())
    if not exact:
        return None
    if len(exact) != 1 or exact[0][0] not in ("100644", "100755") or exact[0][1] != "blob":
        raise Conflict("path is not a regular Git file")
    return exact[0][2]


def blob_text(repo, blob):
    if not HEX.fullmatch(blob):
        raise Conflict("invalid blob ID")
    raw = git(repo, "cat-file", "blob", blob).stdout
    try:
        text = raw.decode("utf-8", "strict")
    except UnicodeError as e:
        raise Conflict("source is not UTF-8 text") from e
    if "\x00" in text:
        raise Conflict("binary/NUL source not supported")
    return text


def slice_hash(text, intervals):
    last = 0
    result = []
    if not isinstance(intervals, list) or not intervals:
        raise Conflict("nonempty interval list required")
    for pair in intervals:
        if not isinstance(pair, list) or len(pair) != 2:
            raise Conflict("invalid interval")
        a,b = pair
        if type(a) is not int or type(b) is not int or not last <= a < b <= len(text):
            raise Conflict("out-of-range or overlapping slice")
        result.append(sha256(text[a:b].encode("utf-8")).hexdigest())
        last = b
    return result


def make_pin(repo, repository_id, commit, path, intervals, scope="file"):
    """Historical source locator and selection hashes; no source bytes retained."""
    if scope not in ("file", "slice"):
        raise Conflict("unsupported dependency scope")
    if str(UUID(repository_id)) != repository_id:
        raise Conflict("noncanonical repository identity")
    blob = blob_at(repo, commit, path)
    if blob is None:
        raise Conflict("source path absent at pinned commit")
    return {"format":1, "repository_id":repository_id, "commit":commit,
            "path":path, "blob":blob, "intervals":intervals,
            "encoding":"utf-8", "offset_unit":"unicode-codepoint",
            "scope":scope, "slice_sha256":slice_hash(blob_text(repo, blob), intervals)}


def resolve_slice(repo, repository_id, pin):
    """Read exact historical source transiently, verifying every selected range."""
    if pin["repository_id"] != repository_id:
        raise Conflict("wrong repository identity")
    expected = make_pin(repo, repository_id, pin["commit"], pin["path"], pin["intervals"], pin["scope"])
    if expected != pin:
        raise Conflict("pin metadata or content differs")
    text = blob_text(repo, pin["blob"])
    return tuple(text[a:b] for a,b in pin["intervals"])


# Endpoint correspondence, not causal lineage. Bound work and fail closed.
CORRESPONDENCE_METHOD = "unique-exact-unchanged-line-block-v1"
MAX_TEXT_CODEPOINTS = 1_000_000
MAX_LINE_PAIRS = 4_000_000
MAX_SELECTION_INTERVALS = 256


def correspond(old, new, intervals):
    """Map an entire selection only through unique exact unchanged diff blocks.

    Equal substrings alone do not establish occurrence continuity. Require
    uniqueness in both endpoints and a consistent unchanged-line alignment
    from a deterministic bounded diff. This is a textual correspondence
    witness, not a proof of semantic equivalence or intermediate history.
    All ranges are Unicode codepoints. No source text in the result.
    """
    from difflib import SequenceMatcher
    # Validate ordered, nonempty source intervals even for direct callers.
    slice_hash(old, intervals)
    result = {"method":CORRESPONDENCE_METHOD, "status":"unresolved",
              "mapped_intervals":None, "witnesses":[]}
    if (max(len(old), len(new)) > MAX_TEXT_CODEPOINTS or
            len(intervals) > MAX_SELECTION_INTERVALS):
        return {**result, "status":"limit-exceeded"}
    # splitlines preserves original terminators, including CRLF and Unicode.
    a_lines, b_lines = old.splitlines(keepends=True), new.splitlines(keepends=True)
    if len(a_lines)*len(b_lines) > MAX_LINE_PAIRS:
        return {**result, "status":"limit-exceeded"}
    def offsets(lines):
        result = [0]
        for line in lines:
            result.append(result[-1]+len(line))
        return result
    a_offsets, b_offsets = offsets(a_lines), offsets(b_lines)
    blocks = []
    for a,b,n in SequenceMatcher(None,a_lines,b_lines,autojunk=False).get_matching_blocks():
        if n:
            blocks.append((a_offsets[a],a_offsets[a+n],b_offsets[b],b_offsets[b+n]))
    mapped = []
    witnesses = []
    previous_end = 0
    for i,(a,b) in enumerate(intervals):
        text = old[a:b]
        old_first = old.find(text)
        new_first = new.find(text)
        if old_first != a or old.find(text,old_first+1) >= 0:
            return {**result,"status":"ambiguous","failed_interval":i,"reason":"nonunique-original-content"}
        if new_first < 0:
            return {**result,"status":"not-found","failed_interval":i,"reason":"exact-content-absent"}
        if new.find(text,new_first+1) >= 0:
            return {**result,"status":"ambiguous","failed_interval":i,"reason":"nonunique-current-content"}
        candidate = [new_first,new_first+len(text)]
        matches = [(x,y,u,v) for x,y,u,v in blocks
                   if x <= a < b <= y and [u+a-x,u+b-x] == candidate]
        if len(matches) != 1 or candidate[0] < previous_end:
            return {**result,"status":"unresolved","failed_interval":i,"reason":"not-aligned-in-one-unchanged-block"}
        x,y,u,v = matches[0]
        mapped.append(candidate)
        witnesses.append({"old_interval":[a,b],"new_interval":candidate,
                          "old_equal_block":[x,y],"new_equal_block":[u,v]})
        previous_end = candidate[1]
    # Independent byte-equivalence check for the entire ordered selection.
    if slice_hash(new,mapped) != slice_hash(old,intervals):
        raise Conflict("internal correspondence hash mismatch")
    return {**result,"status":"same-position" if mapped==intervals else "relocated",
            "mapped_intervals":mapped,"witnesses":witnesses}


def observe(repo, repository_id, pin, ref, head=None):
    """Compare against a coherent observed head; uncertain never means fresh.

    Textual correspondence is distinct from semantic validity. File scope
    is conservative even for a relocated equal slice; slice scope permits
    proven bounded endpoint equality. Neither scope automatically repins.
    """
    # A malformed/wrong historical pin is not an upstream change finding.
    resolve_slice(repo, repository_id, pin)
    at = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00","Z")
    result = {"format":2, "repository_id":repository_id, "pin_sha256":digest(pin),
              "ref":ref, "head":head, "head_basis":"resolved-local-ref" if head is None else "caller-supplied-commit",
              "observed_at":at, "path":pin["path"],
              "pinned_blob":pin["blob"], "scope":pin["scope"],
              "observed_blob":None, "same_slice_at_original_offsets":None,
              "ancestry":"unknown", "correspondence":{"method":CORRESPONDENCE_METHOD,
                  "status":"not-evaluated","mapped_intervals":None,"witnesses":[]}}
    try:
        actual = resolve_ref(repo, ref) if head is None else commit_id(repo, head)
        result["head"] = actual
        ancestor = git(repo,"merge-base","--is-ancestor",pin["commit"],actual,allow_failure=True).returncode
        result["ancestry"] = "descendant-or-equal" if ancestor == 0 else "not-established"
        blob = blob_at(repo, actual, pin["path"])
        result["observed_blob"] = blob
        if blob is None:
            result["state"] = "source-missing"
        elif blob == pin["blob"]:
            result["same_slice_at_original_offsets"] = True
            result["state"] = "unchanged" if ancestor == 0 else "history-diverged"
            if ancestor == 0:
                result["correspondence"] = {"method":"identical-blob-v1","status":"same-position",
                    "mapped_intervals":pin["intervals"],"witnesses":[]}
        elif ancestor != 0:
            result["state"] = "history-diverged"
        else:
            try:
                new = blob_text(repo,blob)
                try:
                    same = slice_hash(new,pin["intervals"]) == pin["slice_sha256"]
                except Conflict:
                    same = None
                result["same_slice_at_original_offsets"] = same
                c = correspond(blob_text(repo,pin["blob"]),new,pin["intervals"])
                result["correspondence"] = c
                if c["status"] in ("same-position","relocated"):
                    if pin["scope"] == "file":
                        result["state"] = "context-changed"
                    else:
                        result["state"] = "slice-relocated" if c["status"] == "relocated" else "slice-content-unchanged"
                elif c["status"] == "ambiguous":
                    result["state"] = "slice-ambiguous"
                elif c["status"] == "not-found":
                    # Exact old text absent; no claim to know whether edited or deleted.
                    result["state"] = "slice-changed"
                else:
                    result["state"] = "slice-unresolved"
            except Conflict:
                result["state"] = "slice-unresolved"
    except Conflict:
        result["state"] = "unknown"
    result["review_required"] = result["state"] not in ("unchanged","slice-content-unchanged","slice-relocated")
    return result


def profile():
    fields = {k:{"kind":"text","many":False,"required":True} for k in
              ("repository_id","pin_sha256","source_ref","observed_at","source_state","observation_payload")}
    fields["code"] = {"kind":"text","many":False,"required":False}
    fields["status"] = {"kind":"vocabulary","many":False,"closed":True,"terms":{"Recorded":{}}}
    fields["observed_head"] = {"kind":"text","many":False,"required":False}
    p = {"format":1,"catalog":{"schemes":{SCHEME:{"title":"Source observation","fields":fields}},"views":{}},
         "actions":{ACTION:{"operation":"create","scheme":SCHEME,"label":"Record source observation",
             "inputs":[k for k in fields if k not in ("code","status")],
             "required":[k for k,v in fields.items() if v.get("required")],
             "fixed":{"status":"Recorded"},"allocate_label":{"field":"code","prefix":"SRC-","width":4}}},
         "views":{"source-observations":{"parameters":{"role":["reader","contributor"]},
             "query":PREFIX+'SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme "SOURCE_OBSERVATION" ; <'+field("observed_at")+'> ?at . ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } ORDER BY ?at ?ref',
             "template":"source-observations"}},
         "templates":{"source-observations":"## Source observations (not endorsements)\n{% for e in entries %}\n{{ e.text }}\n{% endfor %}"},
         "checks":[{"name":"duplicate-code","expect":"empty","query":PREFIX+"SELECT ?code WHERE { ?a <"+field("code")+"> ?code . ?b <"+field("code")+"> ?code . FILTER(?a != ?b) }"}]}
    return p


def init_sensor(path, record_id):
    if path.exists():
        raise Conflict("sensor record already exists")
    if str(UUID(record_id)) != record_id:
        raise Conflict("noncanonical sensor record ID")
    with Store(path) as db:
        install(db,profile(),actor=ACTOR)
        with db.transaction(actor=ACTOR,message="Identify independent source sensor") as tx:
            id = tx.create(id=uuid5(UUID(record_id),"record"))
            tx.set_values(id,RECORD,[record_id])


def persist(db, record_id, observation):
    """Append one distinct observation; exact payload retries are idempotent."""
    payload = canonical(observation)
    commit = uuid5(UUID(record_id),"observation/"+digest(observation))
    entry = uuid5(commit,"surface-operation/1")
    with db.read() as r:
        if r.values(uuid5(UUID(record_id),"record"),RECORD) != frozenset([Literal(record_id)]):
            raise Conflict("wrong sensor record")
        if r.find_commit(commit) is not None:
            if r.values(entry,field("observation_payload")) != frozenset([Literal(payload)]):
                raise Conflict("inconsistent prior observation")
            return entry
        generation = r.generation
        p = load(r)
        values = {"title":"Git source "+observation["state"],
                  "body":"Provider-source comparison metadata; no file contents.\n"+payload,
                  "repository_id":observation["repository_id"],"pin_sha256":observation["pin_sha256"],
                  "source_ref":observation["ref"],"observed_at":observation["observed_at"],
                  "source_state":observation["state"],"observation_payload":payload}
        if observation["head"] is not None:
            values["observed_head"] = observation["head"]
        plan = plan_action(r,p,ACTION,values)
    n = 0
    def allocate():
        nonlocal n
        n += 1
        return uuid5(commit,"surface-operation/"+str(n))
    with db.transaction(id=commit,actor=ACTOR,message="Observe Git source",
                        expected_generation=generation) as tx:
        actual = stage_action(tx,p,plan,ACTOR,allocate)
        if actual != entry:raise Conflict("unexpected allocation")
        checks(tx,p)
    return entry


def attach_source_pin(db, owner, pin):
    """Local address object and reliance occurrence, no imported file text."""
    id = uuid5(owner,"source-pin/"+digest(pin))
    with db.read() as r:
        n = r.generation
        p = load(r)
    with db.transaction(actor=ACTOR,message="Declare experimental external source reliance",
                        expected_generation=n) as tx:
        tx.create(id=id)
        tx.set_values(id,PIN,[canonical(pin)])
        tx.connect(owner,RELIANCE,id,id=uuid5(id,"reliance"))
        checks(tx,p)
    return id


def findings(view, pin_id, observation, expected_head, expected_ref):
    """Conservative advisory closure over explicitly declared reliance edges.

    Only a matching observed head may establish content freshness. Any
    missing/mismatched observation is unknown and review-required. This is
    not automatic inference of arbitrary SPARQL/check dependencies.
    """
    raw = view.values(pin_id,PIN)
    if len(raw) != 1:raise Conflict("missing or ambiguous pin")
    pin = json.loads(next(iter(raw)).value)
    # Older endpoint-only observations remain historical evidence but cannot
    # establish freshness under this stronger comparison contract.
    usable = (observation is not None and observation.get("format")==2
              and observation.get("pin_sha256")==digest(pin)
              and observation.get("repository_id")==pin["repository_id"]
              and observation.get("ref")==expected_ref and observation.get("head_basis")=="resolved-local-ref"
              and expected_head is not None
              and observation.get("head")==expected_head)
    state = observation["state"] if usable else "unknown"
    needs_review = (not usable or state not in ("unchanged","slice-content-unchanged","slice-relocated")
                    or observation.get("review_required") is not False)
    edges = view.query(PREFIX+"SELECT ?a ?s ?t WHERE { ?a a ss:Assertion ; ss:source ?s ; ss:predicate <"+RELIANCE+"> ; ss:target ?t }")
    reverse = {}
    for row in edges:
        reverse.setdefault(row["t"],[]).append((row["s"],row["a"]))
    seen = {entity_iri(pin_id)}
    queue = [entity_iri(pin_id)]
    witnesses = []
    while queue:
        target = queue.pop()
        for source, assertion in reverse.get(target,[]):
            witnesses.append({"source":source.value,"target":target.value,"assertion":assertion.value})
            if source not in seen:
                seen.add(source)
                queue.append(source)
    return {"state":state,"review_required":needs_review,
            "local_generation":view.generation,"observed_head":expected_head,
            "affected":[s.value for s in sorted(seen-{entity_iri(pin_id)},key=lambda x:x.value)] if needs_review else [],
            "reliance_witnesses":sorted(witnesses,key=lambda x:x["assertion"])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command",required=True)
    pin = sub.add_parser("pin")
    pin.add_argument("--repo",type=Path,required=True)
    pin.add_argument("--repository-id",required=True)
    pin.add_argument("--commit",required=True)
    pin.add_argument("--path",required=True)
    pin.add_argument("--intervals",required=True,help="JSON list of [start,end] codepoint ranges")
    pin.add_argument("--scope",choices=["file","slice"],default="file")
    init = sub.add_parser("init")
    init.add_argument("--db",type=Path,required=True)
    init.add_argument("--record-id",required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("--repo",type=Path,required=True)
    scan.add_argument("--repository-id",required=True)
    scan.add_argument("--pin",type=Path,required=True)
    scan.add_argument("--ref",required=True)
    scan.add_argument("--db",type=Path,required=True)
    scan.add_argument("--record-id",required=True)
    a = p.parse_args()
    if a.command=="pin":
        print(json.dumps(make_pin(a.repo,a.repository_id,a.commit,a.path,json.loads(a.intervals),a.scope),indent=2))
    elif a.command=="init":
        init_sensor(a.db,a.record_id)
    else:
        o = observe(a.repo,a.repository_id,json.loads(a.pin.read_text()),a.ref)
        with Store(a.db) as db:
            entry = persist(db,a.record_id,o)
            with db.read() as r: base = snapshot(r)[0]
        print(json.dumps({"observation":o,"sensor_record":a.record_id,"entry":str(entry),"snapshot":base},indent=2))


if __name__=="__main__":
    main()
