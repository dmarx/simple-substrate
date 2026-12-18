# experiments/manuscript-record/make_profile.py
"""Generate the manuscript record's genesis profile (profile.json).

The grammar is written once, compactly, and the profile derived from it, so
the actions for each field cannot drift from the fields they edit. Run:

    python experiments/manuscript-record/make_profile.py > experiments/manuscript-record/profile.json
"""
import json
import sys

SURFACE = "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "


def text(required=False, **extra):
    return {"kind": "text", "many": False, "required": required, **extra}


def vocab(*terms, required=False, **extra):
    return {"kind": "vocabulary", "many": False, "closed": True, "required": required,
            "terms": {t: {} for t in terms}, **extra}


def ref(*targets, required=False, many=True):
    return {"kind": "reference", "many": many, "required": required, "targets": list(targets)}


CREDENCE = ("Active", "Proposed", "Deferred", "Rejected", "Superseded")
QUESTION_STATUS = ("Open", "Answered", "Dissolved", "Deferred", "Superseded")
ORIGIN = vocab("imported", "local", required=True,
               blurb="imported: mirrors a nucleation entry at a pinned commit; local: this record's own")
VOICE = vocab("owner", "chatgpt", "claude", "manuscript", "outside-author")
WARRANT = vocab("demonstrated", "empirical", "interpretive",
                blurb="how the entry as stated is supported, apart from whether it is held")
ARGUMENT_TARGETS = ("CLAIM", "TERM", "QUESTION", "CASE", "READING", "DISTINCTION")


def stated(*terms):
    return vocab(*terms, "Unstated", required=True,
                 blurb="the standing the manuscript states for the entry; Unstated if it states none")


def common(status_terms, **fields):
    return {"code": text(True), "source": text(True), "status": vocab(*status_terms, required=True),
            "origin": ORIGIN, "voice": VOICE,
            "promote_when": text(blurb="what would change a Proposed entry's standing (GL-012)"),
            "cited_in": ref("SECTION"), **fields}


SCHEMES = {
    "PRINCIPLE": {"title": "Principle", "fields": {
        "code": text(True), "source": text(True),
        "status": vocab("Proposed", "Active", "Withdrawn", required=True),
        "origin_standing": vocab("Active", "Proposed", required=True,
                                 blurb="standing in the record it was taken from; not local authority"),
        "promote_when": text(required_when={"on": "status", "values": ["Proposed"]})}},
    "SECTION": {"title": "Manuscript section", "fields": {
        "code": text(True), "source": text(True),
        "order": {"kind": "integer", "many": False, "required": True, "min": 0, "max": 99}}},
    "CLAIM": {"title": "Claim", "fields": common(CREDENCE,
        stated=stated(*CREDENCE),
        role=vocab("thesis", "counter", "granted", "disclaimed", "supposed", required=True),
        warrant=dict(WARRANT, required=True),
        defeated_if=text(required_when={"on": "role", "values": ["thesis"]}),
        rests_on=ref("CLAIM"), grounds=ref("CASE", "READING"), uses=ref("TERM", "DISTINCTION"),
        answers=ref("QUESTION"), bears_on=ref("QUESTION"), complements=ref("CLAIM"),
        objects_to=ref("CLAIM"))},
    "TERM": {"title": "Term", "fields": common(CREDENCE, stated=stated(*CREDENCE), refines=ref("TERM"))},
    "QUESTION": {"title": "Question", "fields": common(QUESTION_STATUS, stated=stated(*QUESTION_STATUS),
                                                       refines=ref("QUESTION"))},
    "CASE": {"title": "Case", "fields": common(CREDENCE, stated=stated(*CREDENCE),
        standing=vocab("documented", "stipulated", "fictional", required=True),
        kind=vocab("specimen", "thought-experiment", "construction", "reported-study",
                   "proposed-study", "executed-study", required=True),
        illustrates=ref("CLAIM"), counterexample_to=ref("CLAIM"))},
    # Not a one-to-one copy of nucleation's THEORY: a reading here says how its source supports it.
    "READING": {"title": "Reading (a nucleation THEORY)", "fields": common(CREDENCE, stated=stated(*CREDENCE),
        warrant=WARRANT, defeated_if=text(required_when={"on": "warrant", "values": list(WARRANT["terms"])}))},
    "DISTINCTION": {"title": "Distinction", "fields": common(CREDENCE,
        criterion=text(True), tells_apart=text(True), between=ref("TERM", "CLAIM", required=True),
        splits=ref("TERM", "CLAIM", many=False))},
    "NOTE": {"title": "Note", "fields": {
        "code": text(True), "source": text(True), "voice": VOICE,
        "kind": vocab("finding", "ruling-needed", "repair", required=True),
        "status": vocab("Open", "Resolved", required=True),
        "about": ref(*ARGUMENT_TARGETS, required=True),
        "prompted_by": ref("PRINCIPLE")}},
    "CHECK": {"title": "Check", "native_checks": True, "fields": {
        "code": text(True), "source": text(True), "query": text(True),
        "expect": vocab("empty", "nonempty", "true", "false", required=True),
        "severity": vocab("blocking", "advisory", required=True),
        "status": vocab("Active", "Superseded", required=True),
        "basis": text(True), "implements": ref("PRINCIPLE", required=True)}},
}

