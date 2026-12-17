# experiments/git-file-sensor/span_markers.py
"""Citation span markers in Markdown text: parse them, and rewrite their stamps.

A cited span is delimited by two HTML comments, invisible when rendered:

    <!-- cite ID: RELATION TARGET #STAMP, RELATION TARGET — reason -->text<!-- /cite ID -->

ID is unique within its document. Each citation names a relation, a target
(a test locator, a native record label, or ci:RUN/JOB) and, once affirmed,
a stamp: a hex prefix of the digest the citation was reviewed against.
The reason is required. Markers inside fenced code, code spans and
indented code blocks are text, not markers, so documentation can show
the syntax. Pure text: no Git, no record.
"""
import re

RELATIONS = {"specified-by", "governed-by", "evidence", "proposed-scope", "standing-of", "interpreted-by",
             "executed-by"}
COMMENT = re.compile(r"<!--(.*?)-->", re.S)
OPEN = re.compile(r"\s*cite\s+([A-Za-z0-9][\w./-]*)\s*:(.*)\Z", re.S)
CLOSE = re.compile(r"\s*/cite\s+([A-Za-z0-9][\w./-]*)\s*\Z")
STAMP = re.compile(r"#([0-9a-f]{6,64})\Z")


def mask(text):
    """Blank out code (fences, indented blocks, code spans), keeping every offset."""
    out, fenced, indented, previous_blank = [], None, False, True
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip(" ")
        fence = re.match(r"(`{3,}|~{3,})", stripped) if len(line) - len(stripped) <= 3 else None
        if fenced is not None:
            out.append(re.sub(r"[^\n]", " ", line))
            if fence and fence.group(1)[0] == fenced[0] and len(fence.group(1)) >= len(fenced):
                fenced = None
        elif fence:
            fenced = fence.group(1)
            out.append(re.sub(r"[^\n]", " ", line))
        else:
            indented = bool(line.strip()) and line.startswith(("    ", "\t")) and (previous_blank or indented)
            out.append(re.sub(r"[^\n]", " ", line) if indented else
                       re.sub(r"(`+)(.+?)\1", lambda m: " " * len(m.group(0)), line))
        previous_blank = not line.strip()
    return "".join(out)


def _citations(body):
    """'RELATION TARGET [#STAMP], ...' -> citations, or an error message."""
    result = []
    for part in body.split(","):
        words = part.split()
        if len(words) not in (2, 3) or words[0] not in RELATIONS:
            return None, "expected RELATION TARGET [#STAMP], with a known relation: " + part.strip()
        stamp = None
        if len(words) == 3:
            match = STAMP.match(words[2])
            if not match:
                return None, "a stamp is # and 6-64 lowercase hex digits: " + words[2]
            stamp = match.group(1)
        result.append({"relation": words[0], "target": words[1], "stamp": stamp})
    return result, None


def parse(text):
    """Return (spans, problems). A span: id, interval of the cited text, line, citations, reason, marker."""
    masked = mask(text)
    line_of = lambda offset: text.count("\n", 0, offset) + 1
    spans, problems, pending, seen = [], [], {}, set()
    for m in COMMENT.finditer(masked):
        inner, line = text[m.start(1):m.end(1)], line_of(m.start())
        if (o := OPEN.match(inner)):
            id, rest = o.group(1), o.group(2)
            head, dash, reason = rest.partition(" — ")
            citations, error = _citations(head) if head.strip() else (None, "no citation")
            if not dash or not reason.strip():
                citations, error = None, "a reason is required after ' — '"
            if id in seen:
                problems.append({"kind": "duplicate-span", "line": line, "id": id})
                citations = None
            elif error:
                problems.append({"kind": "malformed-marker", "line": line, "id": id, "error": error})
            seen.add(id)
            pending.setdefault(id, []).append({"id": id, "line": line, "marker": [m.start(), m.end()],
                                               "citations": citations, "reason": reason.strip()})
        elif (c := CLOSE.match(inner)):
            id = c.group(1)
            if not pending.get(id):
                problems.append({"kind": "unopened-close", "line": line, "id": id})
                continue
            span = pending[id].pop()
            if span["citations"] is not None:
                spans.append({**span, "interval": [span["marker"][1], m.start()]})
    for id, left in pending.items():
        problems += [{"kind": "unclosed-span", "line": s["line"], "id": id} for s in left if s["citations"] is not None]
    spans.sort(key=lambda s: s["marker"][0])
    problems.sort(key=lambda p: p["line"])
    return spans, problems


def restamp(text, span, citations):
    """Rewrite one span's open marker with (relation, target, stamp) citations; the reason is kept."""
    body = ", ".join(" ".join([r, t] + (["#" + s] if s else [])) for r, t, s in citations)
    a, b = span["marker"]
    return text[:a] + "<!-- cite " + span["id"] + ": " + body + " — " + span["reason"] + " -->" + text[b:]
