# Git file sensor: externally retained material and invalidation

Owner suggestion, 2026-12-15: add a sensor that monitors Git for file changes
so knowledge can reference slices of external files without ingesting
them, and the sensor can detect changes that invalidate upstream
knowledge. This experiment follows the separate-record and perspectival
inquiry work. It is a read-only source adapter, not a new kernel material
primitive, adopted governance, a background service, or an automatic
truth-maintenance system.

## Identity, historical reference and current reliance

A source pin contains a caller-assigned repository UUID, full immutable
Git commit ID, exact repository-relative path, blob object ID, UTF-8
encoding, ordered half-open Unicode codepoint intervals, SHA-256 for
each selected substring, and dependency scope. The exact old source is
resolved on demand from a trusted Git mirror; there is no stored copy of
the source text in either record. Git history must remain available
(retention or archival mirror is an explicit precondition). A path and
commit identify the occurrence; a blob digest alone cannot establish
which file occurrence it was. The repository UUID must be bound by a
trusted registry to the actual mirror; it is not authentication of a
repository by Git itself.

A scan compares an immutable pin against a single observed head of a
configured full branch ref. Its independently persisted observation
contains provider object IDs, comparison state, timestamp captured by
the collector, pin digest and branch ref, not source contents. It never
rewrites the pin. Separate exact observation payload retries are
idempotent. Same head observations at different times are distinct
occurrences. A scan does not fetch or write the upstream repository.
No wall-clock semantics are added to the substrate. Scans compare endpoint
states, not every intervening commit; a transient edit reverted before the
next scan is not discovered by this slice. A locally resolved ref describes
the mirror's state, not necessarily the upstream network state. Explicit
caller-supplied commits can be compared diagnostically but do not establish
ref freshness in the findings API. Missing historical pin objects cause a
resolution refusal, not a fresh result.

| Comparison | Advisory state |
| --- | --- |
| Same blob, ancestry established | unchanged |
| Different blob, identical content at original offsets, file scope | context-changed; review |
| Different blob, identical content at original offsets, explicit slice scope | slice-content-unchanged |
| Different selected bytes at original offsets | slice-changed; review |
| Range no longer valid, unsupported encoding | slice-unresolved; review |
| File absent | source-missing; review |
| Non-descendant or unestablished ancestry | history-diverged; review |
| Ref/object unavailable or other read error | unknown; review |

File scope is the default because interpretation may depend on context
outside the selected text. Slice scope promises only equal selected bytes
at the original positions; it cannot establish semantic correspondence,
even if text repeats elsewhere. Insertions/deletions and renames may
require explicit reconciliation. No fuzzy matching or automatic repin.
Historical material remains the same even when current reliance needs
review; source change is evidence for re-evaluation, not a finding that a
claim is false. No change of standing or endorsement occurs.

## Two records and explicit dependence

The source sensor maintains its own small SOURCE_OBSERVATION scheme and
native history, independently of the reviewed primary knowledge
record. A project-side object stores an external address and explicit
native reliance assertion, not a copied fragment. The adapter computes
reverse transitive closure over one explicitly designated live reliance
predicate, preserving assertion witnesses and local generation. The
expected ref/head must be supplied from the selected evaluation context:
missing or mismatched observations cannot establish freshness. Unknown
and changed observations produce advisory review-required findings;
independent objects are not flagged, cycles terminate, retired edges are
excluded. The project-side graph is read-only during evaluation. No
arbitrary SPARQL dependency inference, cached negative dependency
coverage, cross-record transaction, or veto is implemented. Dependencies
not declared here are outside the demonstrated scope; absence of a
finding is not a global validity guarantee.

The adapter in this slice is a local experimental API, not a general
SDK external material-reference datatype. The existing native material
address and fragment semantics are unchanged. Future work: generic
external address resolution and material selection across carriers;
explicit identity/semantic scope of reliance; source admission and
provenance policy, durable observation and notification freshness;
commit graph/ref updates and missed-event recovery; general dependency
discovery with conservative fallback; controlled re-endorsement and
reconciliation of shifted selections. Capture exact observations before
using them in protected reviews. A sensor's epistemic independence
must not imply it can modify the primary record.

## Run

Use the exact verified patched Oxigraph wheel and SDK (see the
path-filtered rehearsal workflow).

    python experiments/git-file-sensor/sensor.py pin --repo /path/to/mirror --repository-id UUID --commit FULL_SHA --path docs/file.md --intervals '[[0,120]]' > pin.json
    python experiments/git-file-sensor/sensor.py init --db /path/to/source-sensor --record-id UUID
    python experiments/git-file-sensor/sensor.py scan --repo /path/to/mirror --repository-id UUID --pin pin.json --ref refs/heads/main --db /path/to/source-sensor --record-id UUID

Repeat scan after a trusted mirror refresh. The one-shot scan is suitable
for a future post-push/scheduled adapter; this PR does not configure
automatic collection or grant write authority to CI. The sensor DB is
independent of project Git snapshots. The CLI emits an observation and
sensor snapshot descriptor; project-side pin attachment and dependency
findings are exercised through the Python API on a disposable restored
project record. Pin metadata may be reviewed separately.

    python -I experiments/git-file-sensor/test_sensor.py

The test uses actual local Git commits, Unicode selection, unrelated file
change, contextual change, selected-content change, shifted offsets,
deletion, missing ref and diverged history; exact historical resolution
and forged metadata refusal; independent append and retry; no external
source bytes in either serialized native snapshot; matching and mismatched
observation heads, transitive reliance, cycles, retired edges and unrelated
control. The authoritative project snapshot remains byte-for-byte unchanged.
No network access or kernel/SDK modifications.
