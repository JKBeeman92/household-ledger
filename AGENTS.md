# AGENTS.md — working in this repo

Bearings (the repository is still `household-ledger`) is a FastAPI + Postgres app around a small, file-based budget pipeline. Read this before changing anything.

## Invariants
- **Raw exports are facts; everything else is derived.** Month-end balances typed by a person (`balances`, #143) are facts too: a
  correction replaces the month's row and keeps the old one in `balance_history`, and the build never writes there. Never edit rows in `transactions`/`budget_items`; fix the mapping or
  rules and rebuild. For a source read through a profile (#96) the fact is the uploaded file in `source_files.content`; its rows
  are re-derived from it only by `reapply_profile`, never edited. `ledger` and `datasets` are truncated and rewritten on every rebuild.
- **Budget month, not calendar month**, everywhere.
- **Reconciliation must stay clean**: Σ transactions per envelope == BudgetItems Spent. A change that breaks this is wrong.
- `pipeline/*.py` must keep working as standalone scripts on a folder of CSVs (`python -I build_ledger.py` etc.), in the **internal
  format** (`txns/YYYY-MM-transactions.csv`, `summaries/YYYY-MM-budget.csv`, ISO dates; EveryDollar's names and dates are read too:
  `pipeline/filenames.py`, which the scripts import from beside them). They read `item_mapping.csv`, `cpi_u.csv`, `events.json`,
  `rules.json` from the working directory and know nothing about the DB.
- The dashboard page (`app/web/templates/dashboard.html`) talks to data only through `dash.data()/calc()/draw()` from
  `dash-shim.js`. Add a dataset by emitting it from `make_datasets.py`; the shim exposes every row of `datasets` automatically.
- The look follows `docs/DESIGN.md`: the rules every page keeps, and the token contract a brand kit fills. Colours, typefaces and sizes
  come from the kit's tokens; never type one into `app.css` or a page. Flourish words come from `words`, glyphs from `glyph()`.
- No secrets in the repo. `.env` is ignored; `.env.example` holds placeholders only.

## Long lists
A list that grows with the household's data (mapping rows, categories, canonical items, accounts, balances, events, goals, files, findings)
is **the last thing in its panel**: forms, tools, hints and other sections go above it or into a sub-tab of their own, and a tab never
holds two. Its own Save button may follow it. Where a page must stack sections (Close a month), a long list sits behind a count instead
(`<details>` whose summary says how many, open only when short), so what comes after it is a short scroll away. Mark such a list
`data-list="unbounded"`; `tests/test_long_lists.py` checks every one on the pages it renders. A list long enough to scan gets a filter box.
Sub-tabs keep their place in the URL (`/settings#mapping/debts`), so a flash after a save and a link in the docs land on them.

## UX review
Any change to what a household sees (a template, `app.css`, `settings.js`, `dash-shim.js`, the dashboard page, or the copy and
flashes in a route) gets a UX critique before its PR is merged: run the saved workflow `ux-critique` (`.claude/workflows/ux-critique.js`)
with the app running on the sample household (step 2 of "Checking a change"). It finds the surfaces the diff touches (and stops
to ask above eight), takes every screenshot and the mechanical checks (console errors, sideways scroll, phone targets, contrast) in
code with `.claude/workflows/ux-shots.js`, has one critic per surface look through five lenses (flow, copy and hierarchy, WCAG 2.1 AA,
phone width and both modes, and conformance to `docs/DESIGN.md`), has one skeptic per surface try to refute the high and medium
findings, and returns a fix plan; lows pass through unverified. Keep it to the PR's own change (the default base, `origin/main`):
a release adds `release: true` for one cross-page pass, not a re-critique of every PR. `docs/DESIGN.md` is the law it judges by: a finding names the rule it breaks
(`DS-SHEET-1`), or is marked a judgement. A change that needs a new rule adds it to `docs/DESIGN.md` in the same PR. Fix what survives in the same PR, or say in the PR why not; items it marks as the owner's
decision go to the owner. The PR's "How I checked it" names the run and what it found.

## Schema changes
Never edit an applied file in `db/migrations/`; add `NNNN_name.sql`, where NNNN is the 4-digit GitHub issue number (`0022_source_file_history.sql`).
`app/db.py` applies, at start and under an advisory lock, every file not yet in `schema_migrations`, in filename order, each in its own
transaction; a failure aborts start-up and leaves that file unrecorded. Out-of-order numbers from parallel branches still apply.
Derived tables (`ledger`, `datasets`) may be dropped and rebuilt by a migration; raw tables (`source_files`, `transactions`,
`budget_items`, `balances`) and reference tables (`item_mapping`, `categories`, `canonical_items`, `cpi`, `goals`, `life_events`, `settings`, `reviews`, `renames`, `accounts`, `appearance`) must migrate their data.
The mapping is written only through `pipeline/mapping_store.py`, which keeps a canonical item in one category; readers use the `mapping_rows` view.
Accounts and month-end balances are written only through `pipeline/accounts_store.py`; a corrected balance keeps the old value in `balance_history`.

## Done means
A change that adds a dataset, or a reference or raw table, is done only when its PR answers each line below with *done* or
*not, because …*. The data leaves the app through each of these places; the list is how none of them gets forgotten.

1. **Dataset**: emitted by `pipeline/make_datasets.py`, so the page reads it through `dash.data()`, never a route of its own.
   From 1.0.0 it is also in the dataset-schema snapshot test: regenerate `tests/fixtures/interface.json` with `UPDATE_INTERFACE=1`
   and name the dataset in `docs/INTERFACE.md` (`tests/test_interface.py`). A removed or renamed field is a breaking change.
2. **Review**: in `build_context` (`app/review.py`), or a stated reason why not (e.g. balances are sent, account names are not).
3. **MCP**: in the `DATASETS` allow-list (`app/mcp_endpoint.py`) with `tests/test_mcp.py` updated, or a stated reason why not.
4. **Exports**: a dataset is in `datasets.zip`, a raw table in `sources.zip` (`app/routes/export.py`); a reference table is in
   `settings.zip` (`app/settings_export.py`) and read back by the seed loader (`seed_reference_tables`, `pipeline/run_pipeline.py`).
5. **CLI**: anything an editor can set on a page can be set with `python -m app.admin`.
6. **Webhooks**: whether `figures` in `build.completed` should carry it (`docs/WEBHOOKS.md`); usually not.
7. **Sample household**: `examples/sample-household/generate.py` produces data that exercises it, so the first-run dashboard shows
   it and the goldens and `tests/test_sample_household.py` test it.
8. **Upgrade note**: a line in `docs/UPGRADING.md` under the coming release if a migration touches existing data.
9. **Docs**: the README section that covers the feature (and, from 0.6.0, the check-in guide).

**The privacy line**, which every line above respects: only derived figures leave the box (review provider, MCP, webhooks).
Transactions, merchants and notes never do. Exports are the one exception, and they go only to a signed-in user of this install.

## Adding a household-specific rule
Put it in `rules.json` (and the `RULES` dict defaults in `build_ledger.py`) rather than in code, so other households can change
it on the Settings page.

## Checking a change
1. `DATABASE_URL=<throwaway database> python -m pytest -q` (`requirements-dev.txt`; see CONTRIBUTING.md). Goldens change only deliberately (`UPDATE_GOLDENS=1`).
2. `uvicorn app.main:app --reload --no-proxy-headers --no-access-log` with `AUTH_DISABLED=true` against a local Postgres.
3. `python -m pipeline.import_exports <dir>` on a set of exports; it exits non-zero if reconciliation fails.
4. Open the page in day and night; no console errors; every tab draws.

## Month-to-month operation (what a session is usually for)
A new month arrives as two CSVs. Upload them on **Close a month**. If the build log says UNMAPPED, add the item on the Settings
page (reuse existing canonical names), rebuild, then press **Generate review**. The pipeline's standing rules and targets live in
the database, not in prompts — read them there.

## Commits, releases, images
- **Conventional Commits**, enforced on PR commits and the PR title: `feat:`, `fix:`, `perf:`, `refactor:`, `docs:`, `chore:`, `ci:`,
  `build:`, `test:`. A breaking change is `feat!:` or a `BREAKING CHANGE:` footer. PRs are squash-merged, so the PR title is what
  release-please reads.
- **Releases are automatic.** release-please keeps a `chore(main): release x.y.z` PR open on `main`; merging it tags `vx.y.z`, writes
  `CHANGELOG.md`, bumps `version.txt`. `feat` bumps minor, `fix` bumps patch, a breaking change bumps major
  (`docs/INTERFACE.md` says what counts). A `"release-as"` pin in `release-please-config.json` comes out in the first PR after
  the release it names (`tests/test_release_config.py` warns while it equals the released version, and fails once it is behind).
- **Dependency updates**: Dependabot titles a runtime update (`requirements.txt`, the Dockerfile's base image) `fix(deps)`, so merging it
  opens a patch release; an update of only dev and test packages is `chore(deps)`, of GitHub Actions `ci(deps)`, and neither releases.
- **Images**: every push to `main` publishes (amd64 + arm64) `ghcr.io/jkbeeman92/bearings:latest` and `:sha-<short>`; a release additionally
  publishes `:x.y.z`, `:x.y`, `:x`. Deployments that want stability pin `:x`; `:latest` follows `main`.
