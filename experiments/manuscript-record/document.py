# experiments/manuscript-record/document.py
"""Phase 1: take in principles, then document the manuscript and its argument as it stands.

Nothing here judges the argument. Imported entries mirror nucleation at the
pinned commit, with the standing the manuscript states for each beside the
standing nucleation gives it. The manuscript's own theses (§1.2) are filed as
this record's claims in the manuscript's voice, resting where §1.2 says they
rest.
"""
from loguru import logger

from make_profile import SCHEMES

PROJECT_RECORD = "simple-substrate project-record@G457 (head 7cee5468-f6fa-50e9-85c9-8d8e0551ca49)"

# Taken from the project record (docs: project-record/baseline/CONTEXT.md), with how each applies here.
PRINCIPLES = [
    ("DP-006", "0a2d01bd-8b09-53d4-b2ce-5f06b0add5ec", "Active", "Keep distinctions that can disagree",
     "Separate assertions when their standing, identity, rationale, or lifetime can diverge.",
     "A term or claim that carries two senses the argument could need separately is split into "
     "entries bound by a DISTINCTION, and the argument relies on the sense it uses."),
    ("DP-007", "3215b26f-4287-505a-8429-1e09abcae2b6", "Proposed", "Origin, evidence, and implementation are different",
     "Distinguish where an idea came from, what tests or observations support it, and which code currently manifests it.",
     "Voice (who said it), warrant (how it is supported) and standing (whether it is held) are separate fields, "
     "and an empirical premise is not held on the strength of who proposed it."),
    ("DP-008", "431400b3-1671-5073-9360-fcd297139f9b", "Active", "Accept only checks that reject the counterfeit",
     "Deliberately break a new guard and verify that it catches.",
     "Every check filed here is fired on a sabotaged state in the experiment's tests before it is relied on."),
    ("DP-010", "000dbc8e-8ff8-5fe0-be2c-49e8484ecfae", "Proposed", "Absence is observable",
     "Never conflate no work, no result, not evaluated, or unavailable.",
     "A relation whose other end the manuscript does not cite is counted in the import, not dropped; "
     "'Unstated' is a standing the manuscript can give, distinct from a stale one."),
    ("DP-014", "4c5340af-6e53-504c-b0e2-3e7c254a0a40", "Proposed", "Filing is not endorsement",
     "Record a credible question, rejected alternative, unresolved assignment or observation without declaring it correct.",
     "This record's own entries are filed Proposed; an Active claim rests only on Active claims, and choices "
     "that are the owner's are filed as rulings needed, not made."),
    ("GL-012", "4bac649c-543a-5695-8610-f03f21e53036", "Proposed", "Proposals state their promotion condition",
     "A Proposed or Deferred entry identifies the evidence or review that could change its standing.",
     "Every local Proposed entry carries promote_when."),
    ("GL-014", "2bf150c8-78b1-5bcf-bc2a-a1aa7619e7e5", "Proposed", "Pilot before sweeping",
     "Apply a change of form to a small sample, have the owner review it, and only then sweep the rest.",
     "Splitting an entry into senses is a change of form: it is piloted here on two entries and not swept."),
    ("GL-016", "12391db1-e6bf-5208-b92e-05ce4a994894", "Proposed", "Attribute corrections",
     "Identify what is being corrected, attribute the insight or evidence that prompted the correction, "
     "and preserve the grounds for the revised understanding.",
     "Each repair files a note naming what it corrects, what prompted it and the principle it applies; "
     "superseded wording is revised with history, not overwritten."),
    ("GL-017", "2d7c7ab1-39d7-5635-9226-0068995ff465", "Proposed", "Use identities for references; pin what you rely on",
     "Pin the relevant revision or captured realization when the exact state matters.",
     "Imported entries cite nucleation at one commit; a standing the manuscript states is checked against "
     "the pinned state, and a stale one is restated."),
]

# The manuscript's own theses (§1.2), in its voice, resting where §1.2 rests them.
THESES = [
    ("GP-1", "Regulation governs possibility, not only conduct",
     "A regulation constrains conduct, but what its demands secure is outcomes. A hard constraint added to a "
     "fixed model of an ecosystem can only shrink what its demands can jointly achieve, so a regulation relieves "
     "a conflict among fixed demands only by changing the dynamics. Its integrating form: regulation is "
     "generative, stabilizing or reflexive.",
     "demonstrated", ["CLAIM-582", "CLAIM-1121", "CLAIM-1131", "CLAIM-1173"], [],
     "A regulation that relieves a conflict among fixed demands at fixed dynamics, or a showing that the "
     "generative, stabilizing and reflexive distinction adds nothing to CLAIM-1121 and CLAIM-025."),
    ("GP-2", "Identity is selective conservation, and its right degree depends on the timescales of the demands",
     "An organization keeps its identity by conserving some relations across disturbance while letting others "
     "change. Identity stabilization can be read as temporal filtering, and neither the slowest nor the fastest "
     "adaptation is optimal in general. It answers the owner's thesis that identity stabilization and "
     "adaptability are in tension.",
     "interpretive", ["CLAIM-1152", "CLAIM-1010", "CLAIM-1051", "CLAIM-1192", "CLAIM-1084", "CLAIM-1104",
                      "CLAIM-1066", "CLAIM-1135", "CLAIM-1144"], [],
     "A class of demands whose appropriate degree of conservation is the same whatever their timescales, or "
     "an organization whose identity is kept without conserving any relation across disturbance."),
    ("GP-3", "What adaptive governance must maintain is the viability of its readiness to reorganize",
     "Keeping a regime working and keeping the capacity to govern among regimes are different achievements. "
     "Adaptive governance must keep the organization in the viability kernel of reorganization readiness: "
     "the states from which, after any declared contingency, an affordable route to a viable alternative stays "
     "available along a maintained trajectory.",
     "interpretive", ["CLAIM-099", "CLAIM-025", "CLAIM-079", "CLAIM-414", "CLAIM-577"], ["TERM-167"],
     "A state ready now whose readiness ordinary operation always keeps, so that current adequacy and "
     "readiness never come apart; or a regime whose capacity to reorganize is never in question."),
]
HEADLINE = ("GP-0", "Regulation governs possibility through the temporal organization of an ecosystem's responses",
            "The paper's headline, which it says is no firmer than its weakest part: regulation is to be judged by "
            "what it keeps attainable, sustainable and revisable, and that is a question about time.",
            "A failure of any of GP-1, GP-2 or GP-3.")


