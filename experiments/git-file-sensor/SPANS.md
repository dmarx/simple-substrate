# Citation spans: tagging documentation with what it relies on

Owner direction, 2026-12-17: tag cited spans of text in the documents
themselves, and monitor what they cite with the Git sensor pattern. A
span marker carries its citations, and each citation carries its own
anchor (a stamp), so citing a new clause never waits on reviewing any
other. Spans replace the earlier clause manifest, which kept codepoint
intervals with one anchor commit for all clauses (see Migration).

## Marking a span

Two HTML comments, invisible when rendered, around the cited text, inline
so that a sentence or a table row is not split:

```
| I1 | Partial | ... [E16] <!-- cite I1-reliance: evidence ci:49664236418/152970820812, specified-by experiments/git-file-sensor/test_sensor.py #6e5e8b0b3013 — the regression asserts the closure -->reverse-reliance closure scoped to changed external source<!-- /cite I1-reliance -->. ... |
```

The opening marker is `cite ID:`, then citations separated by commas,
then ` — ` and the reason, which is required. Its shape follows Luria's
comment directives. The ID is unique within the document. A citation is a
relation, a target and, once affirmed, a stamp:

| Relation | Target | Stamp: hex prefix of |
| --- | --- | --- |
| `specified-by` | a test locator (`path::Class::method`, or a script-style `path`) | the test's implementation, its text without its own name ([test-suite sensor](TESTS.md)) |
| `governed-by`, `evidence`, `proposed-scope`, `standing-of`, `interpreted-by` | a native record label (`ADR-001`) | the entry's fingerprint in the published record: its triples, material and the scheme parts it uses |
| `executed-by` | `contribution:UUID`, an archived contribution | the native commit it produced, with its archived receipt and contribution bytes; the receipt must bind them |
| `evidence` | `ci:RUN/JOB`, a historical CI execution | none: a pointer is not re-fetched, so it cannot change |

Relation rules are checked against the record each scan: `governed-by`
needs an Active decision, `proposed-scope` a Proposed entry, and
`interpreted-by` a concept. Markers inside fenced code, code spans and
indented code blocks are text, so pages like this one can show them.

## Writing and reviewing

    python -I experiments/git-file-sensor/span_sensor.py affirm --unstamped
    python -I experiments/git-file-sensor/span_sensor.py affirm --span docs/acceptance.md#I1-reliance
    python -I experiments/git-file-sensor/span_sensor.py scan --head "$(git rev-parse HEAD)" --output /tmp/spans

`affirm` reads the working tree. After writing a span, `--unstamped`
fills in the missing stamps; then commit once. When a scan flags a span,
review the text against what changed, then affirm the span by name. That
restamps every citation and re-cites a renamed test at its new locator.
Affirming is the acknowledgement: there is no other way to clear a
finding, and it shows in the diff.

| State | Means | Review |
| --- | --- | --- |
| `unchanged` | The digest still starts with the stamp | no |
| `changed` | It doesn't: the test or the entry changed since it was affirmed | yes |
| `renamed` | The test's locator is gone, and exactly one test has the stamped implementation | yes |
| `insensitive` | The test declares `# docs-insensitive:`; its changes do not reach documentation | no |
| `unknown` | Nothing found by locator, stamp or label (removed, or renamed and edited at once), or a contribution not archived or not bound to a native commit | yes |
| `invalid-relation` | The relation does not hold for the target as the record now stands | yes |
| `historical-reference` | A CI pointer | no |
| `unstamped` | Never affirmed | enforced |

Markup problems (`malformed-marker`, `unclosed-span`, `unopened-close`,
`duplicate-span`) and missing stamps are mechanical, so pull requests
enforce them. Review findings are warnings on the span's line. The
[document sensor workflow](../../.github/workflows/document-sensor.yml)
scans every push and pull request, and the
[test-suite sensor](TESTS.md) counts a test as documented when a span
cites it.

## Migration

All 26 clauses of the former justification manifest are now spans: 15 in
the acceptance ledger plus its I1 and I3 rows, 4 more in the developer
handoff plus its fail-closed sentence, and 4 in the roadmap. Each clause
was moved only after a scan showed it and its sources unchanged since its
last reviewed re-pin, so stamping the current state records what was
reviewed. Every native label was checked to still name the entry UUID
the manifest recorded. Per-source reasons were merged into the span's
reason, and the CI output markers each pointer relied on are kept there
too. The manifest, its scanner (`document_sensor.py`), its re-pinning
tool (`enforcement.py`) and their tests were then removed. The native
fingerprint they defined lives on in [native_sources.py](native_sources.py).

## Native attribution

`span_attribution.py` gives every span an entry on the primary record, in
an additive `SPAN_CITATION` scheme. The span stays authoritative in Git:
the entry holds its address (path, span ID, the commit read, the sha256 of
the span text) and every citation as written, and it turns native
citations into typed references the record can check and query:

| relation         | reference field  | target schemes |
|------------------|------------------|----------------|
| `governed-by`    | `governed_by`    | DECISION       |
| `standing-of`    | `standing_of`    | DECISION       |
| `proposed-scope` | `proposed_scope` | DECISION       |
| `evidence`       | `evidence`       | OBSERVATION    |
| `interpreted-by` | `interpreted_by` | CONCEPT        |

The targets are narrow on purpose, following the record's own convention
that evidence is an OBSERVATION. A citation outside them is refused at
preparation, which is the signal to widen the grammar, not to drop the
citation. Tests, executed contributions and CI pointers are not record
entries; they are kept only in the citation text.

The contribution ID is computed from the span: its path, ID, text digest,
reason and citations. The commit is not part of it. So `status` needs no
record lookup to report each span as published (an archived receipt),
submitted (an intent in `project-record/submitted/`) or unattributed, and
`prepare` writes a reviewed intent only for the unattributed spans:

    python -I experiments/git-file-sensor/span_attribution.py status --head SHA --output DIR
    python -I experiments/git-file-sensor/span_attribution.py prepare --head SHA --output DIR

Every intent carries the same additive amendment, so any one can be
integrated first and the rest reconcile against it (`already-present`).
That costs about 100 KB per intent while the grammar is uninstalled. Once
one is integrated, `prepare` emits action-only intents. `test_span_attribution.py`
rehearses all spans on a disposable replica of the record at HEAD.
Preparing and submitting authorizes nothing: integration is the owner's
separate review.

## Limits

- A span watches what it cites, not its own text: editing the text inside
  a span is the author's decision and is not flagged. Whole documents are
  no longer watched either: the manifest flagged any edit anywhere in a
  monitored document until it was re-pinned, and that went with it.
- A CI pointer is not re-fetched: whether its run, logs or artifacts are
  still available is not checked.
- A stamp is a 12-digit prefix, enough to detect a change. It is not a
  security boundary.
- Spans are found in Markdown only. Citations from code (a docstring, a
  test) are not supported.
- Native attribution records a span as read once. Re-affirming a span or
  editing its text or reason makes it unattributed again and prepares a
  new entry; the earlier entry is not retired or superseded natively.
