# Test-suite sensor: documentation bounded by the tests

Owner suggestion, 2026-12-17: add a sensor that monitors the test suite so
that documentation goes stale no faster than the tests do. When a clause
cites the test that specifies it, any change to that test asks for the
clause to be reviewed. With test-first development a new feature arrives
as a new test, so the sensor shows it as a finding before any
documentation exists. This is the third use of the
[Git source sensor](README.md), after the [document sensor](DOCUMENTS.md).
It is not a test runner, and it is not a claim that a clause follows from
its test.

## Identity, and the predicate in place of directives

[test-identities.json](test-identities.json) gives every test unit a
UUID, a current locator and a `docs_sensitive` predicate. Upstream Luria
acknowledges a finding with a comment directive at the site
(`inactive-ok: CODE — reason`). Here the acknowledgement sits in the
sensor's reviewed registry instead, so nothing is written into the test
files and the test files need no comment conventions:

| `docs_sensitive` | Meaning |
| --- | --- |
| `true` (default) | Documentation should follow this test. It is a finding until a clause cites it. |
| `false` + `reason` | This test specifies nothing a reader needs, for example a fixture or a smoke check. The reason is required. |

Units are parsed from Git blobs at an exact commit (`ast`, never
executed). A unit is a top-level `test_*` function, a `test_*` method of a
top-level class (`path::Class::method`), or the whole file for a
script-style regression with neither (`path`). Each unit spans whole
lines, decorators included. Identity is assigned, not derived: a renamed
test keeps its UUID, and every clause that cites it, through `relocate`.

## Findings

| Kind | Means | Enforced |
| --- | --- | --- |
| `unregistered` | A test with no identity: usually a new test | yes |
| `missing` | A registered locator no longer names a test (renamed or deleted) | yes |
| `unreadable` | A suite file that does not parse; its tests cannot be seen | yes |
| `undocumented` | A sensitive test no clause cites | no: link it or exempt it |
| `linked-insensitive` | A clause cites a test declared insensitive | no |
| `unknown-link` | A clause cites an identity the registry does not hold | no |

The identity findings are mechanical, with one correct fix each, so pull
requests enforce them. The coverage findings need a person to decide
what a test means for the documentation, so they are reported and never
block. The first scan, at `a4a32d3`, found 103 units across `tests/`,
`scripts/` and `experiments/`. All were registered as sensitive, and the
first links left 101 undocumented. That gap is the measured coverage, not a
failure. The next scan caught this sensor's own regression as
`unregistered` before it was given an identity.

## Citing a test from documentation

The [justification manifest](document-justifications.json) gains a
source kind `test` (`test`: identity, `locator`: the unit at the
manifest's anchor) and a relation `specified-by`. Each requires the
other: a test is not evidence or governance, and only a test specifies.
The document sensor compares the unit's text at the anchor with the
registered unit's text at the observed commit:

| State | When |
| --- | --- |
| `unchanged` | Same unit text |
| `changed` | Different text: the citing clauses need review (`sources_needing_review`) |
| `insensitive` | The registry declares the test insensitive; its changes do not reach documentation |
| `unknown` | The identity is no longer registered, or its unit is not found: never fresh |

Re-pinning (`enforcement.py repin`) clears a change after review, as for
any source. It records each cited test's current locator from the
registry, so a rename that was relocated is followed. First links:
`acceptance/I1-explicit-reliance` and `acceptance/I3-boundary` are
specified by the source sensor's regression, and
`developer-handoff/native-checks` by
`test_missing_capability_poisons_transaction`.

## Run

    python -I experiments/git-file-sensor/suite_sensor.py scan --head "$(git rev-parse HEAD)" --output /tmp/suite [--enforce]
    python -I experiments/git-file-sensor/suite_sensor.py register --head "$(git rev-parse HEAD)"
    python -I experiments/git-file-sensor/suite_sensor.py relocate --head SHA --old LOCATOR --new LOCATOR
    python -I experiments/git-file-sensor/suite_sensor.py exempt --locator LOCATOR --reason TEXT
    python -I experiments/git-file-sensor/suite_sensor.py retire --locator LOCATOR

`register` reads the commit, not the working tree: commit the new test
first. `retire` refuses while a clause still cites the test. The
[document sensor workflow](../../.github/workflows/document-sensor.yml)
scans every push and pull request and archives the report next to the
document report. On pull requests, identity findings fail the check.

    python -I experiments/git-file-sensor/test_suite_sensor.py

## Limits and next steps

- The unit's own text is the whole dependency. A changed helper, fixture
  or conftest the test calls is not seen, and neither is a change to the
  code under test. Whitespace and comment edits inside the unit do flag.
- Parametrised cases and tests nested in functions are not separate
  units. Discovery follows naming conventions only (`test*`), not pytest
  or unittest configuration.
- The registry and the links are reviewed sidecars, like the clause
  manifest: they are not yet native knowledge. The intended next step is
  attribution on the primary record: a typed native link from documentation
  material to a test identity, recorded with whoever made it, as the
  [implementation attribution](ATTRIBUTION.md) rehearsal does for code
  rationale. The sidecars show the shape first, before a grammar is
  proposed.