def principles(file):
    for code, uuid, origin, title, quote, use in PRINCIPLES:
        body = f"**{title}**\n\n> {quote}\n\nHere: {use}\n\nTaken from {code} ({uuid}), {origin} there."
        file(code, "record-principle", {"title": title, "body": body, "code": code,
             "source": f"{PROJECT_RECORD}: {code} {uuid}", "origin_standing": origin,
             "promote_when": "The owner adopts it for this record."}, f"Take in {code} from the project record")


def parts(file, data):
    for s in data["sections"]:
        file(f"part-{s['key']}", "file-section", {"title": s["title"], "body": f"{s['title']} ({s['file']})",
             "code": f"P{s['key']}", "source": s["source"], "order": s["order"]},
             f"File manuscript part {s['key']}")


BATCH = 40


def batched(file, items, what):
    """File `items` in bounded transactions, logging progress (size and memory stay bounded)."""
    import resource
    import time
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        t = time.monotonic()
        file.batch(chunk, f"{what} ({start + 1}–{start + len(chunk)} of {len(items)})")
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
        logger.info(f"{what}: {start + len(chunk)}/{len(items)} in {time.monotonic() - t:.2f}s, max RSS {rss} MB")


def link_rounds(links):
    """Split links into rounds holding at most one link per source and field."""
    rounds = []
    for item in links:
        source, field = item[2]["source"], item[1]
        for r in rounds:
            if (source, field) not in r[0]:
                r[0].add((source, field))
                r[1].append(item)
                break
        else:
            rounds.append(({(source, field)}, [item]))
    return [r[1] for r in rounds]


def entries(file, data):
    creates, links = [], []
    for e in data["entries"]:
        declared = SCHEMES[e["scheme"]]["fields"]
        f = {k: v for k, v in e["fields"].items()
             if k in declared and (k != "promote_when" or e["fields"]["status"] == "Proposed")}
        inputs = {"title": e["title"], "body": f"**{e['title']}**\n\n{e['body']}\n\nMirrored from {e['source']}.",
                  "code": e["key"], "source": e["source"], "cited_in": [f"part-{k}" for k in e["cited_in"]], **f}
        creates.append((e["key"], f"import-{e['scheme'].lower()}", inputs,
                        f"Mirror {e['key']} at the pinned commit", ("cited_in",)))
        for field, targets in sorted(e["links"].items()):
            for t in targets:
                links.append((f"{e['key']}/{field}/{t}", f"link-{e['scheme'].lower()}-{field}",
                              {"source": e["key"], "target": t}, f"Mirror {e['key']} {field} {t}",
                              ("source", "target")))
    batched(file, creates, "Mirror the cited entries")
    for i, round_ in enumerate(link_rounds(links), 1):
        batched(file, round_, f"Mirror their relations, round {i}")


def theses(file):
    for code, title, statement, warrant, rests, uses, defeat in THESES:
        file(code, "propose-claim", {"title": title, "body": f"**{title}**\n\n{statement}\n\n(The manuscript, §1.2.)",
             "code": code, "source": "manuscript §1.2", "voice": "manuscript", "role": "thesis", "warrant": warrant,
             "defeated_if": defeat, "rests_on": rests, **({"uses": uses} if uses else {}),
             "cited_in": ["part-00"], "promote_when": "Its premises are Active and the owner adopts the thesis."},
             f"File the manuscript's thesis {code}", resolve=("rests_on", "uses", "cited_in"))
    code, title, statement, defeat = HEADLINE
    file(code, "propose-claim", {"title": title, "body": f"**{title}**\n\n{statement}\n\n(The manuscript, §1.2.)",
         "code": code, "source": "manuscript §1.2", "voice": "manuscript", "role": "thesis",
         "warrant": "interpretive", "defeated_if": defeat, "rests_on": ["GP-1", "GP-2", "GP-3"],
         "cited_in": ["part-00", "part-09"], "promote_when": "GP-1, GP-2 and GP-3 are Active."},
         "File the manuscript's headline", resolve=("rests_on", "cited_in"))


def run(file, data):
    principles(file)
    parts(file, data)
    entries(file, data)
    theses(file)
