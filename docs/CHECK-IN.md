# The check-in

Once a month (and, on the last month of a quarter or a year, a little longer) a household sits down with the ledger: sees where it
stands, decides what to adjust, and keeps the direction in view. **Check-in** in the top bar opens it for the latest month loaded
(`/checkin/YYYY-MM`). It is a short list of steps, each with a status: *to do*, *done*, *skipped* or *needs attention*. A step opens in
place; the page remembers where you are, so it can be done in one sitting or across a weekend. **Finish the check-in**, at the foot
of the page, is enabled once no step is to do or needs attention; it records who pressed it and when, and tells your webhook
(`checkin.completed`, [WEBHOOKS.md](WEBHOOKS.md)).

The eyebrow above the month's name says which kind it is: *Monthly*, *Quarterly* or *Year-end*. A step that does not apply is left
out (Balances until there are accounts, Last month's decisions until one is in force), and the page numbers the steps it shows, so
the numbers below are the monthly order, not always the number on the page.

## A month

Set aside half an hour, with last month's statements to hand (or your bank's app).

1. **Files.** Export the month's two files from your budget tool and upload them with the step's own form (or on Close a month).
   The step is done once both are loaded and the ledger has rebuilt. A later save that rebuilds (balances, a changed goal) shows it
   as *rebuilding* for a moment; reload when the build has finished.
2. **Clean books.** Every envelope's transactions should add up to what the budget tool says was spent, and every item should have an
   Item mapping row. An item without one stops the ledger being built; the step says so and links to Close a month, where you add
   Item mapping rows and the ledger is rebuilt. Fix what you can (add the rows, re-export a month); a difference you have decided to
   live with can be acknowledged.
3. **Balances.** One figure per account: what it stood at on the last day of the month. Each field is filled in with a suggestion
   (last month's balance; for a debt, less the month's payment, plus interest at its APR). Saving a suggestion unchanged confirms it.
   The step appears once you have accounts (Settings → Accounts). Under each debt, its estimated payoff month at last month's
   payment and how it moved since last month's estimate (README, "Payoff estimates and coming up").
4. **Last month's decisions.** What you decided at an earlier check-in, each with the app's own check where it names a category,
   item or debt and an amount ("Eating Out was $372: kept"), and your verdict: kept, partly kept or not kept. A decision that ends
   this month can be carried on to the next. A month whose files are not in yet shows as waiting, never as not kept. The step
   appears once a decision is in force, and is part of the catch-up form, so each missed month is checked in turn.
5. **Goals to confirm.** The standing figures the app asks about each month: any goal with no value yet, and any whose note says
   to ask (pre-tax saving, say, and the share set aside for estimated tax while contract income is set). Save each as it is to
   confirm it, or give the new value; a new value rebuilds the ledger.
