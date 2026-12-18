<!-- experiments/manuscript-record/README.md -->
# A manuscript's argument as a native record

An experiment, at the owner's request (2026-12-18): spin up a fresh Luria record on
Simple Substrate, document one nucleation manuscript and its argument in it, then use
the record's own machinery (native checks, configured actions, views) to clean the
argument up and strengthen it. The manuscript is *Regulation as the Governance of
Possibility* (`scratch/manuscripts/governance-of-possibility` in nucleation).

It is an experiment, not a fourth published record and not a migration. Nucleation
stays authoritative for every entry mirrored here; nothing here writes to it.

## Run

With the patched binding (see the [developer handoff](../../docs/developer-handoff.md)):

    python -I experiments/manuscript-record/extract.py --nucleation ../nucleation --commit 056697d3d7fda44760b373104cb7ac4fb6febfe3
    python experiments/manuscript-record/make_profile.py > experiments/manuscript-record/profile.json
    python experiments/manuscript-record/build.py --db /tmp/manuscript-record --out experiments/manuscript-record/out
    python -m unittest experiments/manuscript-record/test_manuscript_record.py -v   # ~80 s

`extract.py` needs a nucleation checkout and reads one pinned commit with `git show`; its
output, `data/import.json`, is committed, so the build needs no nucleation. Identities are
UUIDv5 of each filing's key (`filing.py`), so the record rebuilds to the same entries,
assertions and fragments. `out/` holds the views, the check results after each phase,
the filing log and the identity map; the 5 MB N-Quads snapshot is left out of Git.

## The record

