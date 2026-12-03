# First-run checklist

For a new install, or the first start of a new release (read that release's notes in [`UPGRADING.md`](UPGRADING.md) first). `README.md` covers the install itself; this is what to try once the
container is up. Replace `https://ledger.example.com` with your `BASE_URL`. If a step fails, open an issue with the relevant lines
of `docker compose logs ledger` (check them for anything private first).

- [ ] **The container starts.** `docker compose ps` shows `ledger` healthy. The compose file runs it with a read-only root, no
      capabilities and a 256 MB `/tmp`; an error about a read-only file system means something writes outside `/tmp`, which is a
      bug to report, not a setting to loosen.
- [ ] **Allowed groups.** `ALLOWED_GROUPS` is set in `.env`. Since 0.2.0 it has no default: unset or empty, the container
      refuses to start and `docker compose logs ledger` says so (it used to fall back to `admins`).
- [ ] **Health.** `curl -s http://localhost:8010/healthz` returns `{"ok":true,"last_build":"none"}` on an empty database, and
      `"last_build":"ok"` after the first successful rebuild.
- [ ] **Through the proxy.** `https://ledger.example.com/healthz` answers through the reverse proxy, and the certificate is valid.
      Test from a client (a phone and a laptop), not only from the server: a hostname that exists only in local DNS fails on a
      client that resolves through another server (an ISP's IPv6 DNS, or the browser's secure DNS), and the app logs nothing
      (README, "A hostname that exists only in local DNS"). Then set `FORWARDED_ALLOW_IPS` to the address after `via` in a
      `ledger.access` line of `docker compose logs ledger` (README, "Finding the value for `FORWARDED_ALLOW_IPS`"), restart, and
      check that a request through the proxy still shows `<browser address> via <that address>`.
- [ ] **Sign-in and sign-out.** Sign in through your OIDC provider; **Sign out** also ends the provider session and lands on
      `/signed-out`. This needs the `offline_access` scope and the `/signed-out` redirect URI (README, "Sign-in").
- [ ] **Group re-check.** Remove a test account from the allowed group at the provider; within `GROUP_RECHECK_SECONDS` (default
      five minutes) its next page load is signed out.
- [ ] **Import and rebuild.** With `IMPORT_DIR` set, `docker compose logs ledger | grep "import dir"` shows one line with the
      number of files loaded, and the container starts whatever happens. `import dir … failed` means the import stopped before any
      rebuild (a single unreadable file does not do that: it is skipped and named in the build log); `… N file(s) stored, … the rebuild after them failed` means the files are in and the rebuild stopped. On a
      first start with an empty mapping that is expected: it names the unmapped items. On Settings → Item mapping press **Draft a
      mapping from my budget groups**, check the draft (pass-through money needs `exclude`), add it, then press **Rebuild without
      uploading**. Without a browser: `docker compose exec ledger python -m app.admin draft-mapping > draft.csv`, review it, then
      `add-mapping` and `rebuild` (README, "Without a browser").
      If Close a month then lists **Money held for someone else?** (`PASS-THROUGH?` lines after `rebuild` on the command line),
      decide for each item: `exclude` if it was someone else's money (even when none went back out through the item: it may
      have been handed over by a transfer), or leave it if it was a refund or your own money. On a long back catalogue, check
      what it lists against what you remember and move the `pass_through_*` rules (README) if it lists too much or too little.
      Upload one month on **Close a month** (a `.zip` works too): the page returns at once, shows the build running, then a
      "Last upload" panel and a clean reconciliation. Upload a file of a few MB through the proxy too: a 413 from the proxy (not the
      app) means its body-size limit is below `MAX_UPLOAD_MB`.
