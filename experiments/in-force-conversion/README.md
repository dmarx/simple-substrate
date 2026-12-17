# In-force conversion: designed checks, not the legacy linter's findings (WS-007, DEC-012)

This is the first conversion slice for WS-007. Legacy Luria marks some
statuses of each scheme as "in force" (`active`) or citable anyway
(`also_citable`), and its linter reports citations of anything else
(`retired-citations`), excused file by file with `inactive-ok` directives.
On nucleation that is mostly noise: 91% of the citations it considers, and 87%
of the 5,841 it reports, cite a pending entry (Proposed, Deferred, Draft),
which in a research record is normal (OBS-038). Nucleation's CI does not act
on them. What it enforces is a separate gate,
`.github/scripts/retired_citations.py`: a working document must not cite a
Superseded, Rejected, Retracted or Dissolved entry.

So the conversion carries the data and imports a designed check instead of
translating the linter (DEC-012, replacing DEC-011's finding-for-finding
proposal).

## Representation

| Legacy | Native |
| --- | --- |
| A document: code, status, file | An entry with the legacy scheme, `code`, `status`, `path`. A scanned file that is not a document is a `FILE` entry. |
| `superseded_by:` | A `superseded-by` assertion to each successor the record holds. |
| Codes cited in a file's prose | One `cites` assertion per (file, cited entry), carrying every cited `line`. |
| The gate's path prefixes | `role: working-document` on each file or entry under them, read once, so the check reads a property. |
| The gate script | The `retired-in-working-documents` CHECK (blocking): a retired entry cited from a working document, **unless that document also cites one of its successors**. |

Not converted: acknowledgements and the record clock they needed.

## The successor rule replaces acknowledgements

At `85ec15fd`, 8 citations in working documents name a retired entry. The
legacy gate passes them only because `inactive-ok` directives excuse them.
They are history: "ADR-057, which superseded ADR-047", a changelog line "v2:
ADR-047 is Superseded", "ADR-104 is the superseded rule; read its reasons". In
each case the document also cites the successor (ADR-057, ADR-178,
CLAIM-1270). The designed check uses that, so it needs no exceptions.

Its one deliberate difference from the legacy gate: a retired entry
mentioned beside its successor, with no acknowledgement, is a legacy finding
and not a native one. A retired entry with no recorded successor (Rejected,
Retracted, Dissolved) is always a finding.

## Not imported

`parity.py` measures each legacy in-force class the conversion leaves behind
(nucleation `85ec15fd`, luria 2.0.0):

| Legacy class | Volume | Why not imported |
| --- | --- | --- |
| `retired-citations` (advisory) | 5,841 findings; 5,149 cite pending entries | Mostly citations of pending entries, which are not defects (OBS-038). |
| `inactive-ok` / `mention-ok` acknowledgements | 11,560 directives | They excuse the findings of checks not imported. |
| `stale-directives` (in-force part) | 18 | About acknowledgements. |
| `expired-directives` | 0 | About acknowledgements. |
| `unbounded-acknowledgements` | 0 | About acknowledgements. Reliance on a retired premise is a candidate designed check once reliance relations are converted. |
| `load-bearing` | 84 entries with at least 5 transitive dependents | A pending entry many others rest on is a real signal. Candidate designed check once reliance relations are converted; needs transitive paths over relations (WS-022). |
| `pending-documents` | 4,297 undecided entries | A count, a report rather than a finding. |
| `retired-transclusions` | 0 | Views are not converted; a native view carries its own checks. |
| `inert-status` | 1 (EXEC: 24 of 24 at Current) | Guards the legacy citation check against a status that judges nothing; no imported check reads the `active` word. |

Two more were measured because the first slice listed them as unmeasured,
though neither is driven by "in force":

| Class | Volume | Where it belongs |
| --- | --- | --- |
| `unresolved-codes` (dangling citations) | 5 codes; 100 `unresolved-ok` directives | Citation resolution, WS-021. |
| Remote codes | 1,355 composed references (ANTH 744, ARXIV 465, MOM 102, LU 43, DOI 1); 0 unresolved | Legacy never judges a foreign entry's standing and records a foreign code only when it fails to resolve. Foreign citations are WS-020 and WS-021. The count is an upper bound: the scan also blanks `formerly:` and relation fields. |

Configuration contracts (`also_citable` must not name the `active` or
`retires_on` word; `superseded_by` required at `retires_on`) are checks on
`luria.yaml` and frontmatter, not finding classes. The conversion relies on
the second: it reads successions from `superseded_by`.

Every finding class that "in force" drives in luria 2.0.0 (OBS-036) is now
either imported or listed here.

## Parity

`parity.py` reads a clean checkout with luria, converts it into a fresh
store, and compares the designed check with the legacy gate site by site
(file, code, line). With `--plant` it then appends three lines to one working
document, compares again, and restores the file:
- a retired entry with no successor;
- a superseded entry whose successor the document does not cite;
- a superseded entry beside its successor (history).

Both gates must flag the first two, and only the legacy gate the third.
`--enforce` exits 1 unless both comparisons hold.

**Nucleation staging `85ec15fd`, luria 2.0.0, 2026-12-17:**

| Comparison | Legacy gate | Designed check | Holds |
| --- | --- | --- | --- |
| Checkout as is | 0 | 0 | yes |
| Planted in `.claude/briefs/README.md` | 3 new: ADR-056, ADR-047, and ADR-064 beside ADR-074 | 2 new: ADR-056, ADR-047 | yes |

| Step | Time |
| --- | --- |
| Legacy scan | 58 s |
| Conversion | 50 s |
| Designed check | 0.10 s |

Times are from one run on the development container.

The converted record holds 14,380 entries, 67 other files, 47 working
documents (files or entries under the gate's prefixes), 148 successions and 123,881 citation assertions,
carrying 210,603 cited lines.

## Query shape

The check starts from the 47 working documents. Its successor test is a
`MINUS` that shares `?from` and `?to` with the outer pattern and also starts
from the working documents. Oxigraph evaluates the group on its own before
joining it, so it has to be small on its own. Written as a `FILTER NOT EXISTS`
from the retired entry, the same test took 4 s with only 8 candidate rows;
starting it from the citing side took 26 s. This shape takes 0.08 s (OBS-037).

## Running

```bash
pip install '.[sdk]' 'luria==2.0.0'
python -I experiments/in-force-conversion/test_convert.py
python -I experiments/in-force-conversion/parity.py --root PATH/TO/nucleation --output results --plant --enforce
```

`test_convert.py` needs no luria. Its eight cases:
- a retired entry cited from a working document is a finding;
- citing the successor in the same document makes it history;
- any one recorded successor is enough;
- a successor cited elsewhere does not count;
- pending entries, and other documents, are not the check's business;
- an entry under a working prefix is a working document;
- only the designed check is imported;
- no gate, no check.

Four parts of the check were each broken once on purpose, and the tests
failed every time: the successor test, its same-document condition, the
status filter, and the role on entries.
