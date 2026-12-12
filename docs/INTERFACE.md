# The public interface

From 1.0.0, Bearings follows [Semantic Versioning](https://semver.org): a breaking change to what is listed here is a new major
version, so a household that pins the `:1` image, and an agent, webhook receiver or script written against 1.0, keep working
through every 1.x. This page lists the interface exhaustively (issue #166). **Anything not listed is internal** and may change in
a minor release: the pages and their URLs, the database schema, the Python modules, the order of rows, log lines.

## What is stable

| Surface | What is stable | Where it is described |
|---|---|---|
| Configuration | the environment variables in `.env.example`, by name and meaning; the `docker-compose.yml` volume layout under `LEDGER_DATA` (`db/`, `brand/`, `seed/`, `import/`, `backups/`) and the container paths they mount at (`db/` at `/var/lib/postgresql`, `brand/` at `/data/brand`, `seed/` at `/data/seed`, `import/` at `/data/import`, `backups/` at `/backups`) | README, "Run it" |
| Seed and settings files | the shape of every seed-directory file and of `settings.zip`; `rules.json` keys (additive only) | README, "Run it"; [`app/schemas/rules.schema.json`](../app/schemas/rules.schema.json) |
| Input formats | the internal format (`YYYY-MM-transactions.csv`, `YYYY-MM-budget.csv`); EveryDollar's exports as the built-in profile; source-profile JSON | README, "The internal format" and "Other budget tools"; `pipeline/sources.py` |
| Data out | dataset **names and fields** at `/api/datasets`, `/api/dataset/{name}` and in `datasets.zip`; `ledger.csv` columns; `/metrics` names | below |
| Health check | `/healthz`: its path, its status code and its response fields and their values | below |
| MCP | tool names, arguments and result fields, and the dataset names `get_dataset` serves | README, "Connect an agent"; `app/mcp_endpoint.py` |
| Webhooks | event names, payload fields and the signature headers | [WEBHOOKS.md](WEBHOOKS.md) |
| CLI | `python -m app.admin` commands, flags and exit codes; `python -m pipeline.import_exports` and `python -m pipeline.sources`; the standalone `pipeline/*.py` invocations | below |
| Theming | the brand token contract and the files a kit mounts in `BRAND_DIR` | [BRANDING.md](BRANDING.md), [DESIGN.md](DESIGN.md) "Foundations" |
| Upgrades | 0.9.x → 1.0.0 needs one database step, Postgres 16 → 18 (#252; [UPGRADING.md](UPGRADING.md), 1.0.0). From 1.0.0, any 1.x upgrades to any later 1.x by pulling the image. Migrations stay forward-only and apply at start | [UPGRADING.md](UPGRADING.md) |

## The rules

- **Additive is minor.** A new dataset, field, MCP tool or argument with a default, rule key, event, payload field, command, flag,
  environment variable, seed file or metric. A consumer must ignore fields and events it does not know.
- **Breaking is major.** Removing or renaming anything listed here, or changing a field's meaning or units (dollars to cents,
  budget month to calendar month, a sign), or making an optional argument or setting required, or changing an exit code's meaning.
- **Deprecation.** A deprecated item is kept for at least one minor release after it is marked. It is marked here, with the
  release that deprecated it and what replaces it, and the app logs a warning once at start when an install uses it (a deprecated
  environment variable or rule key, say). It is removed only in a major release. Nothing is deprecated at 1.0.0.
- **Fixes are not breaking.** Correcting a figure that was wrong (a reconciliation bug, a misclassified row) changes values, not the
  interface; the release notes say what moved.

The privacy line holds across all of it (AGENTS.md): only derived figures leave the box through the review provider, MCP and
webhooks. Nothing on this page widens it. An API token is a separate matter: a `read` token reads every `/api` dataset below,
account names included (`balances`, `payoff`, `verify`), for the household's own scripts; an `mcp` token reads only what MCP serves.

## The names

The field lists, arguments and flags are in [`tests/fixtures/interface.json`](../tests/fixtures/interface.json), the snapshot the
test below checks; it is the record of the interface at each release.

**Datasets** (each served at `/api/datasets`, `/api/dataset/{name}` and as `{name}.json` in `datasets.zip`; fields are the top-level
keys of a dataset's rows): `balance_totals`, `balances`, `before_after`, `budget_items`, `build_meta`, `by_person`, `cat_month`,
`cat_quarter`, `cat_year`, `coming_up`, `cpi`, `debt_to_income`, `debts`, `decision_summary`, `decisions`, `emergency_fund`,
`employer`, `events`, `exclusions`, `goal_config`, `goals`, `item_trend` (from 1.1.0), `item_year`, `look_ahead`, `monthly`, `net_worth`, `payoff`, `people`,
`plan_suggestions`, `planned_purchases`, `quarter_review`, `quarterly`, `reconciliation`, `recurring`, `review`, `slush`, `tax`,
`verify`, `year_review`, `yearly`, `yearly_bills`. A field that is sometimes absent from a row (an optional `person`, say) is still
a field. Rows' order, and the shape inside a nested value, are not frozen by the test but follow the same rules on review.

**MCP tools**: `list_months`, `get_dataset`, `month_summary`, `category_trend`, `goals`, `review`, `review_instructions`,
`save_review` (needs a review scope, `read+review` or `mcp+review`). `get_dataset` serves every dataset above except `balances`, `build_meta`,
`goal_config`, `payoff` and `verify`; `coming_up`, `look_ahead`, `planned_purchases`, `quarter_review` and `yearly_bills` are served
without account names, so their MCP fields are recorded separately (`mcp_datasets` in the snapshot).

**API token scopes**: `read`, `read+review`, `mcp`, `mcp+review` (added in 1.0.0, #300). `read` reads every route a token can use:
`/api/datasets`, `/api/dataset/{name}` (every dataset above, account names included), `/api/status`, `/api/build`, `/metrics`,
the schemas and `/mcp`. `mcp` reads `/mcp` and, at `/api/datasets` and `/api/dataset/{name}`, only the datasets `get_dataset` serves
with the same fields (`mcp_datasets`); any other dataset is a 404 and every other route a 403. `+review` adds `save_review`.

**Webhook events**: `build.completed`, `review.stored`, `months.missing`, `checkin.completed`, `test`. The headers
`X-Ledger-Event`, `X-Ledger-Delivery`, `X-Ledger-Timestamp` and `X-Ledger-Signature` and the signing scheme are stable too.

**Commands** (`python -m app.admin <command>`): `import-mapping`,
`set-rules`, `set-events`, `set-goals`, `set-cpi`, `set-household`, `set-accounts`, `set-balances`, `set-appearance`, `export`,
`export-mapping`, `draft-mapping`, `add-mapping`, `export-settings`, `rebuild`, `import`, `rename-category`, `rename-canonical`,
`move-canonical`, `set-debt-type`, `set-fund` (from 1.1.0), `checkin`, `decisions`, `yearly-bills`, `purchases`, `yearly-checklist`, `quarter`,
`by-person`, `tax`, `new-token`, `list-tokens`, `revoke-token`, `preview-mapping-migration`. What a command prints for a person to
read may change; what it prints for a script (`new-token`'s token alone on stdout, `export`'s file contents) may not.
Exit codes: 0 done; 1 refused (the validation message is printed), nothing to act on (no build yet, no such token or item), or a
rebuild or import that failed or does not reconcile; 2 usage: an unknown command or flag, a missing argument, or a period in the
wrong form (`quarter 2026Q3`, `by-person April`); 75 a rebuild is already running. `checkin status` is a question rather than an
action: it exits 0 when the month's check-in is done, 1 while steps are still to do, and 2 when the month is refused.

**Other command lines**: `python -m pipeline.import_exports [--profile NAME] [--dry-run] PATH…` (exit 0 when every file loaded and
the ledger reconciles, 1 otherwise); `python -m pipeline.sources propose …` and `python -m pipeline.sources normalize …`; and the
four standalone scripts `build_ledger.py`, `aggregate.py`, `make_datasets.py`, `make_budget_items.py`, run in order with
`python -I` in a working directory that holds `txns/`, `summaries/` and the reference files (AGENTS.md, "Invariants").

**Environment variables** (`.env.example`): `LEDGER_DATA`, `POSTGRES_PASSWORD`, `SESSION_SECRET`, `BASE_URL`, `OIDC_ISSUER`,
`OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET`, `ALLOWED_GROUPS`, `EDITOR_GROUPS`, `MAX_UPLOAD_MB`, `SESSION_MAX_AGE`,
`GROUP_RECHECK_SECONDS`, `CSP_STYLE_SRC`, `CSP_FONT_SRC`, `CSP_IMG_SRC`, `ANTHROPIC_API_KEY`, `REVIEW_MODEL`, `REVIEW_PROVIDER`,
`REVIEW_BASE_URL`, `REVIEW_API_KEY`, `REVIEW_MAX_TOKENS`, `FEEDBACK_REPO`, `AUTH_DISABLED`, `I_KNOW_AUTH_IS_OFF`, `LOG_FORMAT`,
`BACKUP_KEEP_DAYS`, `BACKUP_INTERVAL_HOURS`, `FORWARDED_ALLOW_IPS`. The compose file also sets `DATABASE_URL`, `BRAND_DIR`, `SEED_DIR` and
`IMPORT_DIR` for the container; their names are stable too. A default may change in a minor when the release notes say so.

**`settings.zip`** (and `python -m app.admin export-settings DIR`, and a seed directory): `item_mapping.csv`, `cpi_u.csv`,
`goals.json`, `events.json`, `accounts.csv`, `checkins.json`, `decisions.json`, `yearly_bills.csv`, `tax_payments.json`,
`tax_outcomes.json`, `yearly_checklist.json`, `appearance.json`, `rules.json`, `household.json`, `manifest.json`. A
`settings.zip` from any 1.x seeds any later 1.x. A seed directory may also hold `review.json` and `balances.csv`.

**`ledger.csv`** columns, in this order: `BudgetMonth`, `CalendarMonth`, `Date`, `Group`, `Item`, `Type`, `CanonicalItem`,
`Category`, `Flow`, `Merchant`, `MerchantNorm`, `Amount`, `AmountReal`, `Earner`, `Payer`, `Employer`, `IsTransfer`, `IsPlug`,
`TransferPair`, `InTotals`, `HasNote`, `Note`, `SourceFile`, `SourceRow`. From 1.2.0 it takes an optional filter, the rows behind one
figure: `item=` (a canonical item) or `category=`, and `m=YYYY-MM` or `from=`/`to=`; the columns are the same.

**Metrics** at `/metrics`: `ledger_months_loaded`, `ledger_months_missing`, `ledger_last_build_ok`,
`ledger_last_build_duration_seconds`, `ledger_last_build_timestamp_seconds`, `ledger_reconciliation_problems`,
`ledger_last_review_timestamp_seconds`.

**`/healthz`**, which the image's `HEALTHCHECK` polls: a `GET` that needs no sign-in and answers `200` with a JSON object
`{"ok": true, "last_build": …}` whenever the app can query its database. `ok` is always `true`: it says the app is up, nothing more.
`last_build` is the outcome of the newest finished build: `none` before the first, `ok`, or `failed`. A failed build shows only
there, never in the status code, so a bad month of data does not get the container marked unhealthy. When the app cannot reach its
database the request fails (a `500`, or no answer within the health check's five seconds); there is no other status. The response
fields are recorded in the snapshot (`http`).

**Not covered**: the pages and their routes; `/api/status` and `/api/build`;
the layout of `sources.zip` beyond holding each uploaded file as it was uploaded; the review prompt and the figures sent to a
review provider; the database schema, which only the app's migrations change.

## The snapshot test

`tests/test_interface.py` builds the sample household (`examples/sample-household/`, what a first-time user loads), saves a review
over MCP, and builds a second, small household with a reconciliation problem and an item mapped `verify`, so every dataset has rows.
From those it records, in `tests/fixtures/interface.json`:

| Section | Records |
|---|---|
| `datasets` | each dataset's name and field set, from `/api/datasets` (and checks `datasets.zip` holds the same names) |
| `mcp_tools`, `mcp_results`, `mcp_datasets` | MCP tool names and arguments; each tool's result fields; each dataset's fields as `get_dataset` serves them |
| `webhooks` | every event the app sends (found where the code sends one) and its payload field names, `figures.income` and the like for nested ones |
| `rules_json` | the keys of `rules.schema.json`, nested ones as `employers[].match` |
| `cli` | every `python -m app.admin` command and action, with its flags, positionals (`<month>`) and choices (`--kind=save`) |
| `env` | the variable names in `.env.example`, commented ones included |
| `settings_zip_files` | the file names in `settings.zip` |
| `ledger_csv`, `metrics` | the `ledger.csv` header, in order; the `/metrics` names |
| `http` | the fields of the `/healthz` response |

It compares what the code produces now with the snapshot:

- **A removal or rename fails** unless the change is marked breaking: a pull request title with `!:` (`feat!: …`) or containing
  `BREAKING CHANGE`. CI passes the title to the test in `PR_TITLE`, and reruns the test when
  the title or base branch is edited ("Re-run jobs" replays the old title, so it does not count). On a pull request it also compares with the base branch's
  snapshot, so regenerating the snapshot does not hide a removal.
- **An addition fails until the snapshot is regenerated**: `UPDATE_INTERFACE=1 python -m pytest tests/test_interface.py`, then read
  `git diff tests/fixtures/interface.json` and commit it with the change (like `UPDATE_GOLDENS` for the pipeline). Regenerating
  refuses to drop a name unless `PR_TITLE` carries the breaking marker: `PR_TITLE='feat!: …' UPDATE_INTERFACE=1 python -m pytest
  tests/test_interface.py`.

A change of meaning or units passes the test, because names alone cannot show it; review catches it, and the PR is titled as
breaking all the same. A test also checks that this page names every dataset, tool, event, command, variable, file and metric the
snapshot holds, so a new one is listed here in the same change.
