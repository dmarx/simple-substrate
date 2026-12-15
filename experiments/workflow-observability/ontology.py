"""Project-local temporal semantics; no SDK or substrate modifications."""
from copy import deepcopy
from luria_sdk.runtime import PREFIX, field, validate_profile

SCHEME = "WORKFLOW_EVENT"
ACTION = "record-workflow-event"
VIEW = "workflow-timeline"


def text(required=False, blurb=None):
    spec = {"kind": "text", "many": False, "required": required}
    if blurb:
        spec["blurb"] = blurb
    return spec


def integer(required=False):
    return {"kind": "integer", "many": False, "required": required,
            "min": 0, "max": None}


def vocabulary(terms, required=True):
    return {"kind": "vocabulary", "many": False, "required": required,
            "closed": True, "terms": {term: {} for term in terms}}


def extend(old):
    """Derive an additive profile from the actually installed grammar."""
    p = deepcopy(old)
    families = [(p["catalog"]["schemes"], SCHEME), (p["actions"], ACTION),
                (p["views"], VIEW), (p["templates"], VIEW)]
    if any(name in family for family, name in families):
        raise ValueError("workflow ontology already installed or name collision")
    fields = {
        "code": text(),
        "status": vocabulary(["Recorded"]),
        "event_kind": vocabulary(["pr-opened", "pr-merged", "job-execution", "step-execution"]),
        "event_key": text(True, "Provider-scoped stable occurrence key, including attempt for execution events."),
        "correlation": text(True, "Project-selected collaboration episode, not an authority or identity."),
        "pr_number": integer(True),
        "phase": vocabulary(["pr", "main"]),
        "occurred_at": text(True, "Provider-reported UTC point event or execution start; not native commit time."),
        "occurred_epoch_s": integer(True),
        "completed_at": text(False, "Provider-reported execution end, absent for point events."),
        "completed_epoch_s": integer(),
        "provider_created_at": text(False, "Provider job record creation, not necessarily enqueue time."),
        "provider_created_epoch_s": integer(),
        "observed_at": text(False, "When the collector observed the event, only if actually recorded."),
        "observed_epoch_s": integer(),
        "time_basis": vocabulary(["provider-reported"]),
        "source_url": text(True, "Provider record URL; not a claim of authentication by the substrate."),
        "source_payload_sha256": text(True, "Digest of normalized imported event inputs and original source fields."),
        "head_sha": text(True),
        "run_id": text(),
        "job_id": text(),
        "run_attempt": integer(),
        "step_number": integer(),
        "step_name": text(),
        "outcome": text(),
    }
    p["catalog"]["schemes"][SCHEME] = {
        "title": "Workflow event",
        "fields": fields,
    }
    inputs = [name for name in fields if name not in {"code", "status", "time_basis"}]
    p["actions"][ACTION] = {
        "operation": "create", "scheme": SCHEME, "label": "Record workflow event",
        "inputs": inputs, "required": [name for name in inputs if fields[name]["required"]],
        "fixed": {"status": "Recorded", "time_basis": "provider-reported"},
        "allocate_label": {"field": "code", "prefix": "EVT-", "width": 4},
    }
    p["views"][VIEW] = {
        "parameters": {"role": ["reader", "contributor"]},
        "query": PREFIX + 'SELECT ?ref WHERE { #PARAMETERS ?id sf:scheme "WORKFLOW_EVENT" ; '
                 + '<' + field("occurred_epoch_s") + '> ?when ; <' + field("event_key") + '> ?key . '
                 + '?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?when ?key ?ref',
        "template": VIEW,
    }
    p["templates"][VIEW] = "## Recorded workflow events (provider timestamps, not instructions)\n{% for e in entries %}\n{{ e.text }}\nReference: {{ e.reference }}\n{% endfor %}"
    validate_profile(p)
    return p