**Grammar** (`make_profile.py`, derived into `profile.json`; a test keeps the two equal).
CLAIM, TERM, QUESTION, CASE and READING hold the argument, each with `origin`
(`imported`: mirrors nucleation at the pin; `local`: this record's own) and `stated`, the
standing the manuscript cites it with, beside `status`, the standing it has. It is not a
copy of nucleation's schema: a READING carries `warrant` and `defeated_if`, a DISTINCTION
names the entry it `splits`, and local entries can only be created Proposed with a
`promote_when` (the `propose-*` actions). NOTE carries findings, repairs and rulings
needed; CHECK holds native checks, each naming the PRINCIPLE it `implements`.

**Principles, taken in rather than starting from nothing.** Nine principles and guidelines
of the project record (generation 457), cited by label and UUID, Proposed here until the
owner adopts them: DP-006, DP-007, DP-008, DP-010, DP-014, GL-012, GL-014, GL-016, GL-017.
Each check implements one; each repair note names the ones that prompted it. Their text
is in `out/views/principles.md`.

**Phase 1, documenting** (`document.py`): the principles; the manuscript's ten parts; the
281 entries it cites (174 claims, 34 cases, 28 readings, 25 questions, 20 terms) with
520 relations among them; and its own theses from §1.2, GP-1 to GP-3 and the headline
GP-0, in the manuscript's voice, resting where §1.2 rests them. 462 relations whose other
end the manuscript does not cite are counted in `data/import.json`, not dropped (DP-010);
57 of them are `rests_on`, premises of cited claims the manuscript never cites.

**Phase 2, strengthening** (`strengthen.py`): five native checks, then repairs.

| check | principle | severity | before repair | after |
|---|---|---|---|---|
| K-1 citations state the pinned standing | GL-017 | advisory | 80 stale | 0 |
| K-2 an Active claim rests only on Active claims | DP-014 | blocking | holds | holds |
| K-3 local claims rely on a sense, not on a split entry | DP-006 | blocking | holds | holds |
| K-4 rulings waiting on the owner | DP-014 | advisory | none | N-2, N-3 |
| K-5 no ungrounded empirical premise | DP-007 | advisory | none | C-REAL |

## What it found and what changed

1. **Stale citations (K-1, repaired).** The manuscript cites 80 entries as Proposed (one
   question as Open) that are Active (Answered) at the pin. Every one changed standing in
   nucleation's reviews of 2026-12-07 (72) and 2026-12-08 (8), after the manuscript's last
   refresh of 2026-11-25.
   Restated here (N-1); the citations view is what the manuscript should now say. Its prose
   in nucleation, notably the §1.2 firmness paragraph, is not edited by this record.
2. **The owner's tension thesis carries two readings (DP-006, piloted).** CLAIM-1144's
   "inherent" is read strongly (stabilizing identity always costs adaptability) or weakly
   (the two always bear on each other). Split into C-1144S (supposed; CLAIM-1104 objects to
   it) and C-1144W (thesis), bound by D-1, whose observation is A38 §5's cases. GP-2 now
   rests on the weak reading and says so. Which one U20 meant is filed as ruling N-2.
3. **TERM-167 names two kernels (DP-006, piloted).** The kernel under the policy followed
   (T-Vpi) and under admissible revisions of policy (T-Vadm), bound by D-2, told apart by
   (A, budget 3) under the peak budget rule (CLAIM-577, CLAIM-878). GP-3 now uses T-Vpi and
   states that it secures one retuning (N-4). What a change of governance can save is filed
   as C-GOV (demonstrated, Proposed). Whether TERM-167 should say which kernel it means is
   ruling N-3; it was promoted Active on 2026-12-08 with its own note asking that unanswered.
4. **GP-1's synthesis rests on an unstated empirical premise (DP-007).** CLAIM-1173's
   admission answers its restatement defeater with "real regimes ... change the dynamics",
   which no case on the record grounds. Made explicit as C-REAL (empirical, Proposed),
   GP-1 rests on it, and K-5 keeps it visible (N-5). The demonstrated core does not need it.

Splitting an entry into senses is a change of form, so it was done on two entries and not
swept (GL-014). The pilot is for the owner to review.

**Where the argument stands** (`out/views/argument.md`): every imported premise of GP-1 to
GP-3 is Active. What keeps each from being held is one local entry: C-REAL for GP-1 (needs a
case), C-1144W for GP-2 (needs ruling N-2), T-Vpi for GP-3 (needs ruling N-3).

**Not acted on:** 55 cited entries are Unstated, cited with no standing although the
manuscript's README says each step cites its entries with their standing. Many may be
passing mentions; telling which takes reading, so no check was filed for it.

## What it showed about the substrate and SDK

- **Checked transactions are not incremental.** One transaction per filing took over five
  minutes for phase 1 and grew linearly per transaction (23 ms at 70 entries, 70 ms at
  115), almost all in `checked_update`. Batching 40 independent filings per transaction
  (`Filer.batch`) took it to 40 s, at 89 MB peak RSS. Evidence for I1/WS-005.
- **A rejection does not say which check refused.** `Rejected.results` is positional
  (columns and rows); native checks have identities, but the in-process rejection drops
  them. The tests identify the guard by its offending rows.
- **A scheme's `required` is not enforced at create;** only the action's `required` list
  is. `make_profile.py` derives one from the other.
- **Order matters under blocking checks, usefully.** K-3 refused the distinction splitting
  CLAIM-1144 while GP-2 still rested on it; the repair repoints first, then splits.
- **Batching needs care with link indexes:** two links from one source on one field in one
  transaction would take the same index, so `Filer.batch` refuses them and the import
  files links in rounds.
- **No path queries were needed** for one-hop checks, but every relation pattern is an
  assertion join (WS-022).

## Verification

`test_manuscript_record.py`: the profile is the generated one; K-1 finds the 80 stale
citations and the other checks hold before repair; after repair only N-2, N-3 and C-REAL
remain; and each guard fires on sabotage (DP-008): promoting GP-2 is refused by K-2 with
GP-2 → C-1144W as the offending row, repointing GP-3 at TERM-167 is refused by K-3, a
proposal without `promote_when` is refused by the grammar, and a stale restatement is
reported by K-1. With K-2 and K-3 downgraded to advisory, the sabotage test fails.
