# experiments/manuscript-record/strengthen.py
"""Phase 2: use the record's own machinery to clean up and strengthen the argument.

1. File native checks, each implementing a principle the record took in.
2. Observe what they find in the documented argument (results["before"]).
3. Repair: restate stale citations; split two entries whose senses the
   argument needs apart (piloted on two, not swept: GL-014); make the
   premise behind CLAIM-1173's admission explicit. Each repair files a note
   attributing it (GL-016), and choices that are the owner's are filed as
   rulings needed, not made (DP-014).
4. Observe again; build.py records the final check results.
"""
from pathlib import Path

from filing import body, cli, live_assertion, observe

PIN = "nucleation@056697d3d7fda44760b373104cb7ac4fb6febfe3"
SELF = "this record (Claude, 2026-12-18)"
S = "PREFIX ss: <urn:simple-substrate:v3:> PREFIX sf: <urn:luria:surface:v1:> "


def F(name):
    return f"<urn:luria:surface:v1:field/{name}>"


def R(name):
    return f"<urn:luria:surface:v1:relation/{name}>"


def live(source, rel, target):
    return f"?{rel}_a a ss:Assertion ; ss:source ?{source} ; ss:predicate {R(rel)} ; ss:target ?{target} . "


CHECKS = [
    ("K-1", "Citations state the standing the pinned record gives", "advisory", "GL-017",
     S + "SELECT ?code ?stated ?status WHERE { ?id " + F("origin") + ' "imported" ; ' + F("code") + " ?code ; "
     + F("stated") + " ?stated ; " + F("status") + ' ?status . FILTER(?stated != "Unstated" && ?stated != ?status) }',
     "A manuscript that cites an entry as Proposed when the record holds it Active misreports its own firmness."),
    ("K-2", "An Active claim rests only on Active claims", "blocking", "DP-014",
     S + "SELECT ?c ?p WHERE { ?c sf:scheme \"CLAIM\" ; " + F("status") + ' "Active" . ' + live("c", "rests_on", "p")
     + "?p " + F("status") + ' ?ps . FILTER(?ps != "Active") }',
     "Adopting a claim adopts what it could not stand without; a filed premise is not a held one."),
    ("K-3", "This record's own claims rely on a sense, not on an entry a distinction splits", "blocking", "DP-006",
     S + "SELECT ?c ?x WHERE { ?c sf:scheme \"CLAIM\" ; " + F("origin") + ' "local" . '
     "?a a ss:Assertion ; ss:source ?c ; ss:predicate ?rel ; ss:target ?x . "
     "FILTER(?rel IN (" + R("rests_on") + ", " + R("uses") + ")) "
     "?d sf:scheme \"DISTINCTION\" ; " + F("status") + " ?ds . " + live("d", "splits", "x")
     + 'FILTER(?ds != "Rejected") }',
     "Once the record separates the senses of an entry, an argument resting on the undivided entry is ambiguous "
     "again; it must say which sense it uses."),
    ("K-4", "Rulings waiting on the owner", "advisory", "DP-014",
     S + "SELECT ?code WHERE { ?n sf:scheme \"NOTE\" ; " + F("kind") + ' "ruling-needed" ; ' + F("status")
     + ' "Open" ; ' + F("code") + " ?code }",
     "A choice that is the owner's is visible until the owner makes it."),
    ("K-5", "No empirical premise of this record's argument stands without grounds", "advisory", "DP-007",
     S + "SELECT ?thesis ?code WHERE { ?c sf:scheme \"CLAIM\" ; " + F("origin") + ' "local" ; ' + F("code")
     + " ?thesis . " + live("c", "rests_on", "p") + "?p " + F("warrant") + ' "empirical" ; ' + F("code") + " ?code . "
     "FILTER NOT EXISTS { ?g a ss:Assertion ; ss:source ?p ; ss:predicate " + R("grounds") + " } "
     "FILTER NOT EXISTS { ?r a ss:Assertion ; ss:source ?p ; ss:predicate " + R("rests_on") + " } }",
     "Who proposed an empirical premise is no evidence for it; until a case or reading grounds it, the "
     "argument that rests on it is conditional on it."),
]


def checks(file):
    for code, title, severity, principle, query, basis in CHECKS:
        file(code, "file-check", {"title": title, "body": f"**{title}**\n\n{basis}\n\nImplements {principle}.",
             "code": code, "source": SELF, "query": query, "expect": "empty", "severity": severity,
             "status": "Active", "basis": basis, "implements": [principle]},
             f"File check {code} ({principle})", resolve=("implements",))


def note(file, code, kind, about, text, prompted_by, title):
    file(code, "file-note", {"title": title, "body": f"**{title}**\n\n{text}", "code": code, "source": SELF,
         "voice": "claude", "kind": kind, "about": about, "prompted_by": prompted_by},
         f"Note {code}: {title}", resolve=("about", "prompted_by"))


