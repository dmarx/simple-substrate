# Experimental installable Luria SDK

One configurable runtime and one CLI, `luria-record`. The substrate kernel
remains usable without Jinja2 or the legacy Luria package. Install from
this checkout in an isolated environment:

    python -m pip install '.[sdk]'
    luria-record capabilities
    luria-record --help

This is an unreleased development package, not a supported production
distribution. The console command requires the sdk extra; alternatively
use `python -m luria_sdk`. Kernel-only consumers import simple_substrate.
Native JSON profiles do not need legacy Luria; optional `assemble` uses
an independently installed compatible legacy reader (tested with Luria
6a9d836918445dae08bdeeaad90b2daa9b8c6bb8). The former experiment scripts
forward to this implementation; old corpus/dogfood examples remain
fixtures, not competing supported SDKs.

## Commands

- `init`, `discover`, `profile`: initialize from trusted profile and inspect
  schema, actions, views and policy; profile --at retrieves a past definition.
- `invoke`: run a configured action on the local record.
- `query --sparql FILE`, `inspect UUID [--at N]`, `commit N`, `check`:
  trusted read-only inquiry, descriptors (including retired references),
  history and committed policy observations (profile checks and
  Active native check entries; see [native checks](native-checks.md)).
  Arbitrary historical
  SPARQL remains unsupported. Query results serialize RDF terms as strings.
- `preview`, `capture`: realize a configured view or explicitly retain it.
  A view query selects `?ref` (body material) and may project further
  variables; templates receive them as plain strings in `e.fields`
  (for example `{{ e.fields.priority }}`).
- `review-amendment`, `amend`: bounded additive local profile extension.
- `export`, `restore`, `draft`, `review`, `apply`: exact-base portable
  collaboration; see the transport pilot for artifact contracts.
- `capabilities`: report native checked-update availability.

Commands return JSON on stdout and expected errors on stderr. A review
with failed policy checks returns the full review with eligible=false;
apply refuses it. Review is not proof of permission. Direct invocation
is for a trusted local owner/fixture; a Git publication process should
use reviewed contributions and one authoritative published baseline.
No host authorization, network service, general merge or source sync.

## Native binding

Install the pinned checked-update wheel separately for strict profiles
and portable review/apply. See
[MVP notes](../experiments/luria_sdk/surface/MVP.md). Use the verified
fork commit 19d3e5d2908b543a12af334c7ef4b2972479588c and locked source
with recursive submodules. Ordinary unchecked profiles work on the stock
wheel; strict initialization fails before creating a DB if capability
is missing. Stock binding must not be treated as having checked a
candidate. The fork wheel shares upstream version 0.5.14; verify the
exact source/artifact and capability. CI builds the substrate wheel,
installs it with its SDK extra into a fresh environment, and runs the
actual console command outside the repository with no legacy reader.
Linux only verified by this workflow. Cross-platform distribution,
release signing, full lint parity, nonadditive migration and actual
reviewed Git publication remain gates.

## Example

    luria-record init --db record --profile profile.json --actor collaborator
    luria-record discover --db record
    luria-record invoke --db record file-claim --inputs input.json --actor collaborator --reason "File claim"
    luria-record export --db record --snapshot base.nq > base.json
    luria-record draft --base base.json --actor collaborator --reason "Correct claim" --action revise-claim --inputs correction.json > contribution.json
    luria-record review --db record --contribution contribution.json > review.json
    luria-record apply --db record --contribution contribution.json --review review.json

The action names above are examples, not reserved commands. Actual
contracts come from the profile. Profiles are trusted executable-query
and template configuration, not a sandbox or proof of correctness.
