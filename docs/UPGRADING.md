# Upgrading

Every upgrade, whatever the version:

1. Read the section for each release between yours and the new one, below.
2. Take a backup: `docker compose --profile backup run --rm -e BACKUP_ONCE=1 backup` (or the manual dump in the README, "Backups").
3. Change the image tag in `docker-compose.yml` to the new release, then `docker compose pull && docker compose up -d`, then
   `docker compose logs -f ledger`. Pending migrations apply at start, in
   order, each in its own transaction; a failed one stops the start-up and is named in the log.
4. Run the checklist in [`FIRST-RUN.md`](FIRST-RUN.md).

Migrations are not reversible. To roll back, pin the previous image tag in `docker-compose.yml` and restore the backup from step 2.

Upgrading several releases in one step works: every pending migration applies at the first start, in order.
`tests/test_upgrade_path.py` starts the current code on a populated 0.3.0 database and checks that every migration applies, that
no export row or setting is lost, and that the rebuilt figures equal a new install's from the same files. Read each section
between your release and the new one all the same: some ask for something before the upgrade (0.5.0) or after it.

## 1.1.0

Nothing to do by hand. One migration applies at start:

- **Sinking funds** (#318, `0318_sinking_fund.sql`): canonical items gain a sinking-fund mark, off for every existing one. Exports of
  the mapping (`settings.zip`, the CSV download, `export-mapping`) gain a seventh column, `Fund` (`yes` or empty); five- and
  six-column files still import and leave marks alone. Until you mark one (Settings → Item mapping → Canonical items, or
  `python -m app.admin set-fund NAME yes`), only an envelope a yearly bill names as its fund is treated as one.

## 1.0.0

### The database moves to Postgres 18 (one time, by hand)

1.0.0 runs its database on Postgres 18; every release before it ran 16. A database directory written by one major version does not
start under another, and from 18 the image also keeps its files in a different place (`/var/lib/postgresql/18/docker`, under one
mount at `/var/lib/postgresql`). So this upgrade is a dump of the 16 database and a restore into a new directory, `db/`, beside the
old `postgres/`. The old directory is not touched, which is what makes the rollback below work. It takes a few minutes for a
household's database.

Run every command below in the directory that holds your `docker-compose.yml` and `.env`. `db/`, `postgres/` and `backups/` live
in your `LEDGER_DATA` directory (`./data` if you never set it); the commands write it as `$D`, so set that first, e.g.
`D=/srv/ledger`. The dumps in `backups/` are readable only by root, so every command reads them inside the `backup` container, which
has them mounted, rather than through your shell. If your compose file has no `backup` service, add it from the 0.9.x release's
file first (it is a profile, so a plain `up` does not start it), or take the manual dump in the README ("Backups") and restore it the
same way.

1. **On 0.9.x, still running, take a dump and check it:**

   ```sh
   docker compose --profile backup run --rm -e BACKUP_ONCE=1 backup
   docker compose --profile backup run --rm -T backup 'ls -l /backups'   # the newest ledger-<UTC time>.dump, written just now
   docker compose --profile backup run --rm -T backup 'pg_restore --list /backups/ledger-YYYYMMDDTHHMMSSZ.dump' | grep -c 'TABLE DATA'
   ```

   The last line must print a number well above zero. Keep a second copy of the settings too: **Close a month** → `settings.zip`,
   or without a browser

   ```sh
   docker compose exec -T ledger sh -c 'python -m app.admin export-settings /tmp/s && tar -C /tmp/s -cf - .' > settings-0.9.tar
   ```
2. **Stop everything and keep the old compose file:** `docker compose --profile backup down`, then
   `cp docker-compose.yml docker-compose.yml.0.9`. That copy is what the rollback starts, so it must be your 0.9.x file as it ran:
   its `ledger` image is 0.9.x and its `ledger-db` is `postgres:16-alpine` on `postgres/`.
3. **Take 1.0.0's `docker-compose.yml`** (from the release). If you edited yours, carry your edits over by hand; the lines that
   change are the `ledger` image tag, `ledger-db`'s `image`, `volumes` and `healthcheck`, and `backup`'s `image`.
4. **Start only the new, empty database:**

   ```sh
   mkdir -p "$D/db" && chmod 755 "$D/db"
   docker compose up -d ledger-db
   ```

   then wait for `docker compose ps ledger-db` to say `healthy`. It creates the `ledger` database and user from `.env`, as on a first
   install. `db/` must be enterable by others (755): from 18 the image runs as its own `postgres` user *inside* `db/`, and a `db/`
   made under a strict umask (700 or 750) leaves `ledger-db` restarting for ever with *"mkdir: can't create directory
   '/var/lib/postgresql/18/': Permission denied"* (`docker compose ps` shows `Restarting`, never `unhealthy`). To keep the data
   private, restrict `$D` itself, not `db/`.
5. **Restore the dump into it**, in one transaction:

   ```sh
   docker compose --profile backup run --rm -T backup 'pg_restore --no-owner --single-transaction -d ledger /backups/ledger-YYYYMMDDTHHMMSSZ.dump'
   echo $?
   ```

   `pg_restore` prints nothing when it succeeds (Compose's own `Container … Created` lines are not its output) and `echo $?` shows
   `0`. If `pg_restore` prints an error, nothing was restored: do not run it again into the same `db/`, and do not go on to step 6.
   Run `docker compose down` and `sudo rm -rf "$D/db"`, and start again from step 4.
6. **Start the app:** `docker compose up -d && docker compose logs -f ledger`. Any migration newer than your release applies now,
   as for any upgrade; if the log shows none, that is expected (the restore brought your 0.9.x schema, and 1.0.0 may add none).
7. **Check it:** `docker compose exec ledger python -m app.admin rebuild` must exit 0 (every month reconciles), and the
   [`FIRST-RUN.md`](FIRST-RUN.md) checklist must pass. If you run the nightly backup, start it again, now on 18:
   `docker compose --profile backup up -d`, and `docker compose logs backup` must show `backup written`.

**Rolling back**, at any step: `docker compose --profile backup down`, `cp docker-compose.yml.0.9 docker-compose.yml`,
`docker compose up -d` (and `docker compose --profile backup up -d` if you run the nightly backup). That is 0.9.x on the untouched
`postgres/` directory; anything entered on 1.0.0 is not in it.

**Afterwards.** Delete `postgres/` and `docker-compose.yml.0.9` only once a month has closed cleanly on 1.0.0 and a dump written on
18 is in `backups/` and copied off the machine (`postgres/` is owned by the database container's user: `sudo rm -rf "$D/postgres"`).
`db/` is the database from now on. A later move to Postgres 19 can then upgrade in place within `db/`; it will have its own note here.

**Two shortcuts go wrong**, and neither loses data as long as you go back to step 1 rather than on:

- **Changing `ledger-db`'s image to 18 but keeping its old `volumes` line.** `ledger-db` stops at start with *"Error: in 18+, these
  Docker images are configured to store database data in a format which is compatible with pg_ctlcluster"*, and the app waits for
  it.
- **Taking 1.0.0's compose file and skipping the restore.** The app starts on the new, empty `db/` and shows a first-run household.
  With exports in your import directory it also loads them all into that empty database and logs *"import dir … the rebuild after
  them failed: N item(s) have no mapping"*. Don't act on that message: it is about the wrong database. Your data is still in
  `postgres/`, but no dump of it was taken, and the newest file in `backups/` may be old or, if the backup service ran, a dump of
  this empty database. Do not restore it. Run `docker compose --profile backup down` and `sudo rm -rf "$D/db"` first.

In both cases, put back your 0.9.x compose file as a whole: the release's file, or yours with the `ledger` image on the 0.9.x tag
**and** `ledger-db` and `backup` on `postgres:16-alpine`, `ledger-db`'s volume `${LEDGER_DATA:-./data}/postgres:/var/lib/postgresql/data`.
Starting the 1.0.0 app on `postgres/` would apply its migrations there, and the rollback needs `postgres/` as 0.9.x left it. Then
`docker compose up -d` and follow the steps from step 1.

### A finished check-in keeps its figures

Migration `0300_checkin_figures.sql` adds a `figures` column to `checkins`; it changes no existing row. From 1.0.0, finishing a
check-in keeps the month's income, living spend, debt payments and net kept, and the check-in says **Restated since the check-in**
when they change later. Check-ins finished before the upgrade have no figures and show no note; reopen and finish one again to start
watching it. `settings.zip` carries the figures in `checkins.json`; an older `checkins.json` without them still loads.

### Sign out is a button that posts

`/logout` now ends a session only on a `POST` that carries the page's form token, so another site can no longer sign a household
member out with a link or an image. The **Sign out** button does this for you. A bookmark or a script that opens `/logout` with a
`GET` now gets a page with the Sign out button (one press) instead of being signed out, or `/signed-out` if no one is signed in.
Nothing changes at the identity provider: its `post_logout_redirect_uri` is still `/signed-out`.

### MCP and the review no longer name an account

Three places still carried an account's name out of the box, against the privacy line: the `goals` dataset (and the `goals()` tool)
named the account a dated goal is saved in, and a decision on a debt named the account in `target.debt`, both over MCP and in the
review's decisions. From 1.0.0 MCP serves such a goal with `funded_by` null, as `planned_purchases` already did, and a decision's
`target.debt` is the debt's type ("Student loan"; "A debt" for no type or `other`), as `coming_up` labels a payoff. The look ahead's
`coming_up` over MCP uses the same type-only labels. An agent that matched those fields to an account's name sees the type instead.
Nothing changes on the page, in `datasets.zip` or in the database.

## 0.9.0

- **Money held for someone else** (#107): no migration. Five new rules have defaults: `pass_through_multiple` (5),
  `pass_through_income_share` (1.0), `pass_through_floor` (250), `pass_through_quiet_share` (0.01) and `pass_through_window` (3);
  an empty value turns the check off (the window: only its evidence; the quiet share: only its part). After the first rebuild,
  Close a month may list months where an item that is usually quiet (its usual month at most a hundredth of the household's usual
  monthly income) and not excluded took in more than a month of that income, with what went back out through it after as evidence;
  nothing else changes. The income share defaults to a whole month because, on a real back catalogue, a tenth listed the
  household's own one-off deposits into sinking funds and project envelopes (about a sixth to a half of a month's income each)
  beside the one real case (about two and a half months' income, under a third of it paid back out through the item); lower it, to
  0.1 say, to catch smaller sums held for someone else, such as a group gift. Items in a `loan_categories` category are left out.
  A refund on an item whose usual month is over that hundredth (groceries, eating out) is not listed; one over a month's income on
  an item usually empty, or on a small everyday one (a subscription envelope), is: leave it as it is. Money held for someone else
  in an envelope the household also uses every month is missed; an empty `pass_through_quiet_share` looks there too. A quiet share
  of 0, or a household whose exports record no income, looks only at items that are usually empty.
- **Pipeline rules check their maximums**: a rule saved above the maximum the rules schema states for it (`yearly_bill_tolerance`,
  `yearly_bill_min_years`, `decision_partly_over`, `decision_partly_share`, `assumed_growth_pct`, `year_start_month`, and the new
  `pass_through_income_share`, `pass_through_quiet_share` and `pass_through_window`) is now rejected on the next Pipeline rules
  save; lower it to save.
- **Chart colours and hidden names** (#132, `0132_appearance.sql`): a new table only; no existing data is touched, and with no rows
  every chart draws as before. Settings gains a Chart appearance tab; `settings.zip` gains `appearance.json` (read back by the seed
  loader), the command line `set-appearance FILE` and `export appearance`. No rebuild is needed: the pipeline never reads it.
- **Life events on the timeline** (#140, `0140_life_event_on_chart.sql`): one column on `life_events`, `on_chart`, NOT NULL with
  default true, so every existing event stays on the charts exactly as before. Settings → Life events gains an **On the chart**
  column; `events.json` (in `settings.zip`, a seed directory and `set-events`) carries `"on_chart": false` only for an event switched
  off, so an older file still loads and puts every event on the chart. The Overview's markers merge within a month, take keyboard
  focus, filter by kind and person, and end in a Coming up strip; rebuild once if you switch an event off before the next build.
- **One way off the charts for a life event** (#235, `0235_event_kind_hide_to_on_chart.sql`): Chart appearance no longer has a hide
  switch for life-event kinds; a kind keeps its colour. The migration turns each kind you had hidden into **On the chart** = no on
  every event of that kind (and patches the stored `events` dataset the same way), then clears the kind's hide flag, dropping the row
  if it held no colour: the charts look the same after the upgrade, and those events now read "not on the chart" in Settings → Life
  events and the list under the chart. A viewer's "show" no longer brings them back, and such a kind leaves the Overview's Kind chips
  until one of its events is on the chart again (a viewer's remembered chip for it falls back to All); switch an event on again in
  Settings → Life events. No rebuild is needed. An older `appearance.json` with `"hidden": true` on an `event_kind` still seeds (from
  a seed directory or `settings.zip`) and is converted the same way; `set-appearance` and the Settings save refuse it with a message
  saying where to switch an event off, so before replaying an older `export appearance` with `set-appearance`, drop `"hidden"` from
  its `event_kind` rows and switch those events off in Settings → Life events.
- **Before and after a life event, and the new normal** (#159, `0159_new_normal.sql`): adds `life_events.new_normal`, false for every
  existing event; nothing is marked for you, so every average reads as before until the household marks one (Settings → Life events).
  Rebuild once (Close a month → Rebuild) for the new `before_after` dataset; until then the Overview card asks for a rebuild. The
  `emergency_fund`, `look_ahead` and `plan_suggestions` rows gain fields that name the window (`outgo_from`, `outgo_since`,
  `pace_since`, `avg_from`, `avg_months`, `avg_since`); `events.json` in `settings.zip` carries `"new_normal": true` only where set,
  and an older `settings.zip` seeds as before. Agents reading the review context see a `new_normal` entry in the six months after a
  marked event.
- **The averaging window** (#236): no migration. A marked new normal moves the pace, the emergency fund's outgo and the suggested plan
  only once six budget months after it are loaded (it was three), and not after twelve months have passed. The window always
  includes the latest month, so the suggested plan's average and the Last month tab's "Against the recent average" now count the
  closing month too (they left it out) and say the same count as the pace. Rebuild once: `look_ahead` (`pace_switch`,
  `pace_switch_since`, `pace_switch_event`), `emergency_fund` (`outgo_switch*`),
  `plan_suggestions` (`avg_switch*`) and `year_review`'s `ahead` gain the month the averages will move; the review context gains
  `averaging_window` while a new normal moves the window or is about to. A household that marked an event three to five months ago
  sees its averages back on the last 12 until the sixth.
- **Two people at the table** (#156): no migration. Rebuild once after upgrading to emit `by_person` (in `datasets.zip`, the review
  and MCP). It is empty, and the Last month tab's By person card and the check-in's By person lines absent, unless the People rule
  names two or more people.

- **API tokens from the command line** (#248): no migration. `python -m app.admin new-token NAME --owner EMAIL [--scope read|read+review]`
  prints a new token alone on standard output, for an install nobody can sign in to; `list-tokens` and `revoke-token NAME` (or `--id ID`)
  list and revoke them. The owner must be an editor the install knows (an unexpired sign-in or a live token of theirs, or the dev user
  with `AUTH_DISABLED=true`). Settings → API tokens works as before.

## 0.8.0

- **The withholding check** (#153, `0153_tax_outcomes.sql`): a new table only. `settings.zip` gains `tax_outcomes.json`; a new rule,
  `withholding_note_at`, defaults to 1000. It is filled from the annual check-in's tax outcome item, or the CLI.

- **The annual check-in** (#157, `0157_yearly_checklist.sql`): two new tables, the yearly checklist (seeded with seven items) and its
  ticks; nothing existing changes. Rebuild once to emit `year_review` (in `datasets.zip`, the review and MCP). `settings.zip` gains
  `yearly_checklist.json`. The year's last budget month (December unless `year_start_month` says otherwise) adds two check-in steps.

- **A look ahead** (#148): no migration. Rebuild once after upgrading to emit `look_ahead` (in `datasets.zip`, the review and MCP);
  `payoff` rows gain the debt's `apr`. A new rule, `assumed_growth_pct`, defaults to none: no investment return is assumed.

- **Planned purchases** (#158, `0158_dated_goals.sql`): seven nullable columns on `goals`; existing goals are unchanged and read as
  before. Rebuild once after upgrading to emit `planned_purchases` (in `datasets.zip`, the review and MCP). `goals.json` in
  `settings.zip` carries a planned purchase's columns only for a goal that has them, so an older file still loads.

- **Restoring a dismissed yearly bill** (#206, `0206_yearly_bills_dismissed_from.sql`): one nullable column on `yearly_bills`. A bill
  you added or confirmed and then dismiss now keeps its values, and Restore brings it back as it was. Bills dismissed before this
  upgrade have no record of what they were, so Restore still hands them back to the detector; re-add a hand-added one if you need it.
  `yearly_bills.csv` in `settings.zip` gains a `dismissed_from` column; an older file without it still loads.

## 0.7.0

- **The quarter** (#147): no migration. Rebuild once after upgrading to emit `quarterly`, `cat_quarter` and `quarter_review` (in
  `datasets.zip` and MCP); until then `python -m app.admin quarter` works them out from the last build without saving. Quarters follow
  the existing `year_start_month` rule. The check-in at a quarter's end gains The quarter step, the dashboard a Quarter tab, and that
  month's review one more section.

- **Estimated tax** (#153, `0153_tax_payments.sql`): a new table only. Nothing shows until contract income items are set on Settings →
  Goals → Estimated tax. Three new rules (`contract_income_items`, `tax_set_aside_items`, `tax_deadlines`) default to empty;
  `settings.zip` gains `tax_payments.json`; `datasets.zip` and MCP gain `tax`; `coming_up` gains `tax_deadline` rows.

- **Yearly bills** (#151, `0151_yearly_bills.sql`): a new table only, so nothing existing changes. After upgrading, rebuild once and
  look at Settings → Yearly bills (or `python -m app.admin yearly-bills`): confirm what was found, dismiss what is not a yearly bill,
  add what was missed. `settings.zip` gains `yearly_bills.csv`; `datasets.zip` and MCP gain `yearly_bills`; `coming_up` gains
  `yearly_bill` rows. Two new rules, `yearly_bill_tolerance` and `yearly_bill_min_years`, have defaults.

- **A decisions log** (#155, `0155_decisions.sql`): new tables only (`decisions`, `decision_checks`), so nothing existing changes and
  there is nothing to do. The `renames` log also accepts account renames. The check-in gains two steps, Last month's decisions (4) and
  Next month (9); `settings.zip` gains `decisions.json` (read back by the seed loader); `datasets.zip` and MCP gain `decisions`,
  `decision_summary` and `plan_suggestions`; the review's data gains the household's decisions and verdicts, in place of last
  month's own suggestion. Two new rules, `decision_partly_over` and `decision_partly_share`, have defaults.

- **Payoff estimates and coming up** (#144): no migration, nothing to do. `datasets.zip` gains `payoff` and `coming_up`. For agents:
  MCP's `get_dataset` adds `coming_up` (labels name a debt by its type, never an account), and the month-close review's data gains
  `coming_up` for the next three months.

## 0.6.0

Migrations run at start; read this list before upgrading.

- **The app is now called Bearings, and its image has moved.** Change the image in your `docker-compose.yml` from
  `ghcr.io/jkbeeman92/household-ledger` to `ghcr.io/jkbeeman92/bearings`. The old path keeps its existing tags but receives no new
  ones. Nothing else moves: the repository, the database, the environment variables, the MCP server name and your API tokens are
  unchanged. Your household's own name and title are untouched; only an install that never set a title shows "Bearings" there.
- **A new look and a new default brand kit** (`docs/DESIGN.md`). If you mount your own kit in `BRAND_DIR`, it keeps working: the
  tokens added to the contract (type sizes, motion, `--graticule`, `--glyph-weight`) have defaults. Two things to look at:
  `--surface-300` now also grounds the resting header tabs, and the header draws `mark-small.svg`, which falls back to your
  `mark.svg`. A kit may now also supply `words.json` and `glyphs.svg` (`docs/BRANDING.md`).

- **Accounts and month-end balances** (#143, `0143_accounts_and_balances.sql`): new tables only, so nothing existing changes and there is
  nothing to do. To use them, add what you owe and own on Settings → Accounts, enter last month's balances at Close a month, and paste
  any statement balances you already have under Balances history. `settings.zip` gains `accounts.csv` and `sources.zip` gains
  `balances.csv` (the seed loader reads both from `SEED_DIR`); `datasets.zip` gains `balances` and `balance_totals`. For agents: MCP's
  `get_dataset` adds `balance_totals` (totals by account type, no account names), and the month-close review's data gains `balances`.

- **Debt-to-income** (#145): no migration and nothing to do. To draw a cap on it, add `dti_cap` and/or `housing_dti_cap` (a share of
  gross) on Settings → Goals. Housing counts the `goal_housing_categories` rule, so Utilities are in it unless you change that rule.
  For agents: MCP gains the `debt_to_income` dataset, and the review's data gains `debt_to_income`.
- **Net worth** (#146): no migration. It appears once accounts have balances (above). MCP and the review's data gain `net_worth`.
- **Emergency-fund coverage** (#150): no migration. Cash and savings accounts count by default; switch one off (Emergency no) on
  Settings → Accounts. Add `emergency_months` on Settings → Goals for a target. MCP and the review's data gain `emergency_fund`.
- **Pre-tax saving** (#152): no migration. State each person's contribution on Settings → Goals → Pre-tax saving. The `monthly`
  dataset gains `pretax` and `pretax_real`, `yearly` gains `pretax` and `savings_rate_pretax` (all null until stated); the review's
  data gains `savings_rate`. The Overview's savings-rate line now says "of take-home kept".
- **The monthly check-in** (#164, `0164_checkins.sql`): a new table only. **Check-in** joins the top bar; the first visit says which
  loaded months have no check-in and offers to catch up, which you can also ignore. `settings.zip` gains `checkins.json` (the seed
  loader reads it). A new webhook event, `checkin.completed`, is sent when a check-in is marked Done: a receiver that rejects unknown
  events should allow it. The rules gain `year_start_month` (default 1). See [CHECK-IN.md](CHECK-IN.md).

## 0.5.0

Migrations run at start; read this list before upgrading.

- **A tool-neutral internal format** (#161). Nothing to do: EveryDollar's exports are read as before, and files named
  `YYYY-MM-transactions.csv` / `YYYY-MM-budget.csv` (ISO dates) are now read as they are too (README, "The internal format").
  Rebuilds stage files under those names, so the ledger's `SourceFile` column now shows `2026-03-transactions.csv` where it
  showed `db-03-2026-EveryDollar-Transactions.csv`, and its rows come in budget-month order; no figure changes. Anything that
  ran the standalone scripts by hand needs `pipeline/filenames.py` beside them.
- **Life events gain an optional kind and person** (#109, `0109_life_event_kind.sql`). Existing events keep both empty and draw
  as before; nothing is guessed from their labels. Set them on Settings → Life events. The Employer chart now marks job events,
  and events with no kind, so existing events appear there too until you give them a kind. For agents: MCP's `month_summary`
  adds `event_details` (label, kind, person) beside `events`, and the month-close review's `continuity.life_events` lists
  objects (`{"label", "kind"?, "person"?}`) instead of bare labels.
- **The item mapping is reshaped** (#133, `0133_categories_and_canonical_items.sql`): categories and canonical items become
  tables of their own, and a canonical item has exactly one category. **Before upgrading, download `settings.zip`** (Close a month,
  or `python -m app.admin export-settings DIR`): it holds the old mapping, so nothing is lost if you disagree with what the
  migration chose.
  - Names are tidied as the app tidies typed input (odd and doubled spaces, spaces at the ends), so `Rent ` and `Rent` become one.
    A row whose category is blank or the placeholder `UNMAPPED` (any capitalisation) leaves the mapping and is listed as unmapped; a
    blank canonical item takes the item's name. A canonical item mapped under more than one category keeps the one most of its
    rows use (ties: alphabetical, so check these). Settings → Item mapping lists each change once, until you dismiss it.
  - A `settings.zip` or seed directory written by 0.4 still starts a new install: the same rules apply, with the same notes.
  - To see what it will do first, run the preview against your 0.4 database, or a copy of it. It only reads:
    `docker compose exec -T db psql -U ledger ledger < db/preview/0133_mapping_preview.sql` (from a checkout of 0.5.0), or, with the
    0.5.0 image and `DATABASE_URL` pointing at a copy that has not been started on 0.5.0:
    `docker compose run --rm ledger python -m app.admin preview-mapping-migration`. No output rows means nothing changes.
  - The mapping CSV keeps its five columns everywhere; a CSV that gives one canonical item two categories is now refused, by line.
- **Debt types** (#141, `0141_debt_type.sql`): canonical items gain an optional debt type, empty for every existing one. Exports of the
  mapping (`settings.zip`, the CSV download, `export-mapping`) gain a sixth column, `DebtType`; five-column files still import and
  leave types alone. Once you give any debt a type, the Debts tab groups by it and folds a debt with no payment in the latest 3
  budget months under **Paid off** (the `debt_paid_off_months` rule; 0 turns the fold off). Until then the tab looks as it did.

## 0.4.0

No migration runs. One thing to do before moving on from 0.4.0:

- **Download `settings.zip` before upgrading to 0.5.0** (#160; Close a month, or `python -m app.admin export-settings DIR`). 0.5.0
  reshapes the item mapping (#133) and settles a canonical item mapped under two categories by itself; the zip keeps the old
  mapping, so you can put back what it chose without restoring a database backup. Coming from 0.3.0 straight to a later release,
  where there is no `settings.zip` to download, run the preview in the 0.5.0 section first: it lists what the migration will change.

Two things look different:

- **The access log is the app's own line** (#111). uvicorn's `INFO:     203.0.113.7:0 - "GET / HTTP/1.1" 200` is replaced by
  `INFO     ledger.access: 203.0.113.7 via 172.18.0.1 "GET /" 200 4.1ms`: the client without uvicorn's `:0`, and after `via` the
  reverse proxy it came through, which is the value `FORWARDED_ALLOW_IPS` wants. With `LOG_FORMAT=json` the existing fields are
  unchanged and two are added, `client` and `peer`. Anything that parses the text log with a pattern for uvicorn's line needs the new
  shape. `X-Forwarded-*` are now applied inside the app, from the same `FORWARDED_ALLOW_IPS`; the image starts uvicorn with
  `--no-proxy-headers --no-access-log`. **If your compose file overrides the ledger service's `command:`** with the old
  `--proxy-headers --forwarded-allow-ips …` flags, change them to those two: otherwise uvicorn rewrites the address first, the log
  can no longer show the proxy, and every request is logged twice.
- **Other log lines in the readable format** now carry their level and logger (`INFO     mcp.server…: …`) instead of the bare message.

New, optional: **`settings.zip`** on Close a month, every setting as seed files (README, "Backups"). Download one before each later
upgrade: 0.5.0 reshapes the item mapping (#133), and the zip makes the old one recoverable without a database restore.
`python -m app.admin` (README, "Without a browser"); the mapping draft and drift hints on Settings → Item mapping, with
the rules `item_name_suffixes` and `transfer_item_names` (both empty by default, meaning the built-in patterns); start-up warnings for a
`BRAND_DIR` theme (docs/BRANDING.md).

## 0.2.0

**Action required before starting it:**

- **`ALLOWED_GROUPS` has no default any more.** It used to fall back to `admins`. Set it in `.env` to the group(s) in your identity
  provider's `groups` claim that may use the ledger, or the container refuses to start and logs
  `ALLOWED_GROUPS must be set to at least one group`.

**Action required after starting it, if your rules relied on the old built-ins.** Several behaviours that used to be hard-coded
are now rules (Settings, the **Pipeline rules** editor), empty or generic by default:

| Behaviour | Rule | Old built-in value |
|---|---|---|
| Catch-all envelopes chart (Leaks tab) | `catchall_items` | `["Long Term Savings (slush)", "Taxes", "Generosity", "Emergency Fund"]` |
| Savings ratio on the Goals tab | `goal_savings_groups` | `["Joy Saving"]` |
| Verify rows that are envelope moves | `verify_transfer_prefixes` | `["Slush"]` |
| Merchant names that mark a transfer | `transfer_merchants` | see below |
| Item words in "Transfer to …" merchants | `transfer_item_words` | see below |
| Giving and housing categories (Goals tab) | `goal_giving_categories`, `goal_housing_categories` | unchanged: `["Giving"]`, `["Housing", "Utilities"]` |
| Paycheck deposit threshold | `paycheck_min` | unchanged: `500` |

An install that wants exactly the old behaviour adds these keys to its Pipeline rules JSON, saves, then presses **Rebuild without
uploading** on Close a month:

```json
"catchall_items": ["Long Term Savings (slush)", "Taxes", "Generosity", "Emergency Fund"],
"goal_savings_groups": ["Joy Saving"],
"verify_transfer_prefixes": ["Slush"],
"transfer_merchants": "find transfer|office redistribution|end of year rebalance|long term transfer|xbox transfer|house misc transfer|from vacation|from long ?term|holiday|technology|car repair|long term|maintenance|tax slush",
"transfer_item_words": "long ?term(?: savings)?|vacation|holiday|hygiene|grocery|date|health|gifts?|house misc|utilities|mobile|technology|emergency|renters?(?: insurance)?|life insurance|every ?dollar(?: plus)?|meds?|xbox|tax slush|disability|clothing|car repair|office|audible|gym|slush|savings|checking|budget"
```

Keep only the names your own budget uses. To check the result, compare the Method tab's "Inter-item transfers tagged" count and the
Goals tab before and after the upgrade.

**Changes you will notice:**

- **New default look, "Homestead"** (money green and terracotta, a house-ledger-dollar mark). The previous default theme is not
  shipped any more; a `theme.css` / `mark.svg` in `BRAND_DIR` still overrides everything. Two example kits are in
  `examples/brand-kits/`.
- **Empty goal targets show "—"** instead of being read as 0. New installs ship goals with no values; existing goals are kept.
- **Uploads:** a CSV that is not named like an EveryDollar export now opens the column-mapping page (for other budget tools)
  instead of being refused. Nothing is stored until you confirm it. Zips and the import directory still take EveryDollar exports
  only.
- **Sign-in:** an identity provider the container cannot reach now gives a message on the login page instead of a server error.

**Migration:** `0096_source_profiles.sql` adds `source_profiles` and `upload_pending` and two nullable columns on `source_files`.
Existing rows are untouched.