6. **Where we stand.** The month in a few lines: what was kept, net worth and how it moved (what you did, what happened to you;
   the change and what happened wait until the month's balances are entered at the Balances step), the
   year's estimated tax and what is set aside for it (with contract income), the emergency fund, debt-to-income, and each planned
   purchase: saved so far, what it takes a month from here, and whether the last three months' pace gets there. Once one is
   reached it asks whether you bought it (and, for a loan, offers to set up the debt).
   With two or more people in the People rule, **By person**: what each earned and its part of the month's income, what their own
   envelopes spent, each with its change since last month, their accounts and the decisions that name them, and the joint part last.
   Figures only, never over or under (README, "Two people at the table").
   Read it together; opening it marks it read. The Last month tab has the detail.
7. **Coming up.** What falls in the next three months: estimated payoffs, yearly bills (with what is set aside for each, and
   what a month would cover the rest), life events already dated, tax deadlines, and planned purchases at their target month. Read
   it together; opening it marks it read.
8. **Review.** If a review provider is set up, press **Write review** (it shows what is sent, and roughly what it costs, before
   anything leaves), then read it; or skip the step. Without a provider, the step is skipped.
9. **Next month.** Write down what to do differently next month: up to three is usually enough (a fourth is allowed, with a note).
   A decision can name a category, a budget item or a debt and an amount, so the next check-in can check it: a spend cap, a save,
   an extra payment (until a date, or until the debt is paid off), or a plan change, checked against next month's planned figure.
   A row of the Suggested plan can be taken in one press. The plan averages the last 12 budget months, this one included, or, once
   six budget months after a life event the household marked as its new normal (Settings → Life events) are loaded, the months since
   it; before that it says the month it will move. These are the months the quarter step's pace, the emergency fund in the Where
   we stand step and the year in review use, said the same way (README, "Before and after a life event"). Under it, the items
   far from their own average over the last 15 budget months (README, "Each item against its average") can be taken the same way,
   as a plan change for that item. **Say there are no changes this month** completes the step too (and can be undone).

Then **Finish the check-in**. The Last month tab says "October 2026 check-in: done 2 Nov 2026", or how many steps are left.

## Catching up

Skipped a month or two? The page says which months have no check-in ("September and October have no check-in") and offers
**Catch up on earlier months**. Each earlier month gets a short form, oldest first: files, clean books, balances, and last month's
decisions when one was in force. Finishing one moves on to the next month to catch up, and after the last of them to the latest
month, which gets the full sit-down. For an earlier month, an account that had no balance yet is optional (it may not have existed
then); enter past statement balances under Settings → Accounts → Balances history if you have them.

## A quarter

On the last budget month of a quarter the check-in runs in **quarter** mode (March, June, September and December when the year starts
in January). Two steps come after Where we stand:

- **The quarter**, read in place: this quarter against the one before and the same quarter a year ago, a month at a time (income,
  living spend, debt payments, net kept and the savings rate, with whether each change is better or worse); the three living-spend
  categories that moved most since the quarter before (marked *also last year* when last year moved the same way, which is a yearly
  bill or a season rather than a habit); net worth and debt balances over the quarter; what a month of the next quarter brought in
  and spent a year before, and how many items are dated in it; and where the current pace leads in 3, 12 and 36 months (what is
  kept, net worth, and when the debts other than a mortgage are gone). Opening it marks it read. Talk over what moved; a decision
  for next month (Next month) is where a change in habit goes. The Quarter tab on the dashboard has the percentages and the full lists.
- **Estimated tax**, only if the household has contract income (Settings → Goals → Estimated tax): the quarter's contract income and
  the share to set aside, the next deadline, and the year so far. **Mark this quarter's estimate paid** with the amount paid (the
  expected amount is filled in), or **Say nothing is due this quarter**. Either can be undone.

Then Coming up, Review and Next month as in any month.

## A year

On the year's last budget month (December, unless the `year_start_month` rule says your year starts elsewhere) it runs in **year**
mode. The year's last month ends a quarter too, so the quarter's steps run as well, and two more join them, in this order after
Where we stand: The quarter, **Year in review**, Estimated tax, **Yearly checklist**. With accounts, a decision in force and
contract income, that is thirteen steps.

- **Year in review**, read in place: the year against the year before (totals; a partial year against the same months of the year before when they are loaded, else a month at a time),
  the savings rate, net worth and debt balances over the year with the debts paid off, the decisions kept and the ones with the largest
  aims, the year's life events, the categories that moved most, and where next year leads at the current pace, in one line that
  links to the quarter step, which has the estimate in full. The Quarter tab shows the same year beside the quarter, all year round.
- **Yearly checklist**: the household's once-a-year housekeeping, ticked one by one with a note for next year. Seven items ship
  (insurance renewals, beneficiaries, credit reports, subscriptions, next year's goals, last year's tax outcome, the yearly bills
  list); change the list on Settings → Yearly checklist. It is done when every item is ticked, or skip it. The tax outcome item
  asks for last tax year's refund or bill, and the year in review shows the trend, with a note after two large ones running.

Set next year's targets in the goals item (Settings → Goals); the look ahead reads them. Make sure each account has a balance for the
year's last month, so next year's net worth has its year-over-year change.

## Reopening

A done check-in can be reopened with **Reopen the check-in** (a late correction, a forgotten balance). Its first completion date is
kept, and **Finish the check-in** records it again. A step added by a later release appears on check-ins not yet done, never on
done ones.

## When a finished month changes

Finishing keeps the month's headline figures: income, living spend, debt payments and net kept. Uploading that month's files again,
or a rebuild after a mapping change, can move them. The month is not locked, because a correction should stay possible, but it is not
silent either: the check-in shows **Restated since the check-in** with each figure as it was finished on, as it is now, and the change,
and Close a month lists the same under Loaded months. Before an upload, Close a month says which chosen files are for a month whose
check-in is finished. To sign off on the new figures, reopen the check-in and finish it again. A check-in finished before 1.0.0 kept
no figures, so it shows no such note.

From a shell: `python -m app.admin checkin status [YYYY-MM]` prints the steps and exits 0 when done, 1 while steps are left.
Completing stays in the browser: it is the household's sign-off.
