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

## The test suite is the source of truth

Nothing about a test is kept outside the test suite. Units are parsed from
Git blobs at an exact commit (`ast`, never executed). A unit is a
top-level `test_*` function, a `test_*` method of a top-level class
(`path::Class::method`), or the whole file for a script-style regression
with neither (`path`). Each unit spans whole lines, decorators included.

- **Identity is computed** from the locator (UUID v5 under the
  repository's identity). Every test has one the moment it exists. No
  registration step, no commit back, nothing to conflict.
- **The implementation is the unit with its own label removed**, hashed.
  Comparing two commits separates a rename (same implementation, new
  label) from a change (same label, new implementation). A rename yields a
  new identity, and the sensor reports which identity it continues.
- **The predicate is declared in the test.** Documentation follows every
  test unless a comment directive just above the unit, or inside it, says
  otherwise. The reason is required:

      # docs-insensitive: smoke check of the fixture, specifies nothing
      def test_fixture_loads():

  Directives are read from comment tokens, so a string that looks like
  one is not one. A directive that belongs to no unit, has no reason, or
  has an unknown `docs-` name is reported, never silently dropped. Put it
  above the unit: a comment inside the unit is part of its implementation.

## Findings

| Kind | Means | Enforced |
| --- | --- | --- |
| `unreadable` | A suite file that does not parse; its tests cannot be seen | yes |
| `orphan-directive`, `malformed-directive`, `unknown-directive` | A directive that cannot take effect | yes |
| `added`, `removed`, `renamed`, `changed` | Units between the base and the observed commit | no |
| `undocumented` | A sensitive test no clause cites | no |
| `linked-insensitive` | A clause cites a test declared insensitive | no |
| `unknown-link` | A clause cites a locator that is no longer a test | no |

The enforced findings are mechanical, with one correct fix each. A new
sensitive test is annotated where it was added, and a renamed one names
the clauses that cite it. Neither blocks: deciding what a test means for
the documentation is a judgement. At `a4a32d3` the suite held 103 units,
and the first citations left 101 undocumented. That gap is the measured
coverage, not a failure.

## Citing a test from documentation

The [justification manifest](document-justifications.json) has a source
kind `test` (`locator`: the unit at the manifest's anchor) and a relation
`specified-by`. Each requires the other: a test is not evidence or
governance, and only a test specifies. The document sensor looks the unit
up at the observed commit by locator, or else as the one unit with the
same implementation:

| State | When |
| --- | --- |
| `unchanged` | Same locator, same implementation |
| `changed` | Same locator, different implementation: the citing clauses need review |
| `renamed` | A new locator with the same implementation: review, and re-pinning records the new locator |
| `insensitive` | The test declares itself insensitive; its changes do not reach documentation |
| `unknown` | Neither found (removed, or renamed and edited at once): never fresh |

First citations: `acceptance/I1-explicit-reliance` and
`acceptance/I3-boundary` are specified by the source sensor's regression,
and `developer-handoff/native-checks` by
`test_missing_capability_poisons_transaction`.

## The sensor's native record

With `--sensor-db`, each scan becomes one native transaction in a
separate test-sensor record ([suite_record.py](suite_record.py)). It
holds one substrate object per test identity (locator, implementation,
predicate and reason, present, observed head), and a rename becomes a
`continues` assertion from the new identity to the old. Native history
keeps what each scan saw; the record object indexes its tests so that
historical structured reads need no SPARQL. Exact retries are idempotent.
The record never writes to the primary knowledge record. In CI each run
starts a fresh record and archives its verified snapshot with the reports.
A durable record carried from run to run is not set up yet.

## Run

    python -I experiments/git-file-sensor/suite_sensor.py --head "$(git rev-parse HEAD)" \
      --base "$(git rev-parse origin/main)" --output /tmp/suite [--enforce] \
      [--sensor-db /tmp/suite-db --sensor-record-id UUID]
    python -I experiments/git-file-sensor/test_suite_sensor.py

The [document sensor workflow](../../.github/workflows/document-sensor.yml)
scans every push (against the previous push) and pull request (against
its base), and enforces on pull requests.

## Limits and next steps

- The unit's own text is the whole dependency. A changed helper, fixture
  or conftest the test calls is not seen, and neither is a change to the
  code under test.
- A test both renamed and edited between two scans cannot be matched, so
  it is reported as removed and added, and a clause citing it is unknown.
  Matching is exact; no similarity threshold.
- Parametrised cases and tests nested in functions are not separate units.
  Discovery follows naming conventions (`test*`), not pytest or unittest
  configuration.
- Next: tag cited spans in the text itself (a citation marker in a
  document, `# specifies:` in a test) and pin them with the Git source
  sensor, instead of keeping codepoint intervals in a manifest with one
  anchor for every clause. Then attribute those citations natively on
  the primary record.