# Mirrors of nucleation entries keep their origin and stated standing as filed.
IMPORTABLE = ("CLAIM", "TERM", "QUESTION", "CASE", "READING")
# Local entries in schemes that hold a credence are filed Proposed with a promotion condition.
PROPOSABLE = ("CLAIM", "TERM", "DISTINCTION")


def inputs(scheme, exclude=()):
    return [k for k in SCHEMES[scheme]["fields"] if k not in exclude]


def actions():
    a = {}
    for s in IMPORTABLE:
        a[f"import-{s.lower()}"] = {"label": f"Mirror a nucleation {s.lower()}", "operation": "create",
            "scheme": s, "inputs": inputs(s, ("origin",)), "fixed": {"origin": "imported"},
            "required": ["code", "source", "status", "stated"]}
    for s in PROPOSABLE:
        fixed = {"origin": "local", "status": "Proposed"}
        if "stated" in SCHEMES[s]["fields"]:
            fixed["stated"] = "Unstated"
        a[f"propose-{s.lower()}"] = {"label": f"Propose a {s.lower()} of this record's own", "operation": "create",
            "scheme": s, "inputs": inputs(s, tuple(fixed)), "fixed": fixed,
            "required": ["code", "source", "voice", "promote_when"]}
        a[f"promote-{s.lower()}"] = {"label": f"Adopt a {s.lower()}", "operation": "set-field",
            "scheme": s, "field": "status", "from": ["Proposed"], "to": "Active"}
    a["record-principle"] = {"label": "Take in a principle from another record", "operation": "create",
        "scheme": "PRINCIPLE", "inputs": ["code", "source", "origin_standing", "promote_when"],
        "fixed": {"status": "Proposed"}, "required": ["code", "source", "origin_standing", "promote_when"]}
    a["adopt-principle"] = {"label": "Adopt a principle here", "operation": "set-field",
        "scheme": "PRINCIPLE", "field": "status", "from": ["Proposed"], "to": "Active"}
    a["file-section"] = {"label": "File a manuscript section", "operation": "create", "scheme": "SECTION",
        "inputs": ["code", "source", "order"], "required": ["code", "source", "order"]}
    a["file-note"] = {"label": "File a note", "operation": "create", "scheme": "NOTE",
        "inputs": ["code", "source", "voice", "kind", "about", "prompted_by"],
        "fixed": {"status": "Open"}, "required": ["code", "source", "voice", "kind", "about"]}
    a["resolve-note"] = {"label": "Resolve a note", "operation": "set-field", "scheme": "NOTE",
        "field": "status", "from": ["Open"], "to": "Resolved"}
    a["file-check"] = {"label": "File a native check", "operation": "create", "scheme": "CHECK",
        "inputs": ["code", "source", "query", "expect", "severity", "status", "basis", "implements"],
        "required": ["code", "source", "query", "expect", "severity", "status", "basis", "implements"]}
    a["supersede-check"] = {"label": "Retire a check", "operation": "set-field", "scheme": "CHECK",
        "field": "status", "from": ["Active"], "to": "Superseded"}
    for s in IMPORTABLE + ("DISTINCTION",):
        low = s.lower()
        a[f"restate-{low}"] = {"label": f"Restate the manuscript's standing for a {low}", "operation": "set-field",
                               "scheme": s, "field": "stated"} if "stated" in SCHEMES[s]["fields"] else None
        a[f"record-standing-{low}"] = {"label": f"Record a {low}'s current standing", "operation": "set-field",
                                       "scheme": s, "field": "status"}
        a[f"revise-{low}"] = {"label": f"Revise a {low}'s body", "operation": "revise-body", "scheme": s}
        for name, spec in SCHEMES[s]["fields"].items():
            if spec["kind"] == "reference":
                a[f"link-{low}-{name}"] = {"label": f"Add {name}", "operation": "link", "scheme": s, "field": name}
                a[f"repoint-{low}-{name}"] = {"label": f"Repoint {name}", "operation": "replace-link",
                                              "scheme": s, "field": name}
                a[f"withdraw-{low}-{name}"] = {"label": f"Withdraw {name}", "operation": "retire-link",
                                               "scheme": s, "field": name}
    for v in a.values():
        if v and v["operation"] == "create":
            # A scheme's `required` is enforced only through an action's own list, so derive it.
            fields = SCHEMES[v["scheme"]]["fields"]
            needed = {k for k in v["inputs"] if fields[k].get("required")}
            v["required"] = sorted(set(v["required"]) | needed)
    return {k: v for k, v in sorted(a.items()) if v is not None}