- [ ] **Another budget tool** (optional). Upload a transactions CSV and a budget CSV that are not named like exports (the internal format, or EveryDollar's): the Set up a source profile page
      opens, and confirming it stores the month (README, "Other budget tools"). Then a `.zip` of two or more further months from
      the same tool opens the batch table (file, profile, kind, budget month, how it was found); check the months, confirm once, and
      one rebuild stores them all. `python -m app.admin import DIR --profile NAME --dry-run` prints the same table and stores nothing.
- [ ] **Dashboard.** All eight tabs draw on a desktop and on a phone.
- [ ] **Settings.** Edit and save one mapping row, one goal and one event; a deliberate typo in the rules JSON is refused with the
      key named. If Item mapping lists "names that look like one envelope", decide for each: one canonical name, or apart on purpose.
- [ ] **Own brand kit** (optional). With a `theme.css` in `BRAND_DIR`, `docker compose logs ledger | grep "brand:"` shows either
      "passes every contrast check" or one line per failing pair, and Settings shows the same count (docs/BRANDING.md).
- [ ] **Check-in.** **Check-in** in the top bar opens the latest month's check-in; each step opens in place, and `python -m app.admin
      checkin status` prints the same steps.
- [ ] **Command line.** `docker compose exec ledger python -m app.admin export rules` prints the rules JSON.
- [ ] **Review** (optional). With a provider configured, generate one review (it asks for confirmation and shows an approximate
      input-token count), open `/reviews/history` to see the prompt that was sent, then hand-edit a section and save it.
- [ ] **Price index.** **Fetch latest CPI** on the CPI page reaches the source and reports months added or replaced.
- [ ] **Exports.** Download `ledger.csv`, `datasets.zip`, `sources.zip` and `settings.zip` from **Close a month**. Keep the
      `settings.zip`: it is your mapping, goals, events and rules as seed files, the way back if a later upgrade's migration goes wrong.
- [ ] **API token and metrics.** Create a `read` token on Settings → API tokens;
      `curl -H "Authorization: Bearer hl_…" https://ledger.example.com/metrics` returns Prometheus text; revoke the token and the
      same call returns 401.
- [ ] **MCP** (optional). Add the endpoint to an MCP client (README, "Connect an agent") and ask it for the list of months.
- [ ] **Webhook** (optional). Set a URL and secret on the Webhooks page and press **Send test event**.
- [ ] **Backup and restore.** Take one dump (README, "Backups") and restore it into a scratch database.

## One monthly check-in, on the sample household

The checklist above shows the parts work; this walks one whole check-in ([CHECK-IN.md](CHECK-IN.md)) so you know what each step
shows before your own month arrives. Do it on a scratch install loaded with the sample household (README, "Try it with the sample
household"), not on your own: it saves balances, verdicts, a decision and a finished check-in. From a checkout, the README's local
commands start one on `http://localhost:8010` against an empty database; run the `python -m app.admin` commands below with the
same `DATABASE_URL`. The sample household's figures are fixed, so what you see should match the figures below.

- [ ] **Open it.** **Check-in** in the top bar (or `/checkin`) opens `/checkin/2026-06`, the latest month loaded. June ends a
      quarter, so the eyebrow says *Check-in · quarterly*. A panel says 17 earlier months, January 2025 to May 2026, have no
      check-in; leave it for the end. Eleven steps are listed, the first one still to do is open, and the foot of the page says
      "8 steps still to do" with **Finish the check-in** disabled.
- [ ] **1 Files** is *done*: `2026-06-budget.csv` (28 rows) and `2026-06-transactions.csv` (44 rows), the month in the internal
      format; the other 17 months are EveryDollar's files.
- [ ] **2 Clean books** is *done*: "all 28 envelope-months reconcile, and every item is mapped".
- [ ] **3 Balances** is *to do*, 0 of 6 confirmed. Each field holds a suggestion, and the line under each account says how it was
      worked out (the student loan: from $16,674.56 at the end of May 2026, plus interest, less $275.00 paid). Under the table,
      *When the debts are gone* gives the student loan's payoff month, May 2032 at $275 a month. Press **Save balances** without
      changing anything: the message says "Saved 6 balances for the end of June 2026. Every account is confirmed. Rebuilding in the
      background." While that build runs, Files reads *rebuilding*; reload once it has finished.
- [ ] **4 Last month's decisions** lists the two made at the May check-in, each with the app's reading ("$275 was paid to Student
      Loan: not kept", "Groceries was planned at $720: not kept"). Choose a verdict for each and press **Record how it went**: "Marked
      “An extra $50 on the student loan” as not kept."
- [ ] **5 Goals to confirm** asks for Pre-tax saving, Rosie and Estimated tax set aside. **Confirm** each: "Pre-tax saving, Rosie:
      confirmed unchanged."
- [ ] **6 Where we stand**: opening it marks it read. Income $6,160, living spend $4,204, debt paid $275: kept $1,681; net worth
      $65,980, +$199 since last month, split into what you did and what happened; estimated tax $584 short; the emergency fund at
      2.1 months, with a note that from Aug 2026 the averages move to the new normal (Elanor's birth); debt-to-income 4.2%; **By
      person** for Rosie, Sam and Joint; and the planned trip to Rivendell.
- [ ] **7 The quarter**: opening it marks it read. 2026 Q2 against 2026 Q1 and 2025 Q2 (income $6,101 a month, net kept $1,544),
      the three categories that moved most (Insurance first, marked *also last year*), net worth +$5,715 over the quarter, and
      where the pace leads in 3, 12 and 36 months.
- [ ] **8 Estimated tax**: $6,544 of contract income this quarter, $1,636 to set aside at 25%, next deadline the Q3 federal
      estimate in September 2026. **Mark this quarter's estimate paid** (the amount is filled in): "Marked the June 2026 quarter's
      estimated tax paid."
- [ ] **9 Coming up**: opening it marks it read. Two items in September 2026: Elanor starts at the Bywater nursery, and the Q3
      federal estimate, $1,636.
- [ ] **10 Review** is *skipped* without a review provider. With one, **Write review** shows what would be sent first.
- [ ] **11 Next month** offers six rows from the Suggested plan. **Add to the plan** on the first (Savings: $930 to $320): "Added
      “Plan Savings at $320” for July 2026." **Say there are no changes this month** would complete the step too.
- [ ] **Finish.** The foot of the page now says "Every step is done or skipped." Press **Finish the check-in**: "The June 2026
      check-in is done. Next to catch up: January 2025." The page moves to January 2025's short form (*Check-in · monthly ·
      catching up*): Files, Clean books and Balances only.
- [ ] **Afterwards.** The dashboard's Last month tab says "June 2026 check-in: done" with today's date, and 17 earlier months
      without one. `python -m app.admin checkin status 2026-06` prints the eleven steps and exits 0. With a webhook set, it
      received `checkin.completed`.

To see the **year-end** steps on the same household, start again on another empty database and make June the year's last month
before opening the check-in: `python -m app.admin export rules > rules.json`, add `"year_start_month": 7`, then
`python -m app.admin set-rules rules.json` and `python -m app.admin rebuild`. June 2026 is then a *Year-end check-in* of thirteen
steps, with **Year in review** (budget year 2025, July 2025 to June 2026) and the **Yearly checklist** (seven items) beside the
quarter's.
