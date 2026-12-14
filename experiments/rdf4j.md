# Experiment 006 — existing transactional SHACL infrastructure

Independent comparator, no dependency on the Neo4j or Oxigraph PRs. Pinned
RDF4J 5.1.3 (a released version selected for the inspected Java APIs, not
the latest available release), Java 17, disk-backed NativeStore with
`spoc,posc,opsc` indexes, ShaclSail and standard SHACL Core. See
[documentation](https://rdf4j.org/documentation/programming/shacl/) and
[pinned source](https://github.com/eclipse-rdf4j/rdf4j/tree/5.1.3).
No production engine selected.

The shape is the same existential qualified value shape as experiments 001
and 003, independently copied here so the PR is directly mergeable into main.
No entailment; explicitly authored active-class membership. Parallel
assertion identity is not represented by this narrow triple encoding.

## Strict validation

Compare RDF4J's native Auto and Bulk transaction settings, NOT an assumed
incremental algorithm vs a custom full validator. Auto can choose other
plans; Bulk changes caching/parallel defaults. Both operate over conforming
baselines. A full SPARQL query sees the candidate inside the transaction
before the commit attempt and supplies the independent expected focus set.
The validation failure report is checked for focus identity (no false
positives), source shape, component and no declared truncation. Missing
focus nodes are measured and logged as report discrepancies, separately
from correct rejection; complete report equality is not assumed. Committed invalid candidates
are a test failure. Vetoes must preserve the original state. Both accepted
and rejected mutations tested, including target entry/exit, missing supports
and nested evidence changes.

The 100K logical elements / 190K quads workload uses the same regular
topology as earlier experiments. Two fresh disk stores, order reversed
between Auto and Bulk modes, 10 pairs per mode per repetition (40 accepted
and 40 rejected attempts in total). The valid mutation adds an extra
support to an already supported claim; the invalid mutation disables an
evidence node. An explicitly disabled-validation cleanup restores the
valid baseline after each accepted test; no invalid baseline in strict
measurements. Stage, independent query, commit and report extraction
latencies separately; setup/reopen checked. Candidate oracle runs before
commit in both arms and can warm caches. Timings are within-engine,
not a matched comparison with other engines, and not throughput results.

## Advisory findings and concurrency

A separate mode deliberately commits invalid data using Disabled and
obtains a fresh report via ShaclSailConnection.revalidate in an explicit
snapshot Bulk transaction, rolled back afterwards. Validate the same committed state with independent
SPARQL; repair and check that findings disappear. This is full validation,
NOT a maintained advisory finding set or justification that Auto works
over already-invalid baselines.

One two-writer test removes distinct supports of the same claim from
overlapping snapshot transactions, with serializable validation enabled.
Both writers see both supports initially. Require one commit, one SHACL
rejection or transaction conflict and a conforming final state. This is a
bounded write-skew counterexample, not general concurrency proof or
contention/throughput characterization.

Further gates: nonempty actual corpus mutations, wider SHACL coverage,
shape edits, advisory incremental maintenance over invalid graphs,
million-scale and concurrent workload measurements, crash recovery and
history/material integration. A timeout or unsupported shape is evidence
to record, not grounds to fabricate a result.

## First run: counterexamples

[Run 49395483169](https://github.com/dmarx/simple-substrate/actions/runs/49395483169)
failed all three test methods. The Auto mode rejected an evidence
deactivation but its reported focus set was only c6, while the candidate
SPARQL oracle returned c3, c6 and c9. The report did not declare truncation,
despite configured unlimited result limits. This is an observed discrepancy
in this version/configuration; it does not establish the underlying cause.
The initial harness also incorrectly called revalidate with Disabled,
which violates ShaclSailConnection.validate's assertion that validation
is enabled. Change the reporting transaction to Bulk, not the authored
data mutation policy. Preserve the strict full-report oracle for advisory
validation and explicitly report incomplete rejection reports separately
from decision correctness. The concurrency test had not reached its
overlapping writer scenario in the failed run.