def restate(file, data):
    stale = [e for e in data["entries"] if e["fields"]["stated"] not in ("Unstated", e["fields"]["status"])]
    note(file, "N-1", "repair", [e["key"] for e in stale],
         f"The manuscript cites {len(stale)} entries with a standing they no longer have at the pinned commit "
         "(K-1). Every one changed standing at nucleation's reviews of 2026-12-07 (72) and 2026-12-08 (8), under its "
         "ADR-187, after the manuscript's last refresh of 2026-11-25. Each is restated here to its pinned standing, so the "
         "manuscript as this record renders it (the citations view) cites them as held. The manuscript's prose "
         "in nucleation is not edited by this record: its §1.2 firmness paragraph, which calls the integrating "
         "theses Proposed, needs the refresh its write-manuscript skill describes.",
         ["GL-017", "GL-016"], "Citations restated to the pinned standings")
    file.batch([(f"{e['key']}/restated", f"restate-{e['scheme'].lower()}",
                 {"entry": e["key"], "value": e["fields"]["status"]},
                 f"Restate {e['key']}: cited {e['fields']['stated']}, held {e['fields']['status']}", ("entry",))
                for e in stale], f"Restate {len(stale)} citations to their pinned standing (N-1)")
    file("N-1/resolved", "resolve-note", {"entry": "N-1"}, "Resolve N-1: citations restated", resolve=("entry",))


def split_tension(file):
    """CLAIM-1144: two readings of "inherent" that the argument must not run together (DP-006)."""
    src = f"{PIN}:record/claims.d/CLAIM-1144.md (Readings)"
    file("C-1144S", "propose-claim", {"title": "Stabilizing identity always costs adaptability",
         "body": "**Stabilizing identity always costs adaptability.**\n\nThe strong reading of the owner's U20 "
         "(\"the inherent tension between identity stabilization and adaptability\"), as the filing assistant "
         "read it in CLAIM-1144. A38 rejects it: \"The tension becomes more interesting if we avoid treating "
         "identity and adaptability as opposing objectives\", and its §5 gives cases where stabilization makes "
         "fast response possible.", "code": "C-1144S", "source": src, "voice": "claude", "role": "supposed",
         "warrant": "interpretive", "promote_when": "The owner says this is what U20 meant, and A38 §5's cases are "
         "answered."}, "Split CLAIM-1144: the strong reading")
    file("C-1144W", "propose-claim", {"title": "Identity stabilization and adaptability always bear on each other",
         "body": "**Identity stabilization and adaptability always bear on each other and must be managed "
         "together, and the appropriate response to a demand depends on its timescale.**\n\nThe weak reading of "
         "the owner's U20 in CLAIM-1144, the one A38 keeps and the manuscript restates (CLAIM-1144, note of "
         "2026-11-23). It is what GP-2 answers.", "code": "C-1144W", "source": src, "voice": "claude",
         "role": "thesis", "warrant": "interpretive", "defeated_if": "An organization with an identity in the "
         "record's sense (CLAIM-287) whose adaptation never bears on what preserves it; or a class of demands whose "
         "appropriate response is the same whatever their deadline and horizon.", "complements": ["CLAIM-1104"],
         "promote_when": "The owner confirms this is the reading of U20 the argument should answer (N-2)."},
         "Split CLAIM-1144: the weak reading", resolve=("complements",))
    file("CLAIM-1104/objects_to/C-1144S", "link-claim-objects_to", {"source": "CLAIM-1104", "target": "C-1144S"},
         "A38's answer (CLAIM-1104) objects to the strong reading", resolve=("source", "target"))
    file("GP-2/rests_on/C-1144W", "repoint-claim-rests_on",
         {"assertion": str(live_assertion(file, "GP-2", "rests_on", "CLAIM-1144")), "target": "C-1144W"},
         "GP-2 answers the weak reading, not the undivided claim (repointed before D-1 splits it, or K-3 refuses D-1)", resolve=("target",))
    file("D-1", "propose-distinction", {"title": "Strong and weak readings of the identity–adaptability tension",
         "body": "**Strong and weak readings of the identity–adaptability tension.**\n\nCLAIM-1144 holds both "
         "readings of \"inherent\" and the owner has not ruled between them. They make different predictions, so "
         "they are separate entries.", "code": "D-1", "source": src, "voice": "claude",
         "criterion": "Whether stabilizing identity always makes some later demanded change slower or costlier "
         "(strong), or only always bears on adaptation, for better or worse (weak).",
         "tells_apart": "An organization whose identity-preserving constraints make a demanded change faster "
         "(A38 §5's cases): the strong reading fails on it and the weak holds.",
         "between": ["C-1144S", "C-1144W"], "splits": "CLAIM-1144",
         "promote_when": "The owner rules on N-2."}, "Distinguish the readings of CLAIM-1144",
         resolve=("between", "splits"))
    ref, text = body(file, "GP-2")
    file("GP-2/body-1", "revise-claim", {"entry": "GP-2", "reference": str(ref), "body": text.replace(
         "It answers the owner's thesis that identity stabilization and adaptability are in tension.",
         "It answers the owner's thesis that identity stabilization and adaptability are in tension, on its weak "
         "reading (C-1144W): the two always bear on each other, not that one always costs the other.")},
         "Revise GP-2 to name the reading it answers (GL-016: prompted by D-1)", resolve=("entry",))
    note(file, "N-2", "ruling-needed", ["CLAIM-1144", "C-1144S", "C-1144W"],
         "Which reading of \"inherent\" did U20 mean? The argument now rests on the weak reading (GP-2 on "
         "C-1144W), which A38 keeps and the manuscript already restates. If the strong reading is the owner's, "
         "GP-2 does not answer it but objects to it, and A38 §5's cases are the objection.",
         ["DP-006", "DP-014"], "Owner's ruling: which reading of U20")


