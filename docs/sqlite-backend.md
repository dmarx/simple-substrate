# docs/sqlite-backend.md

# Experimental SQLite store

Status: experimental, on the storage-redesign branch stacked on dmarx/simple-substrate#206. It is not merged to `main`. Requirements are in [storage-requirements.md](storage-requirements.md), and diagrams in [storage-design.html](storage-design.html).

## First slice: the store

`substrate_sqlite/` is a new package beside `simple_substrate/`. It uses only the standard library's `sqlite3` (SR-12) and does not import pyoxigraph.

| Requirement | Where | Behaviour |
|---|---|---|
| SR-1 relations | `relation` table | A relation's source and target can be any row, including another relation. Parallel relations are allowed. Paths are one recursive CTE. |
| SR-2 ids and timestamps | every table | Every row has `id`, `created_at` and `updated_at`. A transaction stamps one `at` value on every row it writes. |
| SR-2 removal | `Transaction.remove` | Refused while anything references the row. Removing a text also removes its segments. Each removal is logged in `change`. |
| SR-3 / ADR-006 identity | `uid()` | Every insert needs a UUID from the caller, including the commit's. The store never allocates one. Change-log ids are derived from the commit id. |
| SR-4 transactions | `Store.transaction` | One `BEGIN IMMEDIATE`. Deferred foreign keys and every check are verified once, before `COMMIT`. Any failure rolls back the whole batch and reports every finding. |
| SR-5 scoped checks | temporary `changed(id)` | A check is a SELECT that must return no rows. It can join `changed` to look only at rows this transaction wrote. |
| SR-8 history | `commits`, `change` | One commit row per commit, with no generation counter. Every insert and delete is logged with its row as JSON. |
| SR-9 citable text | `text`, `segment`, `span` | Text is immutable, ordered segments, each a literal or a reference (a foreign key). Spans count code points, with each reference as one unit. |
| SR-15 guards | `Transaction.require` | Refuses a transaction if a row's `updated_at` differs from the one the author read. |
| Values | `value` table | Text or integer only. A value can hang on any row, so a relation can carry a status such as Retired. |

### Choices made in this slice

These differ from, or add to, the design page. Each is easy to reverse.

- **There is no `entity` table.** An entity is a `node` row of kind `entity`. A table holding only an id would carry no information.
- **Change-log rows are not nodes**, so nothing can reference them. Commits are nodes and can be referenced.
- **Rows are immutable for now.** The API inserts and removes but never updates, so `updated_at` always equals `created_at`. Updates arrive when an action needs them, such as reordering a relation's position.
- **`UNIQUE (text, position)` on segments** keeps a text's order unambiguous. It enforces integrity; nothing uses it as a key.
- **Checks are passed to each transaction.** Storing them in the profile, and translating the record's CHECK entries and views to SQL, is later work (exit criterion 2).
- **Reads use a separate read-only connection**, so `Reader.query` cannot write.

## Second slice: Luria ids and mention resolution

`luria_sqlite/` is Luria's side of the new store. It imports `substrate_sqlite` and nothing from `luria_sdk`, so the old store's machinery (contribution format 3, `concurrent.py`, `reconciliation.py`) stays untouched until cutover.

| Requirement | Where | Behaviour |
|---|---|---|
| SR-3 seed | `Seed`, `seed_path` | A random seed and a counter, created on first use in the worktree's private Git directory (`git rev-parse --git-path luria/seed`), so each linked worktree has its own and Git never tracks it. |
| SR-3 contribution id | `Seed.next_contribution` | `uuid5(seed, "contribution/<n>")`, advancing the counter under a file lock. |
| SR-3 row ids | `Contribution.allocate` | `uuid5(contribution, "<operation>/<index>")`. The same contribution document gives the same ids on every run. |
| SR-9 handles | `Contribution.allocate(..., handle=)` | Names a row the contribution creates, so text can cite it before it has a code. |
| SR-9 resolution | `resolve(text, reader, created, handles)` | Finds UUIDs, codes and handles. A UUID resolves if the row exists or the contribution creates it; a code if exactly one row holds it; a handle if the contribution names it. Everything else stays literal. Returns the parts for `Transaction.text` and a `Mention` for every match, with its outcome (resolved, unknown or ambiguous), which is the raw material of exit criterion 11's resolution report. |
| SR-9 rendering | `code_label(reader)` | Shows a reference by the row's current code, or by its id when it has none or more than one. |

