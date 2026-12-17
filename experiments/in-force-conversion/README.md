# In-force conversion: legacy citation rules as native checks (WS-007, DEC-011)

This is the first conversion slice for WS-007, testing the conversion DEC-011
proposes. Legacy Luria marks some statuses of each scheme as "in force"
(`active`) or citable anyway (`also_citable`). It scans prose for cited codes
and excuses a citation with an `inactive-ok` or `mention-ok` directive,
optionally `until` a date. The result is its `retired-citations` warning.
Nucleation also keeps a second rule outside the linter:
`.github/scripts/retired_citations.py` fails CI when a working document cites
a Superseded, Rejected, Retracted or Dissolved entry.

Here both rules become native checks on a converted record. Their inputs are
held as native data rather than as an attribute of statuses (OBS-036 lists
the legacy notions).

## Representation

| Legacy | Native |
| --- | --- |
| A document: code, status, file | An entry with the legacy scheme, `code`, `status`, `path`. A scanned file that is not a document is a `FILE` entry. |
| Codes cited in a file's prose | One `cites` assertion per (file, cited entry), carrying every cited `line`. |
| `inactive-ok` / `mention-ok` directive | An `ACKNOWLEDGEMENT` entry: `kind`, `scope`, `line`s, `reason`, `until`, any defect (`problem`), `in` its file, `names` each entry it names. Expired directives are kept. |
| The wall clock that expires directives | A `CLOCK` entry, `as_of`. Expiry is read from data, so replay stays deterministic, and advancing the clock is a filing. |
| `active` + `also_citable` per scheme | The `retired-citations` check's own query. It lists the citable (scheme, status) pairs, generated once from `luria.yaml` and then the record's to change. Advisory, as the legacy warning is. |
| The working-documents gate script | A second, separate check (`retired-in-working-documents`) with its own statuses and paths. Blocking, as the script is. |

Both checks are CHECK entries in the converted record (`convert.py`). There is
no generic notion of standing: each rule says what it treats as out of force.

## Parity

`parity.py` runs luria on a clean checkout, converts its inventory into a
fresh store, evaluates the converted checks and compares findings site by
site (file, code, line) with luria's own verdicts:
- `ref_status.flagged`, the unexcused sites behind `retired-citations`;
- the gate script's rule.

`--enforce` exits 1 on any difference.

**Nucleation staging `85ec15fd`, luria 2.0.0, 2026-12-17:**

| Check | Legacy | Native | Equal |
| --- | --- | --- | --- |
| `retired-citations` | 5,841 sites | 5,841 sites | yes |
| `retired-in-working-documents` | 0 | 0 | yes |

The converted record holds:
- 14,380 entries and 67 other files;
- 123,881 citation assertions, carrying 210,603 cited lines;
- 11,560 acknowledgements.

| Step | Time |
| --- | --- |
| Legacy scan | 59 s |
| Conversion | 71 s |
| `retired-citations` check | 6.1 s |
| Gate check | 5.4 s |

Times are from one run on the development container.

**Mutation run.** The gate's zero, and an expiry that no live directive
reaches yet, prove little on their own. So a local, unpushed commit added
four lines to a brief:
- an unacknowledged citation of a Superseded entry;
- a citation under an acknowledgement that expired on 2026-12-01;
- a citation covered by a line-scoped acknowledgement;
- an uncovered citation further down.

Both sides moved together: `retired-citations` reported 5,844 sites on each
side, and the gate 3 on each. That covers the two unexcused citations and the
expired acknowledgement, while the line-scoped acknowledgement still excused
its citation.

## What parity does and does not show

- **The inventory is read by luria itself** (`legacy.py`), so the
  representation matches the legacy one by construction. What parity tests is
  the converted rule: citability per scheme, file and line coverage, defects,
  mentions and expiry.
- **Parity holds for the day it runs.** Luria's scan reads the wall clock, so
  the converted record's `CLOCK` is set to the same day.
- **Out of scope:**
  - the other in-force classes in OBS-036 (`stale-directives`,
    `unbounded-acknowledgements`, `load-bearing`, `retired-transclusions`,
    `inert-status`);
  - `unresolved-ok` and dangling citations;
  - remote codes.

  Each is a later slice.
- **Query shape matters on Oxigraph.** Patterns run in the order written, and a
  UNION or MINUS group is evaluated on its own before it is joined. The first
  formulation, with a correlated `FILTER NOT EXISTS`, ran out of memory (13 GB)
  or did not finish in 10 minutes. The second, with a UNION inside a MINUS,
  also did not finish. Two self-contained MINUS blocks, one per acknowledgement
  scope, take 6 s. A check author has to know this today, and it bears on
  WS-005 and WS-006.

## Running

```bash
pip install '.[sdk]' 'luria==2.0.0'
python -I experiments/in-force-conversion/test_convert.py
python -I experiments/in-force-conversion/parity.py --root PATH/TO/nucleation --output results --enforce
```

`test_convert.py` needs no luria. It covers seven cases:
- per-scheme citability, including `also_citable`;
- file-scoped acknowledgements;
- line-scoped acknowledgements;
- defective acknowledgements and ones naming other codes;
- mentions;
- expiry against the clock, where the `until` date itself still counts;
- the gate as its own check.

Four converted rules were each broken once on purpose, and the tests failed
every time: expiry, the defect filter, line coverage and `also_citable`.
