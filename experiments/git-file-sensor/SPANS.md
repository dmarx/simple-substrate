# Citation spans: tagging documentation with what it relies on

Owner direction, 2026-12-17: tag cited spans of text in the documents
themselves, and monitor what they cite with the Git sensor pattern. Until
now, a clause's justification lived in a [manifest](DOCUMENTS.md) of
codepoint intervals with one anchor commit for all of them. A new clause
could not be cited until the whole manifest was re-pinned, and re-pinning
needed every flagged clause reviewed first. A span marker carries its
citations and its anchors with it, so a new clause costs nothing but
itself.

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
| `governed-by`, `evidence`, `proposed-scope`, `standing-of`, `interpreted-by` | a native record label (`ADR-001`) | the entry's fingerprint in the published record (the document sensor's, covering the scheme parts it uses) |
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
| `unknown` | Nothing found by locator, stamp or label (removed, or renamed and edited at once) | yes |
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

The acceptance ledger's I1 and I3 rows and the developer handoff's
fail-closed sentence moved out of the manifest. Their CI and native
evidence moved with them, and each gained the test that specifies it. The
other 23 clauses stay in the manifest until they are moved the same way,
one at a time. Marking a span inline changes its line, so a manifest
clause on the same line (here `acceptance/I3-target`) needs one reviewed
re-pin. That cost goes away as clauses move.

## Limits

- A span watches what it cites, not its own text: editing the text inside
  a span is the author's decision and is not flagged. The document sensor
  still watches whole documents.
- A stamp is a 12-digit prefix, enough to detect a change. It is not a
  security boundary.
- Spans are found in Markdown only. Citations from code (a docstring, a
  test) are not supported.
- Citations are not yet native knowledge. Next: attribute a span's
  citations on the primary record, with the span's document, ID and
  stamped digest as the address.