### Choices made in this slice

Each is easy to reverse.

- **Codes are `value` rows with field `code`.** Nothing makes them unique; a code held by two rows is ambiguous and stays literal, so dmarx/simple-substrate#207's coincidences surface in the report instead of resolving silently.
- **Handles are written `@name`** (letters, digits, `_`, inner hyphens). `@` after a letter, digit, `@` or `.` is not a handle, so email addresses stay literal. An `@name` the contribution does not define stays literal and is reported as unknown.
- **What counts as a code:** an uppercase letter, then uppercase letters or digits, a hyphen, and digits (`OBS-056`, `ADR-6`), not inside a longer word. Tokens like `SR-9` match, find no row, and stay literal.
- **Segment ids derive from the text id**, `uuid5(text, "segment/<position>")`, so a text needs one allocation, not one per segment.
- **Operation and index are integers.** The operation is its position in the contribution (third slice); the index is 0 for every operation so far.
- **The counter lock uses `fcntl`**, so this slice is POSIX only.

## Third slice: contributions and batches

| Requirement | Where | Behaviour |
|---|---|---|
| SR-14 batches | `Store.batch`, `Batch.commit` | Many commits in one SQLite transaction. Foreign keys and checks are verified once, over every row the batch wrote, and any failure rolls back every commit. `Store.transaction` is a batch of one commit. |
| SR-3 drafting | `draft` | Turns the operations an author writes into a document with every id explicit: operation *i* creates `allocate(i)`, and the contribution's id is the commit id. Drafting the same operations under the same contribution gives the same document. |
| SR-9 ingestion | `draft` | Rows are named by UUID, display code or `@handle`. A text operation's body is resolved by `resolve()`, and the mentions are returned with the document. |
| SR-15 guards | `draft`, `apply_all` | The document records the `updated_at` of every existing row its operations name, plus any listed in `read`. Apply refuses it if one has changed (`Conflict`) or gone (`Missing`). A UUID with no row yet is allowed: apply fails its foreign key until that row merges (`Rejected`). |
| SR-14, SR-3 apply | `apply_all`, `apply` | Applies documents in order as one batch at one `at`, skipping any whose commit already exists, so a retried apply changes nothing. |

The document is plain JSON:

```json
{"id": "<contribution>", "actor": "...", "message": "...",
 "reads": {"<row>": "<updated_at>"},
 "operations": [
   {"op": "entity", "id": "..."},
   {"op": "relate", "id": "...", "source": "...", "predicate": "cites", "target": "..."},
   {"op": "value", "id": "...", "row": "...", "field": "status", "value": "Active"},
   {"op": "text", "id": "...", "parts": ["Follows ", {"ref": "..."}, "."]},
   {"op": "remove", "row": "..."}]}
```

### Choices made in this slice

- **Operations are the store's own:** entity, relate, value, text and remove. Profile actions (what a "record an observation" means in rows) are not modelled yet, so a document does not record an action definition, which SR-15 asks for.
- **What counts as read:** rows the operations name structurally (source, target, row) and rows listed in `read`. Rows only mentioned in text are not guarded: a mention cites identity, not content.
- **Codes and handles must resolve in structural fields**, where an unresolved name is a draft error. In text they stay literal (SR-9).
- **Display codes are not assigned yet.** SR-3 assigns them at merge; that belongs to the merge workflow.
- **No retry for waiting contributions.** A contribution that cites an unmerged row is refused with the rest of its batch; deciding when to try again is the merge workflow's job.

## Not built yet

- Luria: the reingest run that produces exit criterion 11's report.
- The merge workflow, code assignment at merge, and CI preview.
- Profile storage, and the translation of checks and views.
- Historical reads as of a past commit.
- Export, reingest and the round-trip comparison.