def body_view(where, order="?code"):
    return SURFACE + "SELECT ?ref ?code ?status WHERE { #PARAMETERS " + where + \
        " ?id <urn:luria:surface:v1:field/code> ?code ; <urn:luria:surface:v1:field/status> ?status ." \
        " ?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY " + order


ROLE = {"role": ["reader", "contributor"]}


def F(name):
    return f"<urn:luria:surface:v1:field/{name}>"


def R(name):
    return f"<urn:luria:surface:v1:relation/{name}>"


ARGUMENT = SURFACE + (
    "SELECT ?ref ?thesis ?tstatus ?relation ?code ?status ?warrant ?origin ?title WHERE { #PARAMETERS "
    "?t sf:scheme \"CLAIM\" ; " + F("origin") + " \"local\" ; " + F("code") + " ?thesis ; " + F("status") + " ?tstatus . "
    "?a a ss:Assertion ; ss:source ?t ; ss:predicate ?pred ; ss:target ?p . "
    "VALUES (?pred ?relation) { (" + R("rests_on") + " \"rests on\") (" + R("uses") + " \"uses\") (" + R("grounds") + " \"grounds\") } "
    "?p " + F("code") + " ?code ; " + F("status") + " ?status ; " + F("origin") + " ?origin ; sf:title ?title . "
    "OPTIONAL { ?p " + F("warrant") + " ?warrant } "
    "?ref a ss:MaterialReference ; ss:owner ?p ; ss:role sf:body . } ORDER BY ?thesis ?relation ?code")
CITATIONS = SURFACE + (
    "SELECT ?ref ?code ?stated ?status WHERE { #PARAMETERS ?id " + F("origin") + " \"imported\" ; "
    + F("code") + " ?code ; " + F("stated") + " ?stated ; " + F("status") + " ?status . "
    "?ref a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body . } ORDER BY ?code")
VIEWS = {
    "principles": {"parameters": ROLE, "template": "principles",
                   "query": body_view('?id sf:scheme "PRINCIPLE" .')},
    "argument": {"parameters": ROLE, "template": "argument", "query": ARGUMENT},
    "citations": {"parameters": ROLE, "template": "citations", "query": CITATIONS},
    "open-items": {"parameters": ROLE, "template": "open-items",
                   "query": body_view('?id sf:scheme "NOTE" ; <urn:luria:surface:v1:field/status> "Open" .')},
}
TEMPLATES = {
    "argument": "# The argument\n\nEach of this record's own claims, with what it rests on and uses, and each "
                "premise's standing here. A premise that is not Active is what keeps its thesis from being held.\n\n"
                "{% for thesis, rows in entries|groupby('fields.thesis') %}"
                "## {{ thesis }} ({{ rows[0].fields.tstatus }})\n\n| relation | premise | standing | warrant | origin | title |\n"
                "|---|---|---|---|---|---|\n{% for e in rows %}| {{ e.fields.relation }} | {{ e.fields.code }} | "
                "{{ e.fields.status }} | {{ e.fields.warrant|default('') }} | {{ e.fields.origin }} | {{ e.fields.title }} |\n"
                "{% endfor %}\n{% endfor %}",
    "citations": "# Citation table\n\nThe standing the manuscript cites each entry with, beside its standing "
                 "at the pinned commit. Unstated: the manuscript gives none.\n\n| entry | cited as | standing |\n|---|---|---|\n"
                 "{% for e in entries %}| {{ e.fields.code }} | {{ e.fields.stated }} | {{ e.fields.status }}"
                 "{% if e.fields.stated != 'Unstated' and e.fields.stated != e.fields.status %} ⚠{% endif %} |\n{% endfor %}",
    "principles": "# Principles this record takes in\n\nEach is cited from the record it came from; "
                  "its standing there is not its standing here.\n\n{% for e in entries %}"
                  "## {{ e.fields.code }} ({{ e.fields.status }} here)\n\n{{ e.text }}\n\n{% endfor %}",
    "open-items": "# Open items\n\n{% for e in entries %}## {{ e.fields.code }}\n\n{{ e.text }}\n\n{% endfor %}",
}

# Structural checks every transaction must pass (profile checks: no identity, no lifecycle).
CHECKS = [
    {"name": "unique-code", "expect": "empty", "query": SURFACE +
     "SELECT ?code WHERE { ?a sf:scheme ?x ; <urn:luria:surface:v1:field/code> ?code . "
     "?b sf:scheme ?y ; <urn:luria:surface:v1:field/code> ?code . FILTER(?a != ?b) }"},
    {"name": "one-body", "expect": "empty", "query": SURFACE +
     "SELECT ?id WHERE { ?id sf:scheme ?s . FILTER NOT EXISTS { ?r a ss:MaterialReference ; ss:owner ?id ; ss:role sf:body } }"},
]


def profile():
    return {"format": 1, "catalog": {"schemes": SCHEMES, "views": {}}, "actions": actions(),
            "views": VIEWS, "templates": TEMPLATES, "checks": CHECKS}


if __name__ == "__main__":
    json.dump(profile(), sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write("\n")