def split_kernel(file):
    """TERM-167: the kernel under the policy followed, or under admissible revisions of it (DP-006)."""
    src = f"{PIN}:record/terms.d/TERM-167.md (note of 2026-11-23, GA2)"
    for code, title, text in (
        ("T-Vpi", "reorganization viability kernel under the policy followed (V_π)",
         "TERM-167's kernel when the augmented dynamics admit only the evolutions of the closed loop under the "
         "policy the arrangement actually follows. A state is in it when that policy keeps it in M indefinitely."),
        ("T-Vadm", "reorganization viability kernel under admissible revisions of policy (V_adm)",
         "TERM-167's kernel when the augmented dynamics admit every evolution an admissible revision of policy "
         "produces, such as a drill at a transition's threshold or a floor under the budget.")):
        file(code, "propose-term", {"title": title, "body": f"**{title}**\n\n{text}", "code": code, "source": src,
             "voice": "claude", "refines": ["TERM-167"],
             "promote_when": "The owner rules on N-3, or TERM-167 is revised to carry both kernels."},
             f"Split TERM-167: {code}", resolve=("refines",))
    file("GP-3/uses/T-Vpi", "repoint-claim-uses",
         {"assertion": str(live_assertion(file, "GP-3", "uses", "TERM-167")), "target": "T-Vpi"},
         "GP-3's separating case holds for V_π only (repointed before D-2 splits TERM-167, or K-3 refuses D-2)", resolve=("target",))
    file("D-2", "propose-distinction", {"title": "The kernel under the policy followed and under admissible revisions",
         "body": "**The kernel under the policy followed and under admissible revisions.**\n\nA viability kernel "
         "can only grow when more evolutions are admitted, so V_π ⊆ V_adm ⊆ M. GP-3's separating case holds for "
         "V_π only (TERM-167, note of 2026-11-23).", "code": "D-2", "source": src, "voice": "claude",
         "criterion": "Which evolutions the augmented dynamics admit: the closed loop under the followed policy, or "
         "every evolution an admissible revision of policy produces.",
         "tells_apart": "(A, budget 3) under the peak budget rule: after one period spent holding it leaves M "
         "(CLAIM-577), so it is outside V_π; with a drill each period at the threshold admissible, the budget "
         "stays at 3 (CLAIM-878), so it is inside V_adm.",
         "between": ["T-Vpi", "T-Vadm"], "splits": "TERM-167", "promote_when": "The owner rules on N-3."},
         "Distinguish the two kernels of TERM-167", resolve=("between", "splits"))
    note(file, "N-4", "finding", ["GP-3"],
         "GP-3 as the manuscript states it leaves two things open. Which kernel it means: its separating case holds "
         "only under the policy followed (D-2). And how far readiness reaches: the second-order kernel secures one "
         "retuning, and nothing requires readiness again after a switch to a new demand unless the family of "
         "demands is closed under retuning, which the manuscript leaves unstated (TERM-167, note of 2026-11-23). "
         "GP-3 is revised to say both.", ["DP-006", "GL-016"], "GP-3: which kernel, and how many retunings")
    ref, text = body(file, "GP-3")
    file("GP-3/body-1", "revise-claim", {"entry": "GP-3", "reference": str(ref), "body": text.replace(
         "Adaptive governance must keep the organization in the viability kernel of reorganization readiness:",
         "Adaptive governance must keep the organization in the viability kernel of reorganization readiness, "
         "taken under the policy it follows (T-Vpi):").replace(
         "along a maintained trajectory.", "along a maintained trajectory. It secures one retuning: readiness "
         "after a switch to a new demand needs the family of demands to be closed under retuning, which is not "
         "assumed. What a change of policy could add is C-GOV.")},
         "Revise GP-3: the kernel it means and the retunings it secures (N-4)", resolve=("entry",))
    file("N-4/resolved", "resolve-note", {"entry": "N-4"}, "Resolve N-4: GP-3 revised", resolve=("entry",))
    file("C-GOV", "propose-claim", {"title": "What a change of governance can save is V_adm minus V_π",
         "body": "**What a change of governance can save is the states in V_adm and not in V_π.**\n\nThey are the "
         "states the arrangement loses by keeping its policy and could keep by changing it. The set is nonempty in "
         "the peak-budget construction: (A, budget 3) is in V_adm and not in V_π (D-2). The assistant's, from its "
         "note of 2026-11-23 on TERM-167; GP-3 states what a regime keeps, this states what revising it could add.",
         "code": "C-GOV", "source": src, "voice": "claude", "role": "thesis", "warrant": "demonstrated",
         "defeated_if": "A state in V_adm outside V_π that no admissible revision of policy keeps ready, or an error "
         "in the monotonicity of the viability kernel in the admitted evolutions.",
         "rests_on": ["CLAIM-577", "CLAIM-878"], "uses": ["T-Vpi", "T-Vadm"],
         "promote_when": "The owner rules on N-3 and adopts the two kernels."},
         "File what a change of governance can save", resolve=("rests_on", "uses"))
    note(file, "N-3", "ruling-needed", ["TERM-167", "T-Vpi", "T-Vadm"],
         "TERM-167 should say which kernel it means, or carry both (its own note of 2026-11-23). It was promoted "
         "Active by the promotion review of 2026-12-08 (dmarx/nucleation#1063) with that note unanswered. The argument here uses V_π for GP-3 and both for C-GOV; "
         "revising the term is the owner's call.", ["DP-006", "DP-014"], "Owner's ruling: which kernel TERM-167 means")


