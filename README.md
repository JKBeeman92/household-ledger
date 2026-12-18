# Bearings

<img src="app/web/static/brand/mark.svg" width="96" height="96" alt="The Bearings seal: a fix on a chart, rhumb lines fanning from it, and a brass needle reaching a waypoint">

**The monthly check-in for household money.** Once a month a household sits down, sees where it stands, decides what to change,
and keeps in view where it is heading. A navigator does the same with a chart: takes a fix, and draws the course from it. Bearings
is the chart table for that sitting. It is not a full financial tracker: no bank syncing, no daily budgeting, no investment
performance, no reminders, no tax preparation ([What this is, and isn't](#what-this-is-and-isnt)).

**Who it is for:** a household that already budgets in a tool such as EveryDollar and wants one sitting a month to close the
books, see where it stands and decide what to change. To look before you install anything of your own, the
[sample household](#try-it-with-the-sample-household) runs with one command and no sign-in to set up.

<p>
<img src="docs/img/overview.png" width="49%" alt="The dashboard's Overview tab in day mode: four tiles for income, living spend, debt payments and net kept over the last twelve months, above a chart of income against outgo by budget month">
<img src="docs/img/overview-night.png" width="49%" alt="The same Overview tab in night mode">
</p>
<p>
<img src="docs/img/last-month.png" width="66%" alt="The Last month tab: June 2026 against its plan, with what was kept, on-track stamps for income and living spend, and the net worth card beneath">
<img src="docs/img/check-in-phone.png" width="24%" alt="The monthly check-in on a phone: numbered steps, each stamped done or to do">
</p>

Every figure in these pictures is invented: they are the sample household, retaken by `docs/img/capture.py`.

**It reads any budget tool's exports.** Each month, upload the two files your budget tool already makes: its transactions and its
budget. Files in the app's own [internal format](#the-internal-format) and EveryDollar's exports (the built-in profile) need no
setup; any other tool's are read through a [source profile](#other-budget-tools) you confirm once. From them you get a reconciled
ledger, charts across every year you load, goals, balances and net worth, a [guided check-in](docs/CHECK-IN.md) for the month,
the quarter and the year, and a model-written month-close review. It is self-hosted and runs behind your own identity provider.
Only derived figures go to the review provider and to webhooks, or out through the MCP endpoint; an API token you make for your
own scripts (`read`) reads every dataset, account names included, so give an agent an [`mcp` token](#connect-an-agent).

Everything the app decides from is data you can edit on its Settings page: the item → category mapping, the CPI table for real
dollars, goals, life-event markers, the classification rules (who earns what, which items are transfers), and the household name.

**The look** is a design system and a brand kit. [docs/DESIGN.md](docs/DESIGN.md) holds the rules every page keeps: ruled sheets,
plain words on every control, day and night modes, WCAG 2.1 AA. The shipped kit, also called Bearings, fills them with navy and
brass on chart paper. Mount a directory to replace the colours, typefaces, marks, glyphs and flourish words with your own
([docs/BRANDING.md](docs/BRANDING.md)); two example kits are in [`examples/brand-kits/`](examples/brand-kits/).

The repository and some identifiers are still named `household-ledger`, the app's name before 0.6.0.

**What you can rely on.** From 1.0.0, the datasets and their fields, the MCP tools, the webhook events, the command line, the
settings files and the environment variables are a public interface: a 1.x release only adds to them, and removing or renaming one is
a 2.0.0. [docs/INTERFACE.md](docs/INTERFACE.md) lists it.

**New install, or an upgrade.** A new install starts at [Run it](#run-it); [docs/FIRST-RUN.md](docs/FIRST-RUN.md) is the checklist
once it is up, and walks one monthly check-in on the sample household. Upgrading to 1.0.0 moves the bundled database from Postgres
16 to 18, a one-time dump and restore by hand: read
[docs/UPGRADING.md](docs/UPGRADING.md#the-database-moves-to-postgres-18-one-time-by-hand) before you change the image tag.

## What this is, and isn't

A **monthly check-in and refocus**: once a month (and once a quarter, and once a year), sit down, see where the household
stands, decide what to adjust for the coming month, and keep in view where it is heading. It is not a full financial tracker.

| It is | It isn't |
|---|---|
| A monthly close: upload, reconcile, review | Bank or account syncing |
| Where we stand: income, spend, debts and, from 0.6.0, balances and net worth | Daily budgeting or editing individual transactions: your budgeting tool (EveryDollar or another) does that, and this app reads its exports |
| What to change next month | Investment performance or allocation |
| Quarterly and yearly comparisons | Bill reminders, or notifications that want you in the app more than once a month |
| A simple look ahead: payoff dates, goals | Tax preparation |

**The test for a feature:** would a household use it during its monthly (or quarterly) sit-down? If it is only useful daily,
it belongs in the budgeting tool, not here.

## How it works

```
monthly exports    ──upload──▶ Postgres (source_files, transactions, budget_items)      ← immutable facts
                                   │ rebuild (on every upload, or on demand)
                                   ▼
                      pipeline/ (reconcile · classify · CPI-adjust · aggregate)        ← pure functions of the facts + settings
                                   │
                                   ▼
                       Postgres (ledger, datasets)  ──/api/datasets──▶  the dashboard page (d3, no build step)
```

- A **budget month** is read from the export's file name (`2026-03-transactions.csv`, or EveryDollar's `<id>-03-2026-EveryDollar-Transactions.csv`), never from transaction dates ([The internal format](#the-internal-format)).
  Another tool's files are read through a source profile, and their month is confirmed on upload ([Other budget tools](#other-budget-tools)).
- Reconciliation: for every envelope, Σ transactions must equal the BudgetItems "Spent". A month that fails still loads, and the
  page says so.
- **The figures say what the budget tool says.** Income is what reached the budget: paychecks after what payroll takes out, contract
  income before its tax is paid. **Living spend** is every expense row that is not a debt payment or a transfer, and it includes what is
  put into savings envelopes (a savings envelope's money is budgeted out, as your budget tool counts it). **Net kept** is income less
  living spend and debt payments (interest included), and the **savings rate** is net kept ÷ income. **Take-home** is net paychecks
  only (the Goals tab and debt-to-income); a share of all income says *of income*. The pages say this where the figures appear.
- The pipeline scripts are plain Python with no database knowledge; `pipeline/run_pipeline.py` feeds them from Postgres and loads
  their outputs back. They can also be run by hand on a folder of CSVs.

## Run it

You need: a host with Docker Compose (amd64 or arm64), a hostname with HTTPS in front of the app (see
[Reverse proxy and HTTPS](#reverse-proxy-and-https)), and an OpenID Connect provider with a client created for the ledger (see
[Sign-in](#sign-in-any-oidc-provider)). Create the client first: its ID, secret and issuer URL go in `.env`.

```sh
mkdir -p /srv/ledger/{db,brand,seed,import,backups}
chmod 755 /srv/ledger/db   # the database runs as its own user inside db/; 700/750 (a strict umask) stops it starting
cp docker-compose.yml .env.example /srv/ledger/ && cd /srv/ledger && mv .env.example .env
openssl rand -hex 24    # POSTGRES_PASSWORD
openssl rand -hex 32    # SESSION_SECRET
$EDITOR .env            # the two secrets, BASE_URL, OIDC_ISSUER / _CLIENT_ID / _CLIENT_SECRET, ALLOWED_GROUPS
docker compose up -d
docker compose logs -f ledger   # a configuration problem is listed here; the app refuses to start (and restarts) until it is fixed
```

The settings the app refuses to start without: `SESSION_SECRET` (32+ characters), `OIDC_ISSUER`, `OIDC_CLIENT_ID`,
`OIDC_CLIENT_SECRET` and `ALLOWED_GROUPS`. `BASE_URL` must be the exact public URL people type, with `https://` and no trailing
slash: sign-in redirects are built from it, and an `https` `BASE_URL` makes the session cookie HTTPS-only.

**File ownership.** The app runs as uid 10001 and mounts `brand/`, `seed/` and `import/` read-only, so the files in them must be
readable by that user (world-readable is enough: `chmod -R a+rX /srv/ledger/{brand,seed,import}`). `db/` belongs to the
database container, which sets its own ownership on first start; leave it alone. `backups/` is written as root.

First boot applies the migrations and seeds the reference tables. Seeds come from `SEED_DIR` (`/srv/ledger/seed/` in the compose file)
when a file is present there, else from the generic files in `pipeline/` (CPI table, empty mapping, goal keys with no values).
A seed directory holds any of `item_mapping.csv`, `cpi_u.csv`, `goals.json`, `events.json`, `rules.json`, `review.json`,
`household.json`, `appearance.json`; after the first boot the database owns them and the Settings page is the editor. A running install writes all of them
at once as `settings.zip` ([Backups](#backups)), so moving to a new box is: unzip into `seed/`, start. Their shapes:

| File | Shape |
|---|---|
| `item_mapping.csv` | columns `Item,CanonicalItem,Category,Flow,Note`, and optionally `DebtType` ([Roles](#roles)) and `Fund` ([Each item against its average](#each-item-against-its-average)) |
| `cpi_u.csv` | columns `month,cpi,source` (`month` is `YYYY-MM`) |
| `goals.json` | list of `{"key", "label", "value", "unit", "note"}`; `value` may be `null` |
| `events.json` | list of `{"m": "YYYY-MM", "label": "…", "kind": "…", "person": "…", "new_normal": true}` (the key is `m`, not `month`); `kind` (one of `job`, `move`, `family`, `health`, `purchase`, `debt`, `other`), `person` (best one of the `people` rule) and `new_normal` (`true` or `false`, default `false`: [Before and after a life event](#before-and-after-a-life-event)) are optional; `"on_chart": false` keeps an event off the timelines ([Life events on the timeline](#life-events-on-the-timeline)) |
| `rules.json` | object; keys and types in [`app/schemas/rules.schema.json`](app/schemas/rules.schema.json) |
| `household.json` | object; [`app/schemas/household.schema.json`](app/schemas/household.schema.json) |
| `review.json` | list of `{"m", "order", "heading", "text"}`, one row per review section |
| `appearance.json` | list of `{"dimension", "name", "color", "hidden"}` ([Chart colours and hidden names](#chart-colours-and-hidden-names)); `color` and `hidden` are optional; an `event_kind` has no `hidden` (an older file's is turned into its events' `on_chart: false`) |

[`examples/sample-household/`](examples/sample-household/) has a working copy of every file except `cpi_u.csv` (the shipped
`pipeline/cpi_u.csv` is used when none is given) and `review.json`. Keep your seed directory out of public repos —
it is your household's data.
Then open the site, go to **Close a month**, and upload exports (the form takes any number of files at once, or a `.zip` of a back catalogue; drop them on the form or choose them; request bodies are capped by `MAX_UPLOAD_MB`, default 50; a zip may hold up to 1,000 files, counting neither folders nor
the `__MACOSX` copies a Mac adds, 25 MB per file and 100 MB in all once unpacked; a file that cannot be read is refused with the row and
column at fault). The rebuild runs in the
background and the page shows its progress; only one rebuild runs at a time, even across containers.

**Bulk load at start.** Anything dropped in `/srv/ledger/import/` (mounted as `IMPORT_DIR`) is loaded when the container
starts: every export named in the internal format or as EveryDollar names them, whose month is not yet in the database, or whose contents changed, is stored, then one rebuild
runs. Once a source profile is saved, another tool's CSVs there are read through it too ([Other budget tools](#other-budget-tools)).
Files already loaded are skipped by checksum, so the directory can stay as a permanent archive of the raw exports.
A failed start-up import is logged and recorded in the build log; it never stops the container from starting.
**Close a month** also has a *Scan import directory now* button (no restart needed), and download links for `ledger.csv`, `datasets.zip` and
`sources.zip` (internal-format and EveryDollar exports rebuilt in their own shape under their original filenames; other tools' files exactly as uploaded, under `YYYY-MM/`), also at `/export/...` for any signed-in user.
The dashboard never shows a ledger row, but a figure links to the rows behind it: **Ledger rows (CSV)** under a name in Detail's
*By category* and *Items against their average*, and in *One item, month by month*, downloads `ledger.csv` filtered to that item or
category and budget month (`/export/ledger.csv?item=Groceries&m=2026-06`). The figure is the sum of `Amount` over the rows with
`InTotals` 1 (spending is negative there; `AmountReal` is in the Dollars switch's prices). Under an envelope in *Envelopes that missed
most* the link is filtered to that envelope, the budget export's own name (`?envelope=Groceries&m=2026-06`), which the item mapping may
share with others; its rows sum to the envelope's Spent, rows with `InTotals` 0 included, as reconciliation checks. A month with
nothing spent has no link. The rows go only to your browser, never to MCP, the review or a webhook.
The same import is available by hand:

```sh
docker compose exec ledger python -m pipeline.import_exports /data/import
docker compose exec ledger python -m pipeline.import_exports --profile "Bree Bank" --dry-run /data/import/bree   # another tool's files
```

**Without a browser.** The Settings editors and the rebuild have a command-line twin, run inside the container. Each command calls the
function the Settings page calls, so it checks its input the same way, prints the same error, and exits non-zero without saving anything
when the input is refused:

```sh
docker compose exec -T ledger python -m app.admin import-mapping - < item_mapping.csv
```

Commands: `import-mapping`, `set-rules`, `set-events`, `set-goals`, `set-cpi`, `set-household` and `set-appearance` replace one editor's contents from a file
(`-` reads standard input); `export <mapping|rules|events|goals|cpi|household|appearance>` and `export-mapping` print them; `draft-mapping` prints the
[drafted mapping](#roles) for unmapped items and `add-mapping FILE` adds a reviewed draft without touching existing
rows; `rename-category OLD NEW`, `rename-canonical OLD NEW` and `move-canonical NAME CATEGORY` (and `set-debt-type NAME TYPE`) do what the Categories and canonical
items panel does ([Roles](#roles)); `preview-mapping-migration` prints what the 0.5.0 upgrade will change in a 0.4 mapping
([docs/UPGRADING.md](docs/UPGRADING.md)); `rebuild` exits 0 when the build reconciles, 1 when it fails or does not reconcile, and 75 when another rebuild is running;
`import DIR [--profile NAME] [--dry-run]` stores a back catalogue and rebuilds once, as `pipeline.import_exports` does
([Other budget tools](#other-budget-tools)); `new-token NAME --owner EMAIL [--scope read|read+review|mcp|mcp+review]`, `list-tokens [--owner EMAIL]`
and `revoke-token NAME` (or `--id ID`) do what Settings → API tokens does, for an install nobody can sign in to (see
[API tokens](#sign-in-any-oidc-provider)). Every
write is logged as a `ledger.admin` line naming the command. API tokens stay read-only: shell access to the container already means
full control, so the command line adds no new way in.

**Updates.** The image is `ghcr.io/jkbeeman92/bearings`, for `linux/amd64` and `linux/arm64`. Every push to `main`
publishes `:latest` and `:sha-<short>`; every release (git tag `vX.Y.Z`) also publishes `:X.Y.Z`, `:X.Y` and `:X`. The shipped
`docker-compose.yml` is pinned to the release it came with (`:X.Y.Z`; each release bumps it). Keep it pinned: `:0.2` takes 0.2.x
fixes only, `:0` takes every 0.x release (while the version is below 1.0 a minor release may change behaviour), and `:latest`
follows `main`, including changes not yet released. Do not hand the container to an auto-updater such as Watchtower: an upgrade
applies migrations that cannot be undone, so it should be a step you take after a backup.

To upgrade: read the release's notes in [`docs/UPGRADING.md`](docs/UPGRADING.md), take a backup (`docker compose --profile backup
run --rm -e BACKUP_ONCE=1 backup`, or the manual dump under [Backups](#backups)), change the tag in `docker-compose.yml`, then
`docker compose pull && docker compose up -d`.
Pending migrations apply themselves at start and are not reversible: to roll back, pin the previous tag and restore the dump.
A checklist for the first run of a new install or release is in [`docs/FIRST-RUN.md`](docs/FIRST-RUN.md).

## Reverse proxy and HTTPS

Run the app behind a reverse proxy that terminates TLS (Caddy, nginx, Traefik, a Cloudflare tunnel, …). It must:

- serve the app at the root of its hostname (`https://ledger.example.com/`, not a sub-path), the same URL as `BASE_URL`;
- pass the `Host` header through and set `X-Forwarded-Proto` and `X-Forwarded-For`;
- accept request bodies at least as large as `MAX_UPLOAD_MB` (50 MB by default). nginx's default is 1 MB, so set
  `client_max_body_size 50m;`; Caddy and Traefik have no limit by default;
- allow responses that take a while: rebuilds and month-close reviews run in the background (the page shows their progress),
  but a large upload can take tens of seconds; raise nginx's `proxy_read_timeout` if you see 504s on upload.

Caddy, on the same host:

```
ledger.example.com {
    reverse_proxy 127.0.0.1:8010
}
```

nginx:

```
server {
    listen 443 ssl;
    server_name ledger.example.com;
    # ssl_certificate / ssl_certificate_key ...
    client_max_body_size 50m;
    location / {
        proxy_pass http://127.0.0.1:8010;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }
}
```

When the proxy runs on the same host, publish the port on loopback only (`"127.0.0.1:8010:8010"` in `docker-compose.yml`) so
nothing reaches the app around it, and set `FORWARDED_ALLOW_IPS` to the proxy's address (see Hardening below). Opening
`http://<host>:8010` directly is not a supported way in: with an `https` `BASE_URL` the browser drops the session cookie and sign-in
loops back to the login page.

**A proxy that is not on this host's loopback.** If the proxy runs on another machine, or on this one but with its own LAN address
(for example a macvlan container, which reaches the host through a shim address rather than `127.0.0.1`), a loopback-only port
cannot reach it: keep the port published (`"8010:8010"`, or bound to the one host address the proxy connects to) and firewall it so
only the proxy's address may connect, then set `FORWARDED_ALLOW_IPS` to that address. Point the proxy at the host's address, e.g.
`reverse_proxy 192.168.1.20:8010`. Docker publishes ports through its own iptables rules, which a host firewall such as `ufw` does
not see; filter in the `DOCKER-USER` chain or on the network instead.

**Finding the value for `FORWARDED_ALLOW_IPS`.** Use the address the container actually sees, which is not always the proxy's own:
Docker can hand over a connection from its network gateway (`172.x.0.1`) instead. Open the site through the proxy and read
`docker compose logs ledger`: each request line names the browser and the peer it came through, e.g.
`INFO     ledger.access: 203.0.113.7 via 172.18.0.1 "GET /" 200 4.1ms` (the `client` and `peer` fields with `LOG_FORMAT=json`).
The address after `via` is the value; a network such as `172.18.0.0/16` also works. A line with no `via` came from a peer that is not
trusted, so its `X-Forwarded-For` was ignored and the peer is shown as the client.

**A hostname that exists only in local DNS.** If `ledger.example.com` resolves only on your LAN DNS server, a client that asks
another resolver gets "can't reach this page" and the app logs no request at all, because nothing reached it. The usual causes are
a router that hands out its ISP's IPv6 DNS servers alongside your own (clients prefer whichever answers), and browsers with DNS over
HTTPS ("secure DNS") turned on, which skip the LAN resolver. Fix the DHCP/RA DNS settings, or turn secure DNS off or point it at
your resolver, and test from a client (`nslookup ledger.example.com` there), not only from the server.

**The container must reach the identity provider.** Sign-in exchanges the code for tokens, and the group re-check refreshes them,
from inside the container, not from the browser. `OIDC_ISSUER` must therefore resolve and be reachable from the `ledger` container,
with a certificate it trusts. A homelab where the provider's hostname only resolves on the LAN, or where the router does not
hairpin traffic to its own public address, fails here: point the container at a resolvable address (for example `extra_hosts:`
in the compose file) or put the ledger and the provider on a shared Docker network. The symptom is the login page saying
"cannot reach the identity provider" (or "sign-in failed" after the provider's own page), and `docker compose logs ledger` shows
the connection that failed.

**Hardening.** The compose file runs the app with a read-only root filesystem, all Linux capabilities dropped and
`no-new-privileges`; its only writable path is a 256 MB tmpfs on `/tmp` (rebuild working folder, upload spool). If you run the
image another way, give it a writable `/tmp` or set `TMPDIR`. The app trusts `X-Forwarded-*` headers from any address by default
(`FORWARDED_ALLOW_IPS=*`); once the port is reachable only from your reverse proxy, set it to the proxy's IP or network in `.env`
so a client that reaches the port directly cannot spoof its address (how to find it: above).

## Backups

The database holds all the state that matters; `docker-compose.yml` has an optional `backup` service (a compose profile, so a plain
`up` does not start it) that dumps it on a schedule:

```sh
mkdir -p /srv/ledger/backups
docker compose --profile backup up -d      # one dump now, then every BACKUP_INTERVAL_HOURS (24)
```

Dumps land in `/srv/ledger/backups/ledger-<UTC time>.dump` (`pg_dump -Fc`, readable only by root) and dumps older than
`BACKUP_KEEP_DAYS` (14) are deleted. Both settings are optional entries in `.env`. A failed dump is logged (`docker compose logs backup`) and
never replaces an earlier good one. Copy that directory off the machine; a backup on the same disk is not a backup.

**Settings alone.** **Close a month** → `settings.zip` (or `/export/settings.zip`, or `docker compose exec ledger python -m app.admin
export-settings /tmp/settings`) holds the mapping, CPI, goals, life events, rules and household as the seed files below. Unzip it into an
empty `seed/` and a new install starts with the same settings, no `pg_dump` needed. It carries no secrets (API tokens, webhook
destination and secret, sessions) and no reviews or build log. Take one before an upgrade that reshapes the mapping.

The dump is the database only, and it includes the files uploaded from other budget tools (they are stored in the database).
To rebuild a household from nothing you also need the directories you maintain by hand: `seed/`, `brand/` and `import/` (the raw
exports) complete the state. A one-off dump through the backup service: `docker compose --profile backup run --rm -e BACKUP_ONCE=1 backup`.

**Restore** into an empty database, with the app stopped. The dumps are readable only by root, so the restore reads them inside the
`backup` container, which has them mounted; it prints nothing on success, and on any error restores nothing:

```sh
docker compose stop ledger
docker compose exec -T ledger-db dropdb -U ledger --force ledger
docker compose exec -T ledger-db createdb -U ledger ledger
docker compose --profile backup run --rm -T backup 'pg_restore --no-owner --single-transaction -d ledger /backups/ledger-YYYYMMDDTHHMMSSZ.dump'
docker compose start ledger
```

Without the `backup` service, the same dump by hand is
`docker compose exec -T ledger-db pg_dump -U ledger -Fc ledger > ledger.dump`.

## The internal format

The pipeline reads one format of its own, a pair of CSV files per budget month:

| File | Columns |
|---|---|
| `YYYY-MM-transactions.csv` | `Group, Item, Type, Date, Merchant, Account, Amount, Note`: `Date` is `YYYY-MM-DD`; `Amount` is signed, income positive and spending negative |
| `YYYY-MM-budget.csv` | `Group, Item, Planned, Spent, Remaining` |

The month in the file name is the budget month every row counts in. Files named this way need no source profile: they are read as
they are, on upload, from a `.zip`, from the import directory, by `python -m pipeline.import_exports` and by the standalone scripts,
so a back catalogue converted to this format by any means loads in one go. The app stages every rebuild in this format, and
`python -m pipeline.sources normalize` writes it. **EveryDollar's** exports are this format with `MM/DD/YYYY` dates and their own
names (`<id>-MM-YYYY-EveryDollar-Transactions.csv`, `…-BudgetItems.csv`); they are the built-in profile, read without setting up a source profile
step, and always will be. `pipeline/filenames.py` recognises both.

## Other budget tools

A file in the internal format, or EveryDollar's, needs no setup. Any other tool works too, as long as it exports the same
pair each month: **a transactions CSV and a budget CSV**. Upload both on **Close a month**. Files not named like exports go to
a **Set up a source profile** page that shows their first rows, guesses which column is which, which file is which and the budget month, and asks
you to confirm. What you confirm is saved as a *source profile* under a name you choose and is offered again automatically
for next month's files with the same columns. Profiles can be edited, exported and imported as JSON on **Sources**, linked from Settings.

**Works with, as of 1.0.0:** EveryDollar's exports and the internal format are built in and tested with every release. No other
tool's profile ships yet: YNAB, Actual Budget or a spreadsheet's CSVs go through the page above, which you confirm once, and a
profile that works for one is welcome in [`examples/source-profiles/`](examples/source-profiles/).

| File | Required columns | Optional |
|---|---|---|
| Transactions | date; group; item; and either one signed amount column, or separate debit and credit columns, or an amount plus a type column that says income or expense | merchant / payee, account, note / memo |
| Budget | group; item; planned; spent | — |

- **Group and item** must name the same budget lines in both files: each line's transactions are reconciled against that line's
  spent figure, as they are in the internal format. A tool with no budget lines (a plain bank statement) cannot be reconciled, so it is
  not supported.
- **Dates**: `MM/DD/YYYY`, `DD/MM/YYYY`, `YYYY-MM-DD`, `DD.MM.YYYY`, `YYYY/MM/DD`, `DD-MM-YYYY` or `MM-DD-YYYY`. **Numbers**: either
  decimal mark, any thousands separator, currency symbols and `(1.00)` negatives. Comma, semicolon or tab delimited; UTF-8 or Windows-1252.
- **Signs**: say whether spending is negative or positive in each file; lines in the income groups (default `Income`) are income.

The files are stored exactly as uploaded, and their rows are read through the profile, so correcting a profile re-reads every
month stored with it; nothing needs uploading again. The built-in EveryDollar profile is shown, read-only and exportable, on **Sources**.

**A back catalogue.** Map one month first, as above. After that the rest can arrive together, and every bulk path reads them
through the saved profiles:

- **A `.zip` upload** (or more than two files at once) opens a dry run: a table of every file with the profile that recognises
  its columns, whether it is the transactions or the budget file, its budget month and how that month was found. Confirm once
  for the whole batch; the files are stored in one go and the ledger rebuilds once. Nothing is stored before that, not even the
  files in the zip named like exports, which wait in the same table (and win their month over another tool's file for it).
- **The import directory** (`IMPORT_DIR`) matches files with no export name against the saved profiles by their headers (until a
  profile is saved it reads named exports only, as before; the seed files such as `item_mapping.csv` are never read as exports).
  A CSV that is not an export at all (a bank statement, notes) is named in the build log at every start; keep it under a folder
  whose name starts with a dot (`.other/`), or name it starting with a dot, and the import leaves it alone.
- **The command line**: `python -m pipeline.import_exports --profile NAME [--dry-run] DIR`, or `python -m app.admin import DIR
  [--profile NAME] [--dry-run]`. Both print the table (each file's month and how it was found) before storing anything;
  `--dry-run` prints it and stores nothing.

A file is recognised by its exact set of column names, which also says which file of the pair it is. Its budget month comes from the
profile's optional **month rule**, `month_from`, set in the profile's JSON on **Sources**:

| `month_from` | The budget month is |
|---|---|
| `{"filename": "export-(?P<yyyy>\\d{4})-(?P<mm>\\d{2})"}` | read from the file name, for tools whose export names carry it |
| `{"column": "date", "rule": "mode"}` | the most common month of a transactions file's dates, for one file per month with no dated name |
| both keys | the file name when it matches, the dates otherwise |

The date rule only guesses (the budget month stays the rule, and a pay or bill near a month's edge can fall either side): a tie
between two months, or no readable date, gives no month. A budget file has no dates, so with no month in its name it is paired
with the transactions file of the batch whose sums give its spent figures, the reconciliation check itself. Files are paired by
month and kind, and none is guessed past that: a file no profile recognises, a second file for the same month and kind, or half a
month whose other file is neither in the batch nor stored, is listed with the reason and not stored. A profile with no month rule
falls back to the dates in a zip and on the command line, where the months are shown before they are stored; the import
directory, which no one watches, uses only a profile's own rule, and names in the build log every file it did not store. Ready-made
profiles for other tools are welcome in [`examples/source-profiles/`](examples/source-profiles/), each with a sample pair to test it.
Outside the app, `python -m pipeline.sources propose …` prints a starting profile for a pair of files and
`python -m pipeline.sources normalize --profile p.json --month YYYY-MM …` writes them in the internal format for the standalone
pipeline scripts.

## Roles

The item mapping turns each raw item name from the exports (`Item`) into a `CanonicalItem`, a `Category` and a `Flow`. Name them as
you like: nothing in the code reads a category, canonical item or budget group by its name. Where a chart needs to know *which* of
your names plays a part (which items are paychecks, which categories are recurring bills), a rule says so. Each has a default that
matches the sample household; set it on Settings → Pipeline rules → **Roles**, or in the rules JSON. On the Roles form a blank
field uses the default, and **None of these** says the household has none (`[]` in the JSON), for example no loans between family.

**A canonical item has one category.** The mapping is stored as categories, canonical items (each in one category) and item rows
(each naming a canonical item), so a row's category follows from its canonical item. Settings → Item mapping has a sub-tab for each list (Items,
Categories, Canonical items, Debt types). **Categories** and **Canonical items** rename either in one edit, and moves a canonical item to another category; renaming to a name that already
exists merges the two. A rename also rewrites every rule that names what was renamed (the `*_categories` rules, `loan_categories` among them, `paycheck_items`,
`catchall_items`, `income_by_person`, `payer_items_by_person`), including a rule still at its default, and is logged: stored reviews
keep their wording, and the Reviews page notes the renames made since each was written. The mapping CSV keeps its five columns
everywhere (the editor, the bulk import, `settings.zip`, seeds, the command line); a CSV that gives one canonical item two categories
is refused, naming the lines. The Canonical items sub-tab also flags a canonical item whose rows mix `income` with `expense` or `debt`.

**Debt types.** A canonical item with `debt` rows can be given a type on the **Debt types** sub-tab (`/settings#mapping/debts`), which lists only those: `mortgage`, `student`, `auto`, `card`, `medical`,
`personal` or `other`. The mapping CSV carries it as an optional sixth column, `DebtType`: a five-column CSV leaves types as they are,
and with the column an empty value clears one. The Debts tab groups typed debts with each type's total, orders them by first payment
or by total paid, and, once any debt has a type, folds a debt with no payment in the latest `debt_paid_off_months` budget months (a
rule, default 3; 0 never folds) under **Paid off**. A household that types nothing sees the Debts timeline as before.
`UNMAPPED` is not a category: an item with no row is what the build calls unmapped.

| Rule | Default | Names | What reads it |
|---|---|---|---|
| `paycheck_items` | `["Paycheck"]` | CanonicalItem | Rows of these items get an employer (the `employers` rule) and count as deposits (`paycheck_min`). The Employer chart, the Goals tab's take-home and paycheck count, and the month-close review's paycheck count are built from them. A list, so `Salary` and `Contract Income` can stay apart; tell earners apart with `income_by_person`. |
| `recurring_categories` | `["Subscriptions", "Utilities", "Insurance"]` | Category | The Recurring tab lists `expense` rows in these categories. |
| `plan_keep_categories` | `["Housing", "Debt", "Insurance"]` | Category | The Last month tab's suggested plan keeps the current plan for these instead of the twelve-month average. The categories of the `goal_savings_groups` rule keep theirs too, whatever this says: what a savings envelope does not move out stays set aside in it, so it is never short, and its average of what left is no plan for it. |
| `income_groups` | `["Income"]` | Budget group | An inflow whose merchant equals its item name is read as a carry-forward into a fund (a transfer), except in these groups; income-typed transfers are counted from them. New source profiles for other tools, and the mapping draft, start from these. |
| `debt_groups` | `["Debt"]` | Budget group | The `debt_plug_until` rule looks at these groups; the off-budget outflow count leaves them out; the mapping draft gives their items Flow `debt`. |
| `loan_categories` | `["Family Loan"]` | Category | The Method tab's two family-loan lines: inflows kept out of income, repayments kept out of spend. |
| `goal_housing_categories` | `["Housing", "Utilities"]` | Category | The housing share on the Goals tab, and housing debt-to-income (with any mortgage-type debt). |
| `goal_giving_categories` | `["Giving"]` | Category | The giving share on the Goals tab. |

Renaming one of these names in the mapping without changing its rule empties what reads it, so change both together. A test
(`tests/test_role_literals.py`) fails if any of the default names appears as a string in the code outside the rule defaults.

**Rules take canonical names**, not the raw names in the exports: `income_by_person`, `payer_items_by_person`,
`payer_prefix_by_person`, `catchall_items` and `verify_transfer_prefixes` all compare against `CanonicalItem`. With
`Rosie Paycheck` and `Sam Paycheck` both mapped to `Paycheck`, `"income_by_person": {"Rosie": ["Paycheck"]}` works and
`{"Rosie": ["Rosie Paycheck"]}` matches nothing. The `*_categories` rules take `Category` names; `goal_savings_groups` takes budget
group names as they appear in the export. `employers[].match` is a regular expression searched in the **lower-cased** merchant, so
write it in lower case (`"hobbiton mill"`, not `"Hobbiton Mill"`).

**Fund moves recorded as income.** An item such as `Fund Transfer`, `Transfer Funds` or `End of Year Rebalance` that sits in the
income group counts as income, and inflates every income chart, unless its Flow is `transfer`. The pipeline also treats a row as a
transfer when its *merchant* is one of a few built-in names (`Transfer`, `Rebalance`, `Fund Transfer`, …) or matches the
`transfer_merchants` rule, but it does not look at the item name. Set Flow `transfer` on these items.

**Money you hold for someone else.** Collecting money on someone's behalf and paying it out later (donations gathered for a relative,
a group gift, a shared bill paid back by friends) shows as one month of large negative spending and later months of inflated
spending. Give those items Flow `exclude`: their rows stay in the stored exports and in reconciliation, but leave the ledger and
every chart. The sample household's `Venmo Pass-Through` item shows the pattern: dinner splits, a barn fund collected in
September 2025 and paid over in October, and a reunion collected in March 2026 and paid in April and May.

Every build looks for the pattern in items that are not excluded yet (#107), and Close a month lists what it finds under **Money
held for someone else?**, beside Reconciliation, with the same lines in the build log and after `rebuild` or `import_exports` on
the command line. A budget month is listed for an item, its canonical item, in an `expense` or `debt` envelope (transfers, plugs
and the `loan_categories` categories left out: a loan from family comes in and is repaid by design, and the Method tab counts it)
when both hold:

1. **the item is usually quiet**: its net inflow that month is more than `pass_through_multiple` times its usual month, the median
   absolute monthly amount over the trailing 12 budget months (a month with no rows counts as 0, so on an item that is usually
   empty any inflow passes; months before the first export are not counted, and the first export month is not judged at all),
   and that usual month is at most `pass_through_quiet_share` of the household's usual monthly income (below; a household whose
   exports record no `income` rows has a usual income of 0, so only items that are usually empty pass);
2. **the inflow is large for this household**: more than `pass_through_income_share` of the household's usual monthly income (the
   median of its monthly income, as the ledger counts it, over the same 12 budget months; by default 1.0, so more than a month of
   it), and never less than `pass_through_floor` dollars.

The second keeps out what a household moves through its own sinking funds and project envelopes: a one-off deposit into a fund
that is usually empty, up to about half a month's income on a real back catalogue, or a tax refund on the tax envelope, is under a
month of the household's income, the default. So, by default, is a smaller sum held for someone else, such as a group gift: lower
`pass_through_income_share` (to 0.1, a tenth of a month's income) to catch those, at the cost of listing your own sinking-fund
deposits as well. Most refunds stay out by the first: on an item whose usual month is over `pass_through_quiet_share` of the
household's income (groceries, eating out, household supplies) even a large refund is not listed. A refund larger than a month's
income on an item that is usually empty (a yearly bill refunded in another month), or on a small everyday one whose usual month is
at most a hundredth of the income by default (a subscription or a haircut envelope), is listed; leave it as it is. Money held for
someone else in practice goes through an envelope kept for it, normally empty. **The known trade-off**: money held for someone
else that passes through an envelope the household also uses regularly (gift money collected in a Gifts envelope it buys presents
from every month) is missed. Set `pass_through_quiet_share` empty to look at those envelopes too, at the cost of listing large
refunds again.

What went back out is shown as evidence and is never a condition: each entry says how much more than its usual month left through
the item in the `pass_through_window` budget months after ("$X more than usual went back out"), or that none did. Money collected
for someone else is often handed over by a transfer, which the ledger leaves out, so "none went back out through this item" does
not mean it was not someone else's money. Each entry ends "Money held for someone else? Set Flow `exclude` on `<item>`." It is a
hint, not an error: the build still succeeds and the exit code stays reconciliation's. If it was a refund or your own money, leave it.

| Rule | Default | What it sets |
|---|---|---|
| `pass_through_multiple` | `5` | How many times the item's usual month the inflow must be. |
| `pass_through_income_share` | `1.0` | The share of the household's usual monthly income the inflow must be over (0 to 5; 1.0 is a month of it; lower it, to 0.1 say, to catch smaller sums such as a group gift; 0 leaves only the floor). |
| `pass_through_floor` | `250` | The smallest inflow, in dollars, that is ever listed, whatever the income. |
| `pass_through_quiet_share` | `0.01` | The share of the household's usual monthly income the item's usual month must be under (0 to 1; 0: only items that are usually empty; empty: only `pass_through_multiple` decides what is quiet). |
| `pass_through_window` | `3` | How many budget months after the inflow are shown as evidence (1 to 12). |

Set them in the rules JSON (Settings → Pipeline rules) or with `python -m app.admin set-rules`. Unlike the other rules, where an
empty value (`null`) keeps the default, an empty value turns the check off (`pass_through_window`: the evidence only;
`pass_through_quiet_share`: only its part of the first condition). The defaults
are a first guess: on a long back catalogue, check what it lists and move them.

**A first mapping for a back catalogue.** Settings → Item mapping offers **Draft rows for the N unmapped items** whenever the stored
exports carry items with no mapping row. The draft fills only those items and never changes an existing row: Category is the budget
group; CanonicalItem is the item name without a year's suffix (` 2`, ` Fund`, ` Goal`); Flow is `income` for the `income_groups` (default `Income`), `debt`
for the `debt_groups` (default `Debt`), `transfer` for names such as `Fund Transfer`, `Transfer Funds`, `… Rebalance` or `Transfer to …`, and `expense` otherwise.
An item whose name matches one already mapped (`Second Breakfast 3` beside `Second Breakfast`) copies that row instead. Every drafted
row's Note starts with `drafted`, so the guesses can be found later. You review the draft as CSV before it is added; check pass-through
money (`exclude`) and fund moves the names do not reveal.

**One envelope, many names.** Budget tools rename an envelope from year to year (`Second Breakfast`, `Second Breakfast 2`,
`Second Breakfast Fund`). If those map to different CanonicalItems, the per-item charts split one line into several. The Item
mapping tab lists such groups under "names that look like one envelope", with a one-click fix that changes only the canonical name;
adding a row for a new item fills it in from the matching one. The suffixes are the `item_name_suffixes` rule and the fund-move names
the `transfer_item_names` rule, for tools that name things differently.

## The monthly check-in

**Check-in** in the top bar is the monthly sit-down as one page (`/checkin/YYYY-MM`): files, clean books, balances, last month's
decisions, goals to confirm, where we stand, coming up, the review and next month's decisions, each with a status, then **Finish
the check-in**, which records who and when and sends the `checkin.completed` webhook. Months without a check-in can be caught up with a short form, oldest first. The last month of a quarter or a year runs in
quarter or year mode (`year_start_month` rule). How to sit down with it, month, quarter and year: [docs/CHECK-IN.md](docs/CHECK-IN.md). Finishing also
keeps the month's income, living spend, debt payments and net kept; if a later upload or rebuild changes them, the check-in and Close
a month show **Restated since the check-in** with the figures before and after. Nothing is locked: a correction stays possible and is
made visible. After an upload, Close a month links to that month's check-in.

## Accounts and balances

Budget exports carry payments, not balances: the app knows what was paid toward a debt, not what is left, and nothing about what the
household holds. So once a month it asks for a few month-end balances, one per account (four to eight is the design case).

- **Settings → Accounts** lists them. Kind is `debt` or `asset`. A debt's type is a debt type (empty: its linked canonical item's); an
  asset's is `cash`, `savings`, `retirement`, `brokerage`, `home`, `vehicle` or `other`. A debt's **linked item** is the canonical item its
  payments go to; its optional **APR** and **escrow** (the part of each payment that pays taxes and insurance, not the loan) refine the
  suggestion below. **Person** is one of the people rule, or empty for joint. **Emergency** marks an asset that counts toward the
  emergency fund (on by default for cash and savings); **In net worth** can leave an account out of totals. An account with balances is
  retired (Active no), never deleted.
- **Close a month → Balances at the end of `<month>`** has one field per active account, filled in with a suggestion: for a debt, the
  balance before plus a month's interest at its APR, less the month's payments to its linked item and less escrow; for an asset, the
  balance before. Saving a suggestion unchanged confirms it (stored as `carried`); any other figure is `entered`.
- **A month with no balance** is never stored: the build *estimates* a debt by the same formula and *carries* an asset unchanged, and says
  so (`source` in the `balances` dataset, and the Position tab's table). A typed balance always wins.
- **Balances history** (Settings → Accounts) takes past month-ends, typed or pasted as `account,YYYY-MM,amount`, so a household can
  enter last December's statements and see a year's change at its first annual check-in. A correction replaces the month's figure and
  keeps the old one in `balance_history`.
- From the command line: `python -m app.admin set-accounts FILE` (replaces them, as the CSV on the Settings page),
  `set-balances FILE` (adds or corrects month-ends, never deletes), `export accounts`, `export balances`.

Balances are typed facts, so they travel with the raw exports: `sources.zip` holds `balances.csv`, `settings.zip` holds `accounts.csv`,
and a `SEED_DIR` with both starts a new install with them. The review and MCP see totals by account type (`balance_totals`), never an
account's name.

## Net worth

"Are we, all told, further ahead than last month, last quarter and last year?" From the month-end balances (Accounts and balances
above), net worth is every account in net worth, assets less debts. The Last month tab gives it with its change since last month and
over twelve months, each split in two:

- **What you did**: the month's income less living spend, that is what was kept plus what was paid on debts (paying a loan down is
  the household's own doing), plus pre-tax saving once it is stated.
- **What happened to you**: everything else: investments and a home's estimate moving, interest charged, money moving into or out of
  accounts not tracked here. Money the budget counts as spent but that lands in a tracked account (a savings envelope paid into a
  savings account) also shows here.

An account's first month is shown on its own ("1 account added"), and a retired account's last, so neither reads as progress or loss;
the parts add up to the total change, to the cent. A debt with no balance entered is estimated, and an asset with none is carried
from the month before; the figure counts both and says so. Until every balance at both month-ends is entered, the change and "what
happened to you" are **not settled** and are held back (the Last month card, the check-in, the Quarter tab's change over the quarter
and the twelve-month figures; the Position table marks such a month with a *), since a carried balance would put the month's
whole saving into "what happened to you". The dataset keeps every figure and says which are settled (`unconfirmed`, `carried`,
`change_confirmed`, `change_12_confirmed`). A balance typed in and left unchanged counts as entered. **Excluding
home** takes a typed home estimate out. The Position tab stacks assets above zero and debts below by account type, with net worth as a
line (dashed where a debt is estimated). A twelve-month change needs a balance from twelve months before: enter last year's statements
as balances history. The `net_worth` dataset carries the totals and the split, never an account's name, and reaches the review and MCP.
Investment returns, allocation and performance are out of scope (What this is, and isn't).

## Pre-tax saving

401(k), 403(b), HSA and similar deductions never reach the budget tool, so a household saving 15% before tax sees a lower savings
rate than it really has. Settings → Goals → **Pre-tax saving** takes each person's contribution (one row per person in the people rule)
as a share of the household's gross pay (`7%`) or dollars a month; they are stored as the goals `pretax_contribution:<person>` and
asked at month-close like the others. Then:

- the savings rate is given twice: **of income** (net ÷ income, as before) and **counting pre-tax saving**, (net + pre-tax) ÷
  (income + pre-tax), on the Overview tile, the Year by year table and in the review;
- net worth's split (above) counts the contributions as **what you did**, and the rest of a retirement account's movement as what
  happened to you.

A share needs a gross pay to be a share of; without `gross_annual` the second rate shows "—" (a dollar amount works alone). The stated
figure applies to every month, as the stated gross does. The `monthly` and `yearly` datasets carry `pretax` and the yearly
`savings_rate_pretax`.

## Emergency fund

"If income stopped tomorrow, how many months could we cover?" Coverage is the month-end balance of the asset accounts marked
**Emergency** (Settings → Accounts; on by default for cash and savings, so a holiday fund can be switched off) divided by the average
monthly outgo, living spend plus debt payments (living spend includes what is put into savings envelopes, so money moved into the
fund itself counts as outgo), over the last 12 budget months (or since the household's new normal, and it
says so: the averaging window in [Before and after a life event](#before-and-after-a-life-event), the same months the pace uses). Total outgo, not a bare-bones budget: it is the
honest figure. The Last month tab gives it with its change since last month ("4.2 months (target 6)"), the Goals tab draws it month
by month, and `emergency_months` on Settings → Goals sets the target. With no emergency account it shows "—" and says where to mark
one. The `emergency_fund` dataset reaches the review and MCP.

## Debt-to-income

"How much of what we earn is already spoken for by debt, and is that shrinking?" The Last month tab's **Debt against income** card
gives two ratios for the closing month, and the Goals tab draws them month by month over the trailing twelve (in the first year,
over the months loaded so far: the figures table gives the count beside such a month, as it does for the three ratios and the emergency
fund's outgo):

- **All debt**: payments on rows with Flow `debt` ÷ gross monthly pay (`gross_annual` ÷ 12, the stated salary the Goals tab uses).
- **Housing**: spending and payments in the `goal_housing_categories` (rent counts) plus any debt of type `mortgage`, each payment
  once ÷ the same gross. Lenders' housing ratio usually leaves utilities out; to compare with one, drop `Utilities` from that rule.

Gross, because that is what "debt-to-income" means wherever it is quoted; each figure is followed by the same payments as a share of
take-home ("31% of gross, 41% of take-home"), because take-home is what the household feels. With no gross recorded the ratios show
"—", not 0%. There is no built-in judgement: a cap line appears only when the household adds `dti_cap` or `housing_dti_cap` (a share
of gross) on Settings → Goals. The `debt_to_income` dataset carries every figure, and reaches the month-close review and MCP.

## Payoff estimates and coming up

"At what we paid last month, when is the mortgage gone? The car? The cards?" For each active debt account with a month-end balance and
a linked item, the build works out the months left at last month's payment P (paid to the linked item, less escrow) and the APR's
monthly rate r: n = −ln(1 − r·B/P) ÷ ln(1 + r) for a balance B, and B ÷ P with no APR. The payoff month is the closing month plus n,
rounded up, except that a last sliver under 1% of a month is not counted (a 30-year loan's textbook payment, rounded to the cent,
comes out 360.0009 months: that is 360). Each estimate says what it rests on, and never shows a misleading date:

| When | It says |
|---|---|
| The payment is no more than a month's interest | "At this payment the balance does not go down", and no date |
| No payment last month | the 3-month average, if there is one, saying so; else "No payment in `<month>`", and no date |
| No APR entered | the date, as "at least": it ignores interest |
| A card | "at this payment, with no new charges" |
| A mortgage with no escrow set | "set the escrow part of the payment for an honest date" |
| The balance is estimated (no balance entered for the month) | "from an estimated balance" |
| More than 100 years | "More than 100 years at this payment", and no date |

The Last month tab gives each debt's balance, its change, the payoff month and how it moved since last month's estimate ("3 months
sooner: you paid extra"); the check-in's Balances step gives the same line. This is a monthly check-in, so there are no amortization
schedules, refinance or extra-payment calculators.

The `payoff` dataset carries one row per debt; it names accounts, so it stays out of the review and MCP. **`coming_up`** has one row per
future item: `m` (budget month), `kind` (`payoff` now; `event` for a life event dated after the last loaded month; `yearly_bill`,
`tax_deadline` and `goal` arrive with their features), `label`, `public_label` (a debt by its type, not its account), `amount` (or
null), `source` (`estimated` or `planned`) and `ref` (the account or event it comes from). It is rebuilt at every build and never
written to the life events. The check-in's **Coming up** step lists the next three months, the review reads the same months with
public labels, and MCP serves `coming_up` with `public_label` as its label and no `ref`.

## Yearly bills

"Which big once-a-year bills land in the next three months, and have we set enough aside?" A yearly premium otherwise shows only as a
small average on the Recurring tab, and its month looks broken when it is just its turn. At every build the app looks for items paid
in about the same budget month (within `yearly_bill_tolerance`, 1 month) in at least `yearly_bill_min_years` (2) of the last three
budget years, and never three months or more in one year; each is due in that month, for about last year's amount.

- **Settings → Yearly bills** lists what was found. Confirm a bill, correct its month, amount or cadence (every two years, say), add
  one the app missed, or dismiss one: a dismissal stays across rebuilds. Each bill can name what saves for it: a budget envelope (the
  default guess is an item named after the bill with Fund, `Car Insurance` → `Car Insurance Fund`) or an account.
- **Set aside** is the envelope's planned amounts less what was spent from it since the bill last fell due, or the account's latest
  balance. Where it falls short, the app says what a month from now would cover it.
- The **Last month tab** and the check-in's **Coming up** step show the bills due in the next three months, with what is set aside.
  Each bill's next due month is a `yearly_bill` row in `coming_up`.
- From the command line: `python -m app.admin yearly-bills` prints what the last build found, with the months each was seen in (read
  only, safe against a live install); `yearly-bills confirm|add|dismiss|restore ITEM` changes the list. It travels in `settings.zip`
  as `yearly_bills.csv`; the `yearly_bills` dataset reaches MCP (without an account's name).

## Planned purchases

"We want $8,000 down on a car by spring 2028. Are we on track, and what would it take each month?" Settings → Goals → **Planned
purchases** takes what it is, how much, the budget month to have it by, and where the money is kept: a budget item (an envelope, the
usual way to save for one thing) or an account. Each is a goal with an amount and a month (`purchase:<name>` in `goals.json`).

- **Saved so far** for an envelope is what it was given less what was spent from it, from the month the saving began (Saving since;
  blank means the latest month loaded when it was added) to the latest month. For an account it is the balance. Two purchases kept
  in the same place each count all of it, and so do the emergency fund (a purchase kept in an account marked Emergency) and a yearly
  bill set aside in the same place; the page says so (*Same money as …*), and the Emergency fund card names the purchase or bill, so keep one
  envelope per purchase where you can.
- **Needed a month** is what is left ÷ the budget months from the latest month to the target month. **Pace** is what was actually put
  aside a month over the last three months (the envelope's given less spent, or the account's change). The verdict: *ahead* (pace at
  least 1.1 × needed), *on pace*, *$N a month short*, *reached*, or, once the month has come, *past its date, $N short*.
- The check-in's **Where we stand** step shows each open purchase. Once one is reached it asks whether it was bought. A yes marks it
  bought, offers the life event "Bought …" (a purchase), and, if it was bought with a loan, offers to set up the debt: a budget item for
  its payments (Flow debt, with a type) and a debt account with what was borrowed, all prefilled. Nothing is set up that is not ticked.
- An open purchase is a `goal` row in `coming_up` at its target month. The `planned_purchases` dataset reaches the review and MCP,
  never with an account's name.
- From the command line: `python -m app.admin purchases` lists them with the last build's verdict;
  `purchases add|change|bought|reopen|delete` does what the page does.

## Estimated tax

"Have we set aside enough for this quarter's estimated tax?" For income with no tax withheld (contract or self-employment work),
Settings → Goals → **Estimated tax** takes which budget items that income is (the `contract_income_items` rule), the share set aside
(the goal `tax_set_aside_pct`, asked again at each month-close because it changes with income and tax law), where it is set aside (the
`tax_set_aside_items` rule: envelopes, or accounts) and the deadlines (the `tax_deadlines` rule, one `YYYY-MM label` per line). The
app never hard-codes deadlines: they move with weekends and holidays and differ by state, so the household keeps them current, and the
check-in says when none is entered for the coming year.

- **Every check-in**, under Where we stand: the year's contract income, the tax expected on it, what is set aside (the envelopes'
  planned amounts this year, or an account's balance plus the payments recorded) and any shortfall.
- **A quarter's check-in** adds an **Estimated tax** step: the quarter's contract income and the share of it to set aside, the next
  deadline, and a tick that this quarter's estimate was paid, with the amount. "Nothing due this quarter" completes it too.
- The next deadlines are `tax_deadline` rows in `coming_up`, so Coming up lists them with the quarter's expected amount.
- With no contract income items nothing is shown anywhere. From the command line: `python -m app.admin tax paid|unpaid MONTH`. The
  payments travel in `settings.zip` as `tax_payments.json`; the `tax` dataset reaches the review and MCP. Tax calculation, preparation
  and reading tax forms are out of scope.
- **Once a year, the withholding check**: the annual check-in's "Record last year's tax outcome" item takes one amount per tax year,
  a refund or a bill (tax owed), chosen from a list so no sign is typed. The year in review shows the trend; a refund or a bill of at
  least `withholding_note_at` (1000) two tax years running adds "consider adjusting withholding". It travels in `settings.zip` as
  `tax_outcomes.json`; from the command line, `python -m app.admin tax outcome YEAR refund|owed AMOUNT`.

## The quarter

"How did this quarter go, against the last one and the same one a year ago?" A quarter is three budget months counted from the
`year_start_month` rule (default 1, calendar quarters; with 7, July to September is Q1 and the label carries the year the budget year
starts in). A quarter's figures are the sums of its months, and every comparison is **a month at a time**, so a quarter with only one
or two months loaded (labelled "2 of 3 months") still compares fairly. A quarter that is not loaded is shown as not loaded, never as zero.

- **The check-in** at a quarter's last month adds **The quarter** step: money in, living spend, debt paid and kept against the quarter
  before and a year before, the categories that moved most, net worth and debt balances over the quarter, and the next quarter.
- **The Quarter tab** on the dashboard has the rest: the change in percent and the five categories that moved most against each.
  Movers are living spend: the debt groups and the savings goal groups are set apart (the Debt payments line already has them). A mover
  that moved the same way the same quarter a year before is marked *also last year*; when half the movers in a table or more are, one
  sentence under that table says so instead of a mark on each row. Either way it means a yearly bill or a season, not a change in habit.
  A figure that changed sign (kept turning negative) gives the dollar change and says so, never a percent.
- **The next quarter**: a month's income, spend and debt from the same months a year before, so a season keeps its shape, and what is
  dated in it in Coming up (payoffs, yearly bills, tax deadlines, life events).
- **The review** of a quarter's last month carries one more section, "The quarter".
- From the command line, read-only and safe against a live install: `python -m app.admin quarter [YYYY-Qn]` (the latest quarter by
  default). On an install built before quarters it works them out from the last build's monthly figures and saves nothing. The
  datasets `quarterly`, `cat_quarter` and `quarter_review` reach `datasets.zip` and MCP.

## The year

"Once a year, what should we look at that a month or a quarter doesn't show, and what housekeeping are we due?" A budget year is twelve
budget months from the `year_start_month` rule (default 1); its label is the year it starts in. On the year's last month the check-in
runs in year mode with two more steps, and that month's review gets one more section, "The year".

- **Year in review** (the check-in step, and **The year** on the Quarter tab): the budget year so far against the year before. Every
  figure is the sum of its months; a partial year is set against the same months of the year before when they are all loaded (year to
  date against the year before to date, `same_months` in the dataset), else the change is a month at a time; a year before that is not loaded
  is left out, never shown as zero. With it: net worth and debt balances over the year, the debts paid off (by type), the decisions
  kept and those with the largest aims, the year's life events, the categories that moved most (nominal and real), and where next year
  leads (the look ahead's twelve months). The `year_review` dataset reaches the review and MCP.
- **Yearly checklist**: seven items ship, each editable or removable on Settings → Yearly checklist; each is ticked per budget year
  with a note. The list and its ticks travel in `settings.zip` as `yearly_checklist.json` (a new install takes it while its own list
  is still as shipped). From the command line: `python -m app.admin yearly-checklist [list|add|rename|remove|tick|untick]`.

## A look ahead

"If we keep doing what we did this year, where are we in a year? In three?" The **Where the current pace leads** panel, on the Last
month and Quarter tabs and in the check-in's quarter step, answers at 3, 12 and 36 months from what the app already knows. Every
figure is an estimate at the current pace, and "How it is worked out" lists each input, so any figure can be redone by hand.

- **The pace** is the monthly net (income less living spend and debt payments), averaged over the last 12 budget months, this one
  included (or since the household's new normal: the averaging window in [Before and after a life event](#before-and-after-a-life-event));
  the last three months sit beside it, so a change of direction shows. The *Kept, at the pace* header names its window:
  "(last 12 budget months)" or "(since Feb 2026)".
- **Kept** is the pace × the months, plus the payments each debt frees from the month after its payoff estimate (listed on their own).
- **Net worth** is today's (Net worth) plus what is kept, plus what the debt payments take off the balances (each debt paid down month
  by month at its payment and APR), plus the pre-tax saving you state (Pre-tax saving) × the months, which the net-worth history counts
  in "what you did" too. The dataset's `net_worth` is the figure without it, as at 0.9; `pretax` and `net_worth_pretax` (the figure
  shown) are beside it. When today's net worth holds balances not entered yet (`net_worth_now_confirmed` false), the panel says the
  start moves when they are. "How it is worked out" gives the net-worth sum in cents, so it adds up as shown. There is no investment return unless the `assumed_growth_pct` rule sets a yearly % for asset
  balances; then every figure that uses it says so.
- **Debt-free (mortgage excluded)**: the latest payoff estimate among the other debts, when each has one. Each planned purchase
  shows the month it is reached at its own pace, or "not at this pace". The `coming_up` rows in each horizon are in the dataset.
- Not a retirement planner, a simulation or a tax projection: no planned change in income or spending is assumed. The `look_ahead`
  dataset reaches the review and MCP (a freed payment is named by its debt's type, never its account).

## Before and after a life event

"What did our spending look like before the baby arrived, and after? Before the move, and after?" A new dependent, a move or a job
change resets what a normal month is. **Before and after a life event**, on the Overview tab, sets the budget months before any life
event against the event's own month and the months after it: 6 on each side by default, 3 and 12 offered.

- Each figure is **a month's average** over the months loaded on that side, so a side with fewer months still compares fairly, and the
  line above the table says when one is short ("only 5 of 6 months loaded"). Income, living spend, debt payments, net kept and the
  savings rate, nominal or in one month's prices (the Dollars switch), so inflation is not read as a change of life.
- **The categories that moved most** in living spend, by dollars and by percent (a percent only where at least $25 a month was spent
  before), and the categories **new since** the event: nothing spent on them in any loaded month before it, and first spent in the
  event's month or the two after it (childcare, a new utility), so a category that starts a year later is not put down to the event.
- **What else differs between the sides.** The line above the table says when the two sides hold a different number of months with an
  extra paycheck (a month where an employer paid more deposits than it usually does, the third biweekly paycheck), so part of the
  change is the pay calendar; and a category among the movers is marked *a yearly bill falls on one side* when a yearly bill in it
  (Yearly bills, not one dismissed) was paid more often on one side than the other.
- **The new normal.** Any event can be marked as the new normal (Settings → Life events, *New normal*: yes). It is always the
  household's choice: nothing is marked for you, and a new `move` or `family` event only offers it. It moves **the averaging
  window**, one rule for every average that looks back: the look ahead's pace, the emergency fund's outgo, the Last month tab's
  category averages and suggested plan (its headline net still sets the month against the twelve before), the year in review and the
  review. The window is the last 12 budget months, the latest one included, so every figure counts the same months:
  - **Before the switch**, until six budget months *after* the event's month are loaded, the window stays the last 12, and each
    figure says when it will move: "From Aug 2026 averages move to the new normal: Elanor is born (Feb 2026)".
    A quarter right after a move or a birth is often full of one-off costs. A month not loaded does not count: it is still to come.
  - **From the switch**, the window is the event's own month and every loaded month after it: "the 7 budget months since Elanor is
    born (Feb 2026), the household's new normal". With two marked events, the latest that has switched starts the window.
  - **Twelve months after the event**, everything is back to the plain last 12 budget months and the since-notes go: by then the last
    12 are all after it, unless a month is missing.

  The before-and-after card's own 3, 6 and 12 months are separate: they compare the two sides and do not move the window. A short window holds
  a yearly bill at its full size: a category paid once a year (insurance, a licence) reads high there until twelve months have passed,
  so check its suggested plan before taking it (the `plan_keep_categories` rule's categories, Insurance among them by default, keep
  their plan).
- **The review** of a month within six months after an event marked as the new normal names it and its before-and-after comparison.
- The `before_after` dataset (a row per event and window) reaches MCP and `datasets.zip`; the period filter does not apply to it.
  `new_normal` travels in `settings.zip`'s `events.json`, and `python -m app.admin set-events FILE` sets it.

## Decisions

"Last month we said we'd cut eating out to $400 and put $200 extra on the car loan. Did we?" The check-in's **Next month** step writes
down what the household decides, up to three a month as a habit; the next check-in's **Last month's decisions** step asks how each
went. A decision can say what it is about and how much, so the app checks it against the month's budget and says so ("Eating Out was
$372: kept"):

| Kind | Target | Kept when | Partly when |
|---|---|---|---|
| Spend cap | a category or item, a most | spent ≤ the most | within `decision_partly_over` (10%) of it |
| Save | an item or category, a least | put in ≥ the least | ≥ `decision_partly_share` (half) of it |
| Extra payment | a debt, an extra | paid ≥ the usual payment + the extra | ≥ half the extra |
| Plan change | a category or item, a new plan | next month's planned figure within $1 of it | moved at least halfway |

The household's verdict is the one that counts. A decision can span months (until a month, or until a debt is paid off) and is
checked each month it is in force; one that ends can be carried on. A month whose files are not loaded yet is *waiting*, never "not
kept". The app's check and the figure it rested on are kept with each confirmation, so a later rebuild cannot change what was agreed.
The Last month tab lists the decisions in force and the share kept over six months, without judgement.

From the command line: `python -m app.admin decisions list|add|check|carry|remove` (see `--help`). The log travels in `settings.zip`
as `decisions.json`. The review reads the decisions and verdicts (the household's own words, as with life events), and comments on
them in place of its own earlier suggestion; a decision's note never leaves the install. The Suggested plan the Last month tab shows
is now worked out in the pipeline (`plan_suggestions`), so the tab and the check-in cannot disagree. Renaming a category, an item or
an account updates the decisions that name it.

### Each item against its average

"Groceries came in under plan, but which items in Household moved?" The Last month tab's Detail card has a third view, **Items
against their average** (the `item_trend` dataset, #318): each budget item, under the name Item mapping gives it, with last month's
planned and spent figures, its own average, the gap and a suggested plan (the average rounded up to the next $10, the categories'
rule per item). A sentence above it names the few items **worth a look**: last month at least a quarter away from the item's average
and at least $25 (`trend_flag_share`, `trend_flag_min`). The check-in's Next month step lists them too, each with its suggested plan
as a plan change in one press.

- **The window** is the last 15 budget months, this one included (`trend_window_months`), longer than the categories' 12, so an item
  that moves on a yearly rhythm is averaged over more than one turn of it. A marked new normal cuts it, as it cuts the others, and
  holds until 15 months have passed.
- **A new item** is averaged over the months it has been in use, not the whole window, and gets no suggested plan until it has six.
- **Not judged**: savings envelopes (`goal_savings_groups`) and yearly bills (#151) are never marked; the `plan_keep_categories`
  rule's items keep their plan.
- **Sinking funds** are judged on accrual, never on one month: an envelope that sets a little aside each month and spends it in a
  lump (car repairs) looks under every quiet month and far over in the month it pays out. Mark one under Settings → Item mapping →
  Canonical items (the mapping CSV's `Fund` column, or `python -m app.admin set-fund NAME yes`); the envelope a yearly bill names as
  its fund counts as one without a mark. For a fund the view shows its **long-run cost** (all it spent over the averaged months,
  divided by them), what it **holds** (planned minus spent since it was first used) and a suggested plan: that cost, or what its
  yearly bills still need a month if more, rounded up to the next $10. It is worth a look only when the plan in force falls short of
  that by a quarter and $25; a spike or a quiet month never flags it. A marked fund is judged even in a `goal_savings_groups` group.
- The review is given the items worth a look (`items_vs_average`) and may name them. `item_trend` reaches MCP and `datasets.zip`.
- **One item, month by month** (the card below Detail, #330) draws one item's months across that window: what it spent each
  budget month, what was planned and its average, with the figures as a table. Pick the item from the list; the page opens on the
  one furthest from its average, and the browser keeps the pick for the next visit. It reads `item_trend` and `budget_items`, nothing new.

## Two people at the table

"Between the two of us, who earned what, and who spent what on themselves?" When the People rule (Settings → Pipeline rules → People
and employers) names two or more people, the Last month tab has a **By person** card, and the check-in's **Where we stand** step the
same figures. For each person, and for the joint part last:

- **Earned**: the income `income_by_person` gives them, its part of the month's income, and its change since last month. It is the
  People tab's Income by earner chart, a month at a time.
- **Own envelopes**: what the envelopes `payer_prefix_by_person` and `payer_items_by_person` give them spent, and its change: the
  Spend by payer chart's figure, so envelope ownership, not who tapped the card. Joint is what no rule gives one person.
- **Accounts and decisions**: the accounts Settings → Accounts names them on, and the decisions in force this month that name them.
  Names match ignoring case and spacing; an account or decision that names no one, or a name the People rule no longer has, is listed
  once, under Joint, so nothing drops out. A change that rounds to nothing reads *no change*.

These are figures only, never "over" or "under": the check-in is done together, and there is no fair-share view. With one person, or
none, the card is absent and the `by_person` dataset is empty. It is in `datasets.zip`, the month-close review (per-person totals only,
no accounts) and MCP; `python -m app.admin by-person [YYYY-MM]` prints it. No migration: rebuild once after upgrading to emit it.

## Chart colours and hidden names

"Where did Housing go this year?" is quicker to answer when Housing is the same colour on every chart, whatever its rank, and when the
names you don't care about this month are out of the way. **Settings → Chart appearance** has a list per kind of name a chart is
coloured by, holding only the names your data has:

| Kind | Charts it colours |
|---|---|
| Categories | Where it went: the category stack |
| Catch-all items | Leaks: the catch-all envelopes (`catchall_items`) |
| Employers | Overview: Paycheck source |
| People | People: the earner and payer stacks |
| Debts | Position: the Debts timeline |
| Account types | Position: the stacks under net worth (`cash`, `owed: card`, …) |
| Life-event kinds | the life-event markers on Overview and Paycheck source (a colour only: see below) |

- **Colour**: a palette slot, `series-1` to `series-8`, which follows the brand kit by day and by night, or a fixed colour (hex, `rgb()`,
  `hsl()`, `oklch()`), the same in both. Blank keeps palette order, as before: an unassigned name takes the next slot no other name of
  its kind has claimed, so two names never share a colour by accident. A fixed colour is checked against the kit in force: under 3:1
  on a panel, or within ΔE 10 (OKLab) of `--success` or `--danger` (which mean kept and drew down), it is saved with a warning that
  names the mode. Nothing is refused for how it looks.
- **Hidden** takes a name out of its charts' bars, lines and legend, for everyone. It is display only: totals, tooltips' totals, net
  lines, tables, the review and the reconciliation still count it. A chart with hidden names says so ("2 hidden · show"); **show**
  reveals them on that chart for that viewer only, remembered in the browser like the period filter. Life-event kinds have no Hidden
  box: an event leaves the charts by its own **On the chart** switch ([Life events on the timeline](#life-events-on-the-timeline)),
  and `appearance.json` refuses `"hidden": true` on an `event_kind` (an older one in a seed directory or `settings.zip` is converted).
- No rebuild: the dashboard picks a change up on its next load. The pipeline never reads it. A rename of a category or canonical item
  carries its colour and switch. A row whose name has left the data is listed under **Not in the data**, with Delete.
- Command line: `python -m app.admin set-appearance FILE` replaces the table from an `appearance.json`, `export appearance` prints it.
  It travels in `settings.zip` as `appearance.json`. Which colours the slots *are* is the brand kit's ([docs/BRANDING.md](docs/BRANDING.md)).

## Life events on the timeline

"What happened around this change?" A job change, a move or a birth is a **life event** (Settings → Life events: month, label,
and optionally its kind and person). Each is a dotted marker on **Income against outgo** (and, for jobs and events with no kind, on
**Paycheck source**), and a line in the list under the chart, closed behind its count.

- **Merged markers.** Events within one month of each other draw as one marker with a count: a crowded season is at most one marker a
  month. Hover one, tab to it or tap it to list every event it holds; each marker is a button a keyboard reaches and a screen reader
  names ("Oct 2025 to Nov 2025, 2 life events: …"). Markers closer than a 24 px target merge too, so on a dense axis (years at phone width) no two overlap.
- **Colour by kind** comes from Settings → Chart appearance, Life-event kinds ([Chart colours and hidden names](#chart-colours-and-hidden-names)).
  A marker holding events of different colours takes the reference colour.
- **Chips above the chart** filter the markers and the list by kind ("All · Job · Move · Family …") and by person, offering only the
  kinds and people your events on the chart have. The choice is remembered in this browser, like the period filter. The Employer chart
  keeps its own rule (job events and events with no kind).
- **On the chart, per event.** Settings → Life events has an **On the chart** column: *no* keeps an event in the list (marked "not
  on the chart"), the review, the check-in and MCP, with no marker; for example "Started a new budget method". It is display only and
  travels with the event (`"on_chart": false` in `events.json`, `settings.zip`, a seed directory and `set-events`); the pipeline passes
  it through to the `events` dataset. It is a pipeline input like the rest of the event, so the dashboard shows a change after a rebuild.
- **Two ways, one each.** **On the chart** is the household's switch: an event switched off has no marker for anyone. The **chips**
  are your view: they narrow the markers and the list on your screen only. A kind has a colour in Chart appearance and no hide switch
  (#235), so no "N hidden · show" counts life events. No total, table or reconciliation changes either way. An `appearance.json` from
  before 0.9.0 that hid a kind seeds as that kind's events switched off the chart, keeping its colour.
- **Coming up.** When the period reaches the last loaded month, the chart ends in a **Coming up** strip: the next 12 months of the
  `coming_up` dataset (payoffs, yearly bills, tax deadlines, planned purchases and life events dated later), drawn dotted because they
  have not happened, never as markers off the end of the axis. A life event in it follows the same switches and chips. The **Coming
  up** list under the chart says the same in words and keeps everything later too (a payoff years out, an event in two years),
  marked "after the chart's 12 months", so nothing dated after the last month drops off the Overview.

## Try it with the sample household

`examples/sample-household/` is a synthetic household (two earners, 18 budget months, a student loan, a transfer pair, three-paycheck
months, life events (the baby's birth marked as the new normal), six accounts with two years of month-end balances) that reconciles clean, so you can see every tab before loading your own exports. The seed files go in `SEED_DIR`
(first boot only) and the exports in `IMPORT_DIR`.

Compose, from a checkout of this repo (`LEDGER_DATA` defaults to `./data`, which git ignores). The Compose file reads a `.env`;
for a look at the sample, this one turns sign-in off, so no identity provider is needed:

```sh
mkdir -p data/seed data/import
cp examples/sample-household/*.json examples/sample-household/item_mapping.csv examples/sample-household/accounts.csv examples/sample-household/balances.csv data/seed/
cp examples/sample-household/*-EveryDollar-*.csv examples/sample-household/2026-06-*.csv data/import/
cat > .env <<EOF
POSTGRES_PASSWORD=$(openssl rand -hex 24)
SESSION_SECRET=$(openssl rand -hex 32)
BASE_URL=http://localhost:8010
AUTH_DISABLED=true
I_KNOW_AUTH_IS_OFF=1
EOF
docker compose up -d
```

Then open <http://localhost:8010>. With `AUTH_DISABLED=true` anyone who can reach port 8010 is signed in, and the Compose file
publishes that port on every interface: try it on a machine others cannot reach, or change the port line in
`docker-compose.yml` to `"127.0.0.1:8010:8010"` first. `I_KNOW_AUTH_IS_OFF=1` is the app asking you to say so: without it the
container refuses to start with sign-in off. Never run a real household's data this way; [Run it](#run-it) is the real install.

Local, against a Postgres of your own:

```sh
export DATABASE_URL=postgresql://ledger:ledger@localhost:5432/ledger AUTH_DISABLED=true SESSION_SECRET=$(openssl rand -hex 32)
export SEED_DIR=$PWD/examples/sample-household IMPORT_DIR=$PWD/examples/sample-household
uvicorn app.main:app --port 8010 --no-proxy-headers --no-access-log
```

Seeding only happens into empty tables, so start from an empty database. `python -I examples/sample-household/generate.py` rebuilds
the files byte for byte (fixed seed, no clock); everything in them is invented. To try the app on a longer history,
`python -I examples/sample-household/generate.py --years 10 /tmp/ten-years` writes ten years of the same household (240 exports,
2016-07 to 2026-06) into a folder of its own: the shipped 18 months are its last, and the years before them have their own raises,
renewals and life events. Point `SEED_DIR` and `IMPORT_DIR` at that folder instead.

## Sign-in (any OIDC provider)

The app is its own OIDC client — no authenticating proxy in front of it. Any OpenID Connect provider with a discovery document
works (Authentik, Keycloak, Authelia, Zitadel, Entra ID, …) as long as it can:

- register a confidential client using the authorization-code flow, with redirect URIs `https://ledger.example.com/auth/callback`
  and `https://ledger.example.com/signed-out` (the `post_logout_redirect_uri` that **Sign out** sends);
- put the user's groups in a `groups` claim, in the ID token and from userinfo;
- issue a refresh token (the app asks for `offline_access`), which the group re-check below uses.

Put the issuer URL (the one with `/.well-known/openid-configuration` under it) and the client ID/secret in `.env`, and set
`ALLOWED_GROUPS` to the group(s) that may use the ledger. **`ALLOWED_GROUPS` is required**: unset or empty, the app refuses to
start, rather than admitting everyone the provider authenticates.

**Example: Authentik.**

1. Authentik → Applications → Providers → **Create** → OAuth2/OpenID Provider. Confidential client, any authorization flow,
   signing key selected. Redirect URIs, both with matching mode **Strict**:
   `https://ledger.example.com/auth/callback`, and `https://ledger.example.com/signed-out` (the `post_logout_redirect_uri` that
   **Sign out** sends).
   Scopes: the default `openid`, `email` and `profile` mappings, plus `offline_access` (the app needs a refresh token for the group
   re-check below). There is no separate groups mapping to add: Authentik's default `profile` mapping is what puts the `groups`
   claim in the token and userinfo. The app also asks for a `groups` scope, for providers that use one; Authentik ignores a scope
   it has no mapping for, so that is harmless. To check, open the provider's **Preview** tab, pick a user, and look for `groups`.
2. Applications → **Create** an application with slug `ledger` (the name can be anything), bound to that provider. Restrict it with
   a policy binding on the group you will put in `ALLOWED_GROUPS`, for example `ledger-users` (the app enforces it too).
3. Put the provider's client ID/secret and the issuer URL in `.env`. The path segment is the application's **slug**, not its name:
   `https://auth.example.com/application/o/ledger/`.

**Viewers and editors.** Everyone admitted by `ALLOWED_GROUPS` can see the dashboard and `/api/*`. Set `EDITOR_GROUPS` (default: same as `ALLOWED_GROUPS`) to the subset
that may also upload, rebuild, edit settings and generate reviews; other members get no nav links for those and a 403 page if they open them. Role changes at the IdP apply at the next group re-check.

Sign-in lasts `SESSION_MAX_AGE` (12 h). Every `GROUP_RECHECK_SECONDS` (5 min) the app refreshes the token and reads `groups`
again, so removing someone from the group, or disabling them at the provider, signs them out within that interval; if the provider
cannot be reached for the re-check, the session also ends. **Sign out** ends the provider session too (`id_token_hint`), where the provider supports RP-initiated logout.
The tokens stay in the database (`auth_sessions`); the cookie holds only a random id. Upgrading signs everyone out once.
A theme in `BRAND_DIR` that loads fonts or images from a host other than Google Fonts needs that host in `CSP_STYLE_SRC` /
`CSP_FONT_SRC` / `CSP_IMG_SRC` (see `.env.example`); otherwise the browser's Content-Security-Policy blocks it.

**API tokens** (scripts, monitoring, agents). An editor creates personal tokens on **Settings → API tokens**; each is shown once
(only its hash is stored), given a scope, and revocable there, with its last-used time. Send it as `Authorization: Bearer hl_…`.
What each scope reads:

- **`read`**: every `/api` dataset (`/api/datasets`, `/api/dataset/{name}`), **account names included** (`balances`, `payoff`,
  `verify` and the rest, as the dashboard has them), `/api/status`, `/api/build`, `/metrics` (e.g. a Prometheus `authorization`
  block) and the MCP endpoint. For your own scripts and monitoring.
- **`mcp`**: the MCP endpoint, and at `/api/datasets` and `/api/dataset/{name}` only the datasets MCP serves, as MCP serves them:
  derived figures without account names (any other dataset is a 404). Everything else is a 403. For an agent.
- **`read+review`**, **`mcp+review`**: the same, and `save_review` through MCP can also write month-close reviews.

Tokens never open a page, never download an export and never upload, rebuild or change settings; a revoked or unknown token gets 401. When the group re-check finds the owner is no longer
an editor, their tokens are revoked; revoke a token by hand when someone leaves and never signs in again.

Without a browser (a headless install, or a test copy whose sign-in points at the live site), make one from the shell:

```sh
(umask 077; docker compose exec -T ledger python -m app.admin new-token "homelab check" --owner you@example.com --scope read > token.txt)
```

It runs the page's own checks and prints the token alone on standard output, once (messages go to standard error; the `ledger.admin`
log line gives its name and scope, never the token). `umask 077` keeps `token.txt` readable by you alone; delete it once the token
is stored where it is used. The owner must be an editor this install knows: one with an unexpired sign-in, one who
already owns a live token, or `dev@localhost` with `AUTH_DISABLED=true`. The token is theirs, so it is listed and revocable on their
Settings → API tokens page, and revoked with theirs if they stop being an editor. A bad scope, an empty name or an unknown owner exits 1
and creates nothing. `list-tokens` shows the live tokens (never the tokens themselves) and `revoke-token NAME` revokes one.

`AUTH_DISABLED=true` skips all of this for local development and signs you in as `dev@localhost`. Never set it in production.
With auth on, the app refuses to start (and prints why) on a missing or short `SESSION_SECRET`, missing OIDC settings, or unset or empty `ALLOWED_GROUPS`; `AUTH_DISABLED=true` in the container image (which listens on all interfaces) or with a non-localhost `BASE_URL` also needs `I_KNOW_AUTH_IS_OFF=1`.

## Connect an agent

The app serves an [MCP](https://modelcontextprotocol.io) endpoint at `/mcp` (streamable HTTP) so Claude Code, Claude Desktop or any
MCP client can read the month-close figures. Create an `mcp` token on **Settings → API tokens** (`mcp+review` if the agent
should write reviews), or without a browser with `python -m app.admin new-token NAME --owner EMAIL --scope mcp+review`
([API tokens](#sign-in-any-oidc-provider)), then:

```
claude mcp add --transport http bearings https://ledger.example.com/mcp --header "Authorization: Bearer hl_YOUR_TOKEN"
```

Tools: `list_months`, `get_dataset(name)`, `month_summary(m)`, `category_trend(category, months)`, `goals()`, `review(m)`,
`review_instructions()`, and `save_review(m, sections)`, which needs a review scope (`mcp+review` or `read+review`), replaces that month's review and records
the token that wrote it. The endpoint accepts API tokens only (no browser session, not even with `AUTH_DISABLED=true`). It serves
derived datasets only: there is no `transactions` tool, and merchants, notes and raw rows never leave through MCP. The token is
what keeps an agent to that: one that can make an HTTP request can also send its token to `/api`, where an `mcp` token reads only
these datasets but a `read` token reads every dataset, account names included.

**If it doesn't connect.** `claude mcp list` shows only ✗, so ask the endpoint directly:

```
curl -i https://ledger.example.com/mcp -H "Authorization: Bearer $(cat token-file)" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

- **200** with a list of tools: the token and the endpoint are fine; look at the client's configuration.
- **400 `Invalid HTTP request received.`** (or your reverse proxy's own 400 page): the header itself is malformed, usually a
  control character or a line break in the token (a corrupted token file, a pasted newline). uvicorn rejects it before Bearings
  sees it, so the access log has no line for it, only uvicorn's own `Invalid HTTP request received.` warning, with no path; a
  proxy that rejects it first leaves nothing in the app's log at all. To skip the proxy, run the same curl against the app's port
  on the host (`http://127.0.0.1:8010/mcp`). Look at the token with `od -c token-file`: it should be `hl_` and letters, digits,
  `-` and `_`, then at most a final `\n`, nothing else (a `\r` or anything else is the fault).
- **401 `an API token is required: Authorization: Bearer hl_...`**: no `Authorization: Bearer` header (a header without the
  word `Bearer` counts as none), or a token that is empty, wrong or revoked. With a token sent (even an empty one),
  `WWW-Authenticate` ends in `error="invalid_token"`. Create a new one on **Settings → API tokens**.
- **307** to `/mcp`: the URL ends in `/mcp/`; drop the slash.
- **`save_review` fails with `this token's scope (mcp) does not include review`**: the connection is fine (the reply is a 200
  with `"isError": true`); the token cannot write reviews. Create an `mcp+review` token.

## Month-close review

With a review provider configured, the Close-a-month page can write a review of any loaded month. It sends derived figures only
(planned vs spent per envelope, category totals, monthly totals, trailing-twelve averages, goals) — never transactions, merchants
or notes — and stores both the prompt and the result so it can be audited. The review appears on the dashboard's **Last month** tab.

The provider is chosen by `REVIEW_PROVIDER` (default `anthropic`, which uses `ANTHROPIC_API_KEY`): `openai` (any OpenAI-compatible
endpoint, via `REVIEW_BASE_URL` such as `https://host/v1`, and `REVIEW_API_KEY` where the server wants one), `ollama`
(`REVIEW_BASE_URL=http://ollama:11434`, no key, so a homelab can run it fully offline) or `gemini` (`REVIEW_API_KEY`). Every
provider except Anthropic needs `REVIEW_MODEL`; none is guessed. The **Reviews** page overrides provider, model and base URL per
household and has a Test connection button. The stored review records `provider:model`. **The API key (`REVIEW_API_KEY`) is sent to
whatever Base URL is set**, here or on the Reviews page, so only an editor you trust should be able to change it; a base URL with a
link-local, unspecified, multicast or cloud-metadata address (for example `169.254.169.254`) is refused, in any spelling, at save and at send.
`REVIEW_MAX_TOKENS` (default 16000) is the output limit, thinking included: a model that thinks before answering can use most of
it (one real review used about 7,900), and a reply that stops at the limit is reported as such. An OpenAI-compatible server that
checks the limit against the model's context length (vLLM does) may need a lower value. Replies wrapped in markdown fences or prose are tolerated.

## Suggest a feature

**Suggest a feature** (linked from the footer of every page, and from Settings) drafts a feature request and opens GitHub's issue
form for this repository, prefilled with it, in a new tab. You read it over there and submit it under your own GitHub account;
nothing is sent until you press Submit on github.com, and the app makes no call of its own. The link is built in the browser, so
what you type never reaches the app's server or its access log. The one thing attached without being typed is the app's version.
The issue is public: leave out amounts, names and anything from your books. A link holds about 2,000 characters; when the text
is longer, the end of the longest fields is cut, and the page says which and by how much, so you can paste the rest on GitHub.
Without JavaScript the button opens the empty form with only the version filled in. Viewers can use it as well as editors.

`FEEDBACK_REPO` (`owner/name`, default `JKBeeman92/household-ledger`) is the repository the link points to; set it empty to hide
the page and its links (the page then answers 404), for example on a fork that takes no requests. Requests arrive labelled
`enhancement` and `needs: triage`; [CONTRIBUTING.md](CONTRIBUTING.md#triage) says what happens next.

## Local development

```sh
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
export DATABASE_URL=postgresql://ledger:ledger@localhost:5432/ledger AUTH_DISABLED=true SESSION_SECRET=$(openssl rand -hex 32)
uvicorn app.main:app --reload --port 8010 --no-proxy-headers --no-access-log
```

Before changing anything a household sees, read [docs/DESIGN.md](docs/DESIGN.md); [CONTRIBUTING.md](CONTRIBUTING.md) has the rest.

Layout: `app/` (FastAPI, templates, static), `pipeline/` (the scripts and the seed data), `db/migrations/` (numbered SQL, applied at start), `examples/sample-household/` (synthetic data for a first run).

## Privacy

This is financial data. Keep it behind SSO, keep the database on an encrypted volume, and back it up (see [Backups](#backups): the `ledger`
database plus the `seed/`, `brand/` and `import/` directories are the whole state). The container runs as a non-root user and
makes outbound calls only to the identity provider (sign-in and the group re-check) and when you ask for them: to the review
provider you configured when you press Generate review, to the price-index source when you press Fetch latest on the CPI page, and
to the webhook URL an editor set on the Webhooks page ([docs/WEBHOOKS.md](docs/WEBHOOKS.md)). Only derived figures are sent, never
transactions. The pages themselves load nothing from outside: the shipped brand kit serves its own fonts, and the charting
library is vendored. (A brand kit you mount may import fonts from a font service; that is the kit's choice.) [Suggest a
feature](#suggest-a-feature) only opens a link to github.com in a new tab, with no referrer; what it carries is what you typed and
the version, and nothing goes until you submit it there.

## License

MIT.