def explicit_premise(file):
    """CLAIM-1173's admission answers its restatement defeater with a premise nothing on the record grounds."""
    src = f"{PIN}:record/claims.d/CLAIM-1173.md (Admission)"
    file("C-REAL", "propose-claim", {"title": "Actual regulatory regimes change the dynamics, not only select among histories",
         "body": "**Actual regulatory regimes change an ecosystem's dynamics, not only select among the histories "
         "it already makes attainable.**\n\nCLAIM-1173's admission answers its own restatement defeater with this: "
         "in an ecosystem where every regime acts only by selecting among attainable histories, CLAIM-1121, "
         "CLAIM-1193 and CLAIM-410 all hold and regulation is never generative; \"What the claim adds is that real "
         "regimes are not of this kind: rights, standards and institutions change the dynamics.\" That is an "
         "empirical premise, and the manuscript examines no industrial case. It is made explicit here so that GP-1 "
         "says what it rests on.", "code": "C-REAL", "source": src, "voice": "claude", "role": "thesis",
         "warrant": "empirical", "defeated_if": "A review of a domain's regulation in which every regime acted only "
         "by selecting among already attainable histories.", "bears_on": ["QUESTION-392"],
         "promote_when": "A documented case on the record in which a rule, right, standard or institution made "
         "attainable a history that was not, grounding this claim."},
         "Make GP-1's empirical premise explicit (CLAIM-1173, Admission)", resolve=("bears_on",))
    file("GP-1/rests_on/C-REAL", "link-claim-rests_on", {"source": "GP-1", "target": "C-REAL"},
         "GP-1 rests on the premise CLAIM-1173's admission names", resolve=("source", "target"))
    note(file, "N-5", "finding", ["CLAIM-1173", "C-REAL", "GP-1"],
         "CLAIM-1173 was promoted Active, and its restatement defeater has an answer, but the answer is an empirical "
         "premise (C-REAL) with no case behind it. GP-1's demonstrated core (CLAIM-582, CLAIM-1121) does not need "
         "it; the generative, stabilizing and reflexive synthesis does. Grounding it takes a documented case, the "
         "kind QUESTION-392 asks for.", ["DP-007"], "GP-1's synthesis rests on an ungrounded empirical premise")


def run(file, data):
    checks(file)
    file.results = {"before-repairs": observe(file)}
    restate(file, data)
    split_tension(file)
    split_kernel(file)
    explicit_premise(file)


def render(db, out):
    views = Path(out) / "views"
    views.mkdir(parents=True, exist_ok=True)
    params = Path(out) / "params.json"
    params.write_text('{"role": "reader"}')
    for name in ("principles", "argument", "citations", "open-items"):
        (views / f"{name}.md").write_text(cli("preview", "--db", db, name, "--inputs", params)["text"], encoding="utf-8")
    params.unlink()
