#!/usr/bin/env python3 -I
"""Generate the synthetic sample household: 18 months of exports plus the seed files. The last month is in the internal format
(YYYY-MM-transactions.csv / YYYY-MM-budget.csv, ISO dates; pipeline/filenames.py), the others as EveryDollar names its exports,
so a first run exercises both (#161).

With --years N it writes N years of the same household instead (#167, the ten-year scale check): the shipped 18 months, unchanged,
are its last 18, and the years before them are drawn from a random stream of their own, at lower prices and pay (a raise each July,
the rent up at each October renewal), with a few life events of their own spread over them. The month-end balances start half a year
before the first export and carry on into the shipped months' figures. The shipped files are written only without --years, which
needs an output directory other than this script's own.

Deterministic (fixed seed, no clock, no environment). Everything here is invented.
    python -I generate.py [output-dir]              # default: the directory this script lives in
    python -I generate.py --years 10 OUTPUT-DIR     # ten years, 2016-07 to 2026-06: 240 exports
"""
import argparse, csv, json, random
from datetime import date, timedelta
from pathlib import Path

SEED = 8
HEX = "5ca1ab1e"
FIRST = (2025, 1)
MONTHS = 18
ACCOUNT = "Bywater Checking"

# group, item, canonical, category, flow, planned $, merchants, (min, max) transactions per month, spread of actual vs planned
ITEMS = [
    ("Income", "Rosie Paycheck", "Paycheck", "Income", "income", 0, ["HOBBITON MILL PAYROLL"], None, None),
    ("Income", "Sam Contract Income", "Contract Income", "Income", "income", 1900, ["Gaffer's Garden Works", "Sackville Estates"], (1, 3), (0.8, 1.25)),
    ("Giving", "Charity", "Generosity", "Giving", "expense", 380, ["Bywater Parish Alms"], (1, 2), (1.0, 1.0)),
    ("Savings", "Emergency Fund", "Emergency Fund", "Savings", "expense", 300, ["Green Hills Credit Union"], (1, 1), (1.0, 1.0)),
    ("Savings", "Holiday", "Holiday", "Savings", "expense", 100, ["Bywater Market", "Hobbiton Toys"], (0, 0), (1.0, 1.0)),
    ("Housing", "Rent", "Rent", "Housing", "expense", 1450, ["Bywater Property Co"], (1, 1), (1.0, 1.0)),
    ("Utilities", "Electric", "Electric", "Utilities", "expense", 95, ["SHIRE POWER & LIGHT"], (1, 1), (0.85, 1.2)),
    ("Utilities", "Water", "Water", "Utilities", "expense", 48, ["Bywater Water Works"], (1, 1), (0.9, 1.1)),
    ("Utilities", "Internet", "Internet", "Utilities", "expense", 65, ["Hobbit Hole Fibre"], (1, 1), (1.0, 1.0)),
    ("Insurance", "Renters Insurance", "Renters Insurance", "Insurance", "expense", 22, ["Brandybuck Mutual"], (1, 1), (1.0, 1.0)),
    ("Insurance", "Car Insurance", "Car Insurance", "Insurance", "expense", 118, ["Brandybuck Mutual"], (1, 1), (1.0, 1.0)),
    ("Food", "Groceries", "Groceries", "Food", "expense", 720, ["BYWATER MARKET #0412", "Farmer Maggot's Farm Stand", "Overhill Greengrocer"], (7, 11), (0.85, 1.15)),
    ("Food", "Eating Out", "Eating Out", "Food", "expense", 160, ["GREEN DRAGON INN 8812", "Prancing Pony Takeaway", "Michel Delving Kitchen"], (3, 6), (0.7, 1.4)),
    ("Transportation", "Fuel", "Fuel", "Transportation", "expense", 140, ["Frogmorton Fuel", "Shire Fuel Stop"], (3, 5), (0.8, 1.2)),
    ("Transportation", "Car Maintenance", "Car Maintenance", "Transportation", "expense", 60, ["Gamgee & Sons Garage"], (0, 1), (1.0, 3.0)),
    ("Health", "Medicine", "Medicine", "Health", "expense", 55, ["Healing Hands Apothecary", "Michel Delving Chemist"], (1, 2), (0.5, 1.5)),
    ("Subscriptions", "Streaming", "Streaming", "Subscriptions", "expense", 32, ["Hobbiton Picture Stream", "Bywater Songbook"], (2, 2), (1.0, 1.0)),
    ("Household", "Household Supplies", "Household Supplies", "Household", "expense", 85, ["Michel Delving Emporium", "Tuckborough Timber", "Bywater Hardware"], (1, 3), (0.7, 1.3)),
    ("Personal", "Rosie Fun Money", "Rosie Fun Money", "Personal", "expense", 120, ["Westfarthing Mail Order", "Tea and Biscuits Cafe", "Bywater Books"], (2, 4), (0.7, 1.2)),
    ("Personal", "Sam Fun Money", "Sam Fun Money", "Personal", "expense", 120, ["Westfarthing Mail Order", "Green Dragon Inn", "Bywater Seeds & Bulbs"], (2, 4), (0.7, 1.2)),
    ("Fun", "Date Night", "Date Night", "Fun", "expense", 100, ["Green Dragon Inn", "Hobbiton Picture House"], (0, 2), (0.6, 1.3)),
    ("Debt", "Student Loan", "Student Loan", "Debt", "debt", 275, ["Lembas Loan Servicing"], (1, 1), (1.0, 1.0)),
    ("Other", "Venmo Pass-Through", "Venmo Pass-Through", "Other", "exclude", 0, ["Venmo"], (0, 2), (1.0, 1.0)),
    # yearly bills (#151), written without the random stream so every row above stays as it was: a premium saved for in its own
    # envelope, and a registration with none; the detector finds both, and the monthly bills above are not mistaken for one
    ("Insurance", "Smial Insurance", "Smial Insurance", "Insurance", "expense", 0, ["Brandybuck Mutual"], (0, 0), (1.0, 1.0)),
    ("Savings", "Smial Insurance Fund", "Smial Insurance Fund", "Savings", "expense", 80, ["Green Hills Credit Union"], (0, 0), (1.0, 1.0)),
    ("Transportation", "Cart Registration", "Cart Registration", "Transportation", "expense", 0, ["Shire Cart Office"], (0, 0), (1.0, 1.0)),
    # estimated tax (#153): Sam's garden contracts have no tax withheld; a quarter of them is planned into this envelope each month
    ("Savings", "Tax Set-Aside", "Tax Set-Aside", "Savings", "expense", 450, ["Green Hills Credit Union"], (0, 0), (1.0, 1.0)),
    # before and after (#159): a category that starts with the baby, written without the random stream like the yearly bills above,
    # so the comparison lists it as new since "Elanor is born", the event the household marked as its new normal
    ("Baby", "Baby Things", "Baby Things", "Baby", "expense", 0, ["Bywater Babywear", "Healing Hands Apothecary"], (0, 0), (1.0, 1.0)),
]
YEARLY = {"Smial Insurance": (2, 96000, 11), "Cart Registration": (3, 18600, 8)}   # item: (month, cents, day)
BABY = ("Baby Things", 15000, {"2026-02": (21240, 9), "2026-03": (16815, 14), "2026-04": (14180, 11), "2026-05": (15525, 16), "2026-06": (14960, 10)})   # item, planned cents, month: (cents, day)
DEBT_TYPES = {"Student Loan": "student"}   # the mapping's optional DebtType column (#141)
FUNDS = {"Car Maintenance"}   # the mapping's optional Fund column (#318): car repairs, set aside monthly and spent in lumps
FIXED_DAY = {"Rent": 1, "Internet": 6, "Renters Insurance": 9, "Car Insurance": 12, "Student Loan": 15, "Emergency Fund": 4, "Electric": 18, "Water": 21, "Charity": 5}
SEASON = {"Electric": {12: 1.35, 1: 1.45, 2: 1.35, 7: 1.15, 8: 1.15}}
PAIR_MONTHS = {"2025-05": 4000, "2025-11": 6000, "2026-02": 4500, "2026-05": 5000}   # cents moved Date Night -> Holiday
EXTRA = {("2025-12", "Holiday"): (["Hobbiton Toys", "Bywater Market", "Westfarthing Mail Order"], 38000), ("2025-12", "Charity"): (["Bywater Parish Alms"], 20000)}
PAY_START, PAY_EVERY = date(2025, 1, 3), 14
# money held for someone else (#107): money collected on Venmo for someone else, then paid out in the months after. Written
# without the random stream, so every other row stays as it was. The item is mapped exclude, so the charts never see it; mapped
# expense, the build's pass-through check finds 2025-09 and 2026-03 and no other month of the household's
# (tests/test_pass_through.py): the item is empty in a usual month, and each collection is well over a month of the household's
# usual income (about 5,900), the default pass_through_income_share of 1.0: the barn fund about 1.8 months of it, the reunion
# about 1.6.
PASS_THROUGH = {
    "2025-09": [(d, 90000, "the Cottons' barn fund, a gift") for d in (2, 3, 5, 6, 8, 9, 11, 12, 15, 16, 18, 19)],
    "2025-10": [(4, -1080000, "the Cottons' barn fund")],
    "2026-03": [(d, 120000, "Brandy Hall reunion, a share") for d in (2, 4, 6, 7, 9, 10, 13, 16)],
    "2026-04": [(8, -560000, "Brandy Hall reunion deposit")],
    "2026-05": [(14, -400000, "Brandy Hall reunion balance")],
}
RENT_UP = ("2025-10", 1525)
RAISE = ("2025-07", 1960)
NET_PAY = 1880

MAPPING_NOTES = {"Paycheck": "Rosie, paid every two weeks", "Contract Income": "Sam, garden contracts",
                 "Venmo Pass-Through": "money moved for friends, not part of the household budget"}
EVENTS = [("2025-03", "Sam takes on garden contracts", "job", "Sam"), ("2025-05", "Started budgeting by envelope", "other", None, False),
          ("2025-07", "Rosie promoted at Hobbiton Mill", "job", "Rosie"),
          ("2025-10", "Moved to a bigger hole, rent goes up", "move", None), ("2025-11", "Sam's knee mended at the healer", "health", "Sam"),
          ("2026-02", "Elanor is born", "family", None),
          ("2026-09", "Elanor starts at the Bywater nursery", "family", None)]
# (m, label, kind, person[, on_chart]); the last is still to come (#144, coming_up). The timeline (#140): the move and Sam's knee, a
# month apart, draw as one marker with a count; "Started budgeting by envelope" is switched off the chart and stays in the list.
NEW_NORMAL = {("2026-02", "Elanor is born")}   # #159: the household marked the birth as its new normal; nothing is ever marked for it
RULES = {
    "people": ["Rosie", "Sam"],
    "contract_income_items": ["Contract Income"], "tax_set_aside_items": ["Tax Set-Aside"],   # #153
    "tax_deadlines": [{"m": "2026-04", "label": "Q1 federal estimate"}, {"m": "2026-06", "label": "Q2 federal estimate"},
                      {"m": "2026-09", "label": "Q3 federal estimate"}, {"m": "2027-01", "label": "Q4 federal estimate"}],
    "income_by_person": {"Rosie": ["Paycheck"], "Sam": ["Contract Income"]},
    "payer_prefix_by_person": {"Rosie": ["Rosie "], "Sam": ["Sam "]},
    "employers": [{"match": "hobbiton mill", "name": "Hobbiton Mill"}],
    "merchant_rules": [["green dragon", "Green Dragon Inn"], ["bywater market", "Bywater Market"], ["shire power", "Shire Power & Light"]],
    "catchall_items": ["Emergency Fund", "Holiday", "Generosity"],
    "goal_savings_groups": ["Savings"],
}
GOALS = [
    {"key": "tax_set_aside_pct", "value": 0.25, "unit": "share of contract income", "label": "Estimated tax set aside",
     "note": "Ask at each month-close: the share of contract income set aside for estimated tax; it changes with income and tax law."},
    {"key": "gross_annual", "value": 78000, "unit": "usd", "label": "Gross salary, annual", "note": "Invented for the sample household."},
    {"key": "pay_frequency", "value": 26, "unit": "paychecks/yr", "label": "Pay frequency", "note": "26 = every two weeks; two or three months carry three paychecks."},
    {"key": "giving_floor", "value": 0.05, "unit": "share of gross", "label": "Giving floor", "note": "Never below this share of gross."},
    {"key": "giving_target", "value": 0.07, "unit": "share of gross", "label": "Giving target", "note": "Work toward this share of gross."},
    {"key": "joy_target", "value": 0.04, "unit": "share of gross", "label": "Savings target", "note": "Share of gross planned into the Savings group."},
    {"key": "housing_cap", "value": 0.35, "unit": "share of take-home", "label": "Housing cap", "note": "Housing and utilities over net paychecks."},
    {"key": "dti_cap", "value": 0.1, "unit": "share of gross", "label": "Debt-to-income cap", "note": "Debt payments over gross; the household's own line, not a lender's."},
    {"key": "housing_dti_cap", "value": 0.28, "unit": "share of gross", "label": "Housing debt-to-income cap", "note": "Rent, utilities and any mortgage over gross."},
    {"key": "emergency_months", "value": 6, "unit": "months", "label": "Emergency fund target", "note": "Months of outgo the emergency savings should cover."},
    {"key": "pretax_contribution:Rosie", "value": 0.1, "unit": "share of gross", "label": "Pre-tax saving, Rosie", "note": "Ask at each month-close: 401(k), 403(b), HSA and the like, taken from pay before it reaches the budget."},
    {"key": "investing_per_paycheck", "value": 150, "unit": "usd", "label": "Investing per paycheck", "note": "Deposited outside the budget app; not in the exports."},
    # planned purchases (#158): one saved for in an envelope, one in an account
    {"key": "purchase:a-trip-to-rivendell", "value": None, "unit": "usd", "label": "A trip to Rivendell", "note": "",
     "target_amount": 1200, "target_month": "2026-12", "funded_by": "Holiday", "funded_kind": "envelope", "since_month": "2026-01"},
    {"key": "purchase:a-new-cart", "value": None, "unit": "usd", "label": "A new cart", "note": "",
     "target_amount": 30000, "target_month": "2027-09", "funded_by": "Green Hills Savings", "funded_kind": "account", "since_month": "2026-06"},
]
# the yearly withholding check (#153): a refund over the note's threshold two tax years running, so the year in review shows the note
TAX_OUTCOMES = [{"year": "2023", "amount": 420.0, "note": ""}, {"year": "2024", "amount": 1310.0, "note": ""}, {"year": "2025", "amount": 1585.0, "note": ""}]
# accounts and month-end balances (#143): a backfilled year before the exports start, then every month-end but the last, which is left
# for the check-in to confirm. What a month keeps (its net) lands in checking and the brokerage account, so net worth's "what you did"
# (#146) shows up in the balances. The cart is valued quarterly, so the months between are carried. Their own random stream, so the exports
# above stay byte-for-byte as they were.
ACCOUNTS = [  # name, kind, type, person, debt_item, apr, emergency, in_net_worth
    ("Lembas Student Loan", "debt", "student", "Rosie", "Student Loan", "5.5%", "", "yes"),
    ("Green Hills Savings", "asset", "savings", "", "", "", "yes", "yes"),
    ("Bywater Checking", "asset", "cash", "", "", "", "no", "yes"),
    ("Hobbiton Mill Pension", "asset", "retirement", "Rosie", "", "", "no", "yes"),
    ("Pony and Cart", "asset", "vehicle", "Sam", "", "", "no", "yes"),
    ("Tuckborough Brokerage", "asset", "brokerage", "", "", "", "no", "yes"),
]
BALANCES_FROM = (2024, 7)
# decisions (#155): three months of them, made at the March, April and May check-ins. The app's verdicts are worked out from the
# months generated below with pipeline/decisions.py, as the app does; the household agreed with each, except June's, which waits for
# the June check-in.
DECISIONS = [  # made_in, text, kind, target, until, person
    ("2026-03", "Eating out under $150", "spend_cap", {"item": "Eating Out", "max": 150}, "2026-05", None),
    ("2026-04", "Put at least $300 in the emergency fund", "save", {"item": "Emergency Fund", "min": 300}, None, "Rosie"),
    ("2026-05", "An extra $50 on the student loan", "extra_payment", {"debt": "Lembas Student Loan", "item": "Student Loan", "extra": 50, "base": 275}, None, "Rosie"),
    ("2026-05", "Plan groceries at $750 for the baby", "plan_change", {"item": "Groceries", "planned": 750, "from": 720}, None, None),
]
# chart appearance (#132): a few names keep a colour of their own (palette slots, which follow the theme, and one fixed colour), and the
# Generosity envelope is hidden from the catch-all chart, so the first-run dashboard shows a "1 hidden · show" and the tests exercise it
APPEARANCE = [
    {"dimension": "category", "name": "Housing", "color": "series-1"},
    {"dimension": "category", "name": "Food", "color": "series-3"},
    {"dimension": "employer", "name": "Hobbiton Mill", "color": "#2f7f9a"},
    {"dimension": "person", "name": "Sam", "color": "series-7"},
    {"dimension": "event_kind", "name": "family", "color": "series-5"},
    {"dimension": "item", "name": "Generosity", "hidden": True},
]
HOUSEHOLD = {"name": "Sample Household", "title": "Sample Household Ledger", "currency": "USD", "locale": "en-US"}

# --years N (#167): the years before FIRST. Prices are lower by INFLATION a calendar year, Rosie's pay by RAISE_EACH_JULY at each July,
# the rent by RENEWAL at each October; the events below, counted in months before FIRST, are kept when they fall inside the catalogue,
# and each does to the exports what its comment says. None of it touches the months from FIRST on.
INFLATION, RAISE_EACH_JULY, RENEWAL = 1.025, 1.035, 1.03
EARLIER_EVENTS = [  # months before FIRST, label, kind, person
    (90, "Rosie and Sam marry", "family", None),                     # the wedding: Holiday and Charity spent on it
    (72, "Moved into the first hole", "move", None),                 # the rent before it is 85% of what follows
    (54, "Sam's knee first gives out", "health", "Sam"),             # three months: medicine up, contracts down
    (42, "Rosie made shift lead at Hobbiton Mill", "job", "Rosie"),  # 5% on top of that July's raise
    (40, "Bought the pony and cart", "purchase", "Sam"),             # no fuel, cart insurance or repairs before it; paid from savings
    (27, "Rosie's long winter cough", "health", "Rosie"),            # four months of medicine
    (14, "Sam's garden round grows", "job", "Sam"),                  # contract income before it is 80% of what follows
]
CART_ITEMS = ("Fuel", "Car Insurance", "Car Maintenance", "Cart Registration")
CART_PRICE = 1400000   # cents, from savings in the month it is bought


def money(c): return f"{'-' if c < 0 else ''}{abs(c) // 100}.{abs(c) % 100:02d}"
def split(rng, total, n):
    w = [rng.randint(40, 100) for _ in range(n)]; s = sum(w)
    parts = [total * x // s for x in w[:-1]]
    return parts + [total - sum(parts)]


def month_list():
    y, m = FIRST
    for _ in range(MONTHS):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def ym(i): return i // 12, i % 12 + 1   # a month index (y * 12 + m - 1) as (y, m)
def ix(y, m): return y * 12 + m - 1


def pay_dates(y, m):
    d, out = PAY_START, []
    if (y, m) < (d.year, d.month):   # --years: step back from the first payday in whole pay periods, so the dates line up with it
        d -= timedelta(days=PAY_EVERY * ((d - date(y, m, 1)).days // PAY_EVERY + 1))
    while d.year * 12 + d.month <= y * 12 + m:
        if (d.year, d.month) == (y, m): out.append(d)
        d += timedelta(days=PAY_EVERY)
    return out


def build_month(rng, y, m, era=None):
    """One month's transactions and plan. `era` (--years, a month before FIRST; see `era_of`) scales the plan and says which items
    the household did not have yet; without it the month is built exactly as the shipped files have it."""
    bm = f"{y}-{m:02d}"; last = 28
    txns, planned = [], {}   # txns: (day, group, item, type, merchant, cents, note)
    for g, item, canon, cat, flow, plan, merch, ntx, spread in ITEMS:
        base = plan * 100
        if era:
            if item in era["absent"]:
                planned[item] = 0
                continue
            if item != "Student Loan":   # the loan's payment is fixed; everything else cost less then
                base = round(plan * era["price"] * era["boost"].get(item, 1.0)) * 100
        if item in YEARLY:   # once a year, in its month
            mo, cents, day = YEARLY[item]
            if era: cents = round(cents * era["price"] / 100) * 100
            planned[item] = cents if m == mo else 0
            if m == mo: txns.append((day, g, item, "Expense", merch[0], -cents, "the yearly bill"))
            continue
        if item == BABY[0]:   # from the birth on: planned each month, spent on fixed days (#159)
            planned[item] = BABY[1] if bm in BABY[2] else 0
            if bm in BABY[2]: txns.append((BABY[2][bm][1], g, item, "Expense", merch[0], -BABY[2][bm][0], ""))
            continue
        if item in ("Smial Insurance Fund", "Tax Set-Aside"):   # envelopes saving for a bill or the tax: planned each month, nothing spent
            planned[item] = base
            continue
        if item == "Rosie Paycheck":
            days = pay_dates(y, m); net = (era["pay"] if era else RAISE[1] if bm >= RAISE[0] else NET_PAY) * 100
            planned[item] = net * len(days)
            for d in days: txns.append((d.day, g, item, "Income", merch[0], net, "three-paycheck month" if len(days) == 3 else ""))
            continue
        if item == "Rent" and bm >= RENT_UP[0]: base = RENT_UP[1] * 100
        if item == "Rent" and era: base = era["rent"] * 100
        planned[item] = base
        extra = era["extra"] if era else EXTRA
        if (bm, item) in extra:
            ms, tot = extra[(bm, item)]
            planned[item] = tot if item == "Holiday" else base + tot
            for part in split(rng, tot, len(ms)):
                txns.append((rng.randint(3, last), g, item, "Expense", ms[0] if len(ms) == 1 else rng.choice(ms), -part, "holiday"))
            if item == "Charity": txns.append((FIXED_DAY[item], g, item, "Expense", merch[0], -base, ""))
            continue
        n = rng.randint(*ntx)
        if n == 0: continue
        if flow == "exclude":
            amt = rng.randint(1500, 6000)
            txns.append((rng.randint(2, last), g, item, "Expense", merch[0], -amt, "dinner split"))
            txns.append((rng.randint(2, last), g, item, "Income", merch[0], amt, "paid back"))
            continue
        total = int(base * SEASON.get(item, {}).get(m, 1.0) * rng.uniform(*spread)) // 100 * 100 + rng.randint(0, 99) if spread != (1.0, 1.0) else base
        sign = 1 if flow == "income" else -1
        typ = "Income" if flow == "income" else "Expense"
        for k, part in enumerate(split(rng, total, n)):
            day = FIXED_DAY.get(item, rng.randint(1, last)) if n == 1 else rng.randint(1, last)
            txns.append((day, g, item, typ, merch[k % len(merch)] if item == "Streaming" else rng.choice(merch), sign * part, ""))
    for day, c, note in PASS_THROUGH.get(bm, []):
        txns.append((day, "Other", "Venmo Pass-Through", "Income" if c > 0 else "Expense", "Venmo", c, note))
    if bm in PAIR_MONTHS:   # "Fund Transfer" is one of the pipeline's built-in transfer merchants, so the pair is found; an item name alone is not (README, Transfers)
        c = PAIR_MONTHS[bm]
        txns.append((20, "Fun", "Date Night", "Expense", "Fund Transfer", -c, "covered the toy fund"))
        txns.append((20, "Savings", "Holiday", "Expense", "Fund Transfer", c, "covered the toy fund"))
    txns.sort(key=lambda t: (t[0], t[2], t[5]))
    return bm, txns, planned


def write_balances(out: Path, export_months: list[str], kept: dict[str, int], earlier: dict | None = None):
    """`earlier` (--years): where the month-ends start, what the accounts held then, and the month the cart was bought."""
    rng = random.Random(SEED * 143)
    with open(out / "accounts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["name", "kind", "type", "person", "debt_item", "apr", "escrow", "emergency", "in_net_worth", "active"])
        for name, kind, typ, person, item, apr, em, nw in ACCOUNTS: w.writerow([name, kind, typ, person, item, apr, "", em, nw, "yes"])
    y, m = earlier["from"] if earlier else BALANCES_FROM; ends = []
    while f"{y}-{m:02d}" < export_months[-1]:
        ends.append((y, m)); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    loan, saved, checking, pension, cart, broker = earlier["opening"] if earlier else (2100000, 300000, 240000, 1400000, 900000, 500000)   # cents
    bought = earlier["cart_bought"] if earlier else None
    rows = []
    for y, m in ends:
        bm = f"{y}-{m:02d}"
        loan = max(0, loan + loan * 55 // 12000 - 27500)     # 5.5% APR, $275 a month: what the suggestion works out, so it reads as confirmed
        saved += 30000 + (38000 if bm == "2025-12" else 0) - (60000 if bm == "2026-03" else 0)   # the monthly envelope; the baby's first spring
        if bm == bought: saved -= CART_PRICE; cart = CART_PRICE
        was = checking; checking = 180000 + rng.randint(0, 120000)
        pension = pension * (1000 + rng.randint(-12, 18)) // 1000 + 65000   # 10% of gross in, the market does the rest
        broker = broker * (1000 + rng.randint(-15, 20)) // 1000 + kept.get(bm, 0) - (checking - was)   # the month's net, less what stayed in checking
        rows += [("Lembas Student Loan", bm, loan), ("Green Hills Savings", bm, saved), ("Bywater Checking", bm, checking), ("Hobbiton Mill Pension", bm, pension),
                 ("Tuckborough Brokerage", bm, broker)]
        if m % 3 == 0 and (bought is None or bm >= bought):
            cart = cart * 97 // 100; rows.append(("Pony and Cart", bm, cart))
    with open(out / "balances.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["account", "month", "amount"])
        for a, bm, c in sorted(rows): w.writerow([a, bm, money(c)])


def write_decisions(out: Path, months_rows: dict[str, list]):
    import importlib.util
    spec = importlib.util.spec_from_file_location("decisions", Path(__file__).resolve().parents[2] / "pipeline" / "decisions.py")
    rules = importlib.util.module_from_spec(spec); spec.loader.exec_module(rules)
    last, items = max(months_rows), []
    for made, text, kind, target, until, person in DECISIONS:
        d = {"made_in": made, "text": text, "kind": kind, "target": target, "until": until, "person": person, "status": "open", "note": "", "checks": []}
        months = [m for m in rules.months_in_force(d, last) if m < last]   # the latest month waits for its check-in
        for m in months:
            v, x = rules.auto(kind, target, months_rows[m])
            d["checks"].append({"month": m, "verdict": v if v in rules.VERDICTS else "kept", "auto_verdict": v, "auto_figure": x})
        if months and months[-1] == rules.months_in_force(d, "9999-12")[-1]:
            d["status"] = d["checks"][-1]["verdict"]
        items.append(d)
    (out / "decisions.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def era_of(y: int, m: int) -> dict:
    """What a month before FIRST looks like (--years): its price level, Rosie's net pay and the rent in whole dollars, the items the
    household did not have yet, the events' boosts, and the December (or wedding) extras, all from the constants above."""
    first, i = ix(*FIRST), ix(y, m)
    at = {label: ym(first - back) for back, label, *_ in EARLIER_EVENTS}
    def before(label): return (y, m) < at[label]
    def within(label, n): return 0 <= i - ix(*at[label]) < n
    julys = sum(1 for Y in range(y, FIRST[0] + 1) if (y, m) < (Y, 7) <= FIRST)
    octobers = sum(1 for Y in range(y, FIRST[0] + 1) if (y, m) < (Y, 10) <= FIRST)
    price = INFLATION ** -(FIRST[0] - y)
    pay = NET_PAY * RAISE_EACH_JULY ** -julys / (1.05 if before("Rosie made shift lead at Hobbiton Mill") else 1)
    rent = 1450 * RENEWAL ** -octobers * (0.85 if before("Moved into the first hole") else 1)
    boost = {}
    if within("Sam's knee first gives out", 3): boost.update({"Medicine": 4.0, "Sam Contract Income": 0.4})
    elif before("Sam's garden round grows"): boost["Sam Contract Income"] = 0.8
    if within("Rosie's long winter cough", 4): boost["Medicine"] = 2.5
    bm, extra = f"{y}-{m:02d}", {}
    if m == 12:   # the December presents and gift, as in the shipped December
        extra = {(bm, "Holiday"): (EXTRA[("2025-12", "Holiday")][0], round(38000 * price / 100) * 100),
                 (bm, "Charity"): (EXTRA[("2025-12", "Charity")][0], round(20000 * price / 100) * 100)}
    if (y, m) == at["Rosie and Sam marry"]:
        extra = {(bm, "Holiday"): (["Green Dragon Inn", "Bywater Market", "Tuckborough Timber"], 240000),
                 (bm, "Charity"): (["Bywater Parish Alms"], 15000)}
    return {"price": price, "pay": round(pay / 10) * 10, "rent": round(rent / 5) * 5, "boost": boost, "extra": extra,
            "absent": set(CART_ITEMS) if before("Bought the pony and cart") else set()}


def earlier_years(years: int) -> tuple[list[tuple[int, int]], list[tuple], dict]:
    """--years: the months before FIRST that make `years` whole years with the shipped ones, the events among them, and where the
    month-ends start and what the accounts held then (the loan worked back from what the shipped files open with)."""
    total = 12 * years
    if total < MONTHS:
        raise SystemExit(f"--years must be at least {-(-MONTHS // 12)}: the shipped {MONTHS} months are the last of the catalogue")
    first = ix(*FIRST); start = first - (total - MONTHS)
    months = [ym(i) for i in range(start, first)]
    events = [(f"{y}-{m:02d}", label, kind, person) for back, label, kind, person in EARLIER_EVENTS
              for y, m in [ym(first - back)] if first - back >= start]
    back = ix(*BALANCES_FROM) - (start - 6)   # month-ends from half a year before the first export, as in the shipped files
    loan = 2100000
    for _ in range(back): loan = (loan + 27500) * 12000 // 12055   # the student loan, amortised backwards
    bought = next((m for m, label, *_ in events if label == "Bought the pony and cart"), None)
    opening = (loan, 150000 + (CART_PRICE if bought else 0), 240000, max(150000, 1400000 - 65000 * back),
               0 if bought else int(900000 / 0.97 ** (back // 3)), 500000)
    return months, events, {"from": ym(start - 6), "opening": opening, "cart_bought": bought}


def main(out: Path, years: int | None = None):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    early, early_events, earlier = earlier_years(years) if years else ([], [], None)
    months = early + list(month_list())
    flow_of, kept, months_rows = {item: flow for g, item, canon, cat, flow, *_ in ITEMS}, {}, {}
    early_rng = random.Random(SEED * 167)   # the years before FIRST draw from a stream of their own, so FIRST on is as shipped
    for y, m in months:
        bm, txns, planned = build_month(early_rng, y, m, era_of(y, m)) if (y, m) < FIRST else build_month(rng, y, m)
        kept[bm] = sum(c for d, g, item, typ, merch, c, note in txns if flow_of[item] != "exclude")   # the month's net, in cents
        neutral = (y, m) == months[-1]
        tname, bname = (f"{y}-{m:02d}-transactions.csv", f"{y}-{m:02d}-budget.csv") if neutral else \
                       (f"{HEX}-{m:02d}-{y}-EveryDollar-Transactions.csv", f"{HEX}-{m:02d}-{y}-EveryDollar-BudgetItems.csv")
        with open(out / tname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["Group", "Item", "Type", "Date", "Merchant", "Account", "Amount", "Note"])
            for d, g, item, typ, merch, c, note in txns:
                w.writerow([g, item, typ, f"{y}-{m:02d}-{d:02d}" if neutral else f"{m:02d}/{d:02d}/{y}", merch, ACCOUNT, money(c), note])
        spent = {}
        for d, g, item, typ, merch, c, note in txns: spent[item] = spent.get(item, 0) + c
        months_rows[f"{y}-{m:02d}"] = [{"canonical": canon, "category": cat, "planned": planned.get(item, 0) / 100,
                                        "actual": (spent.get(item, 0) if flow == "income" else -spent.get(item, 0)) / 100}
                                       for g, item, canon, cat, flow, *_ in ITEMS]
        with open(out / bname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["Group", "Item", "Planned", "Spent", "Remaining"])
            for g, item, canon, cat, flow, *_ in ITEMS:
                p, s = planned.get(item, 0), spent.get(item, 0)
                w.writerow([g, item, money(p), money(s), money(p - s if flow == "income" else p + s)])
    with open(out / "item_mapping.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["Item", "CanonicalItem", "Category", "Flow", "Note", "DebtType", "Fund"])
        for g, item, canon, cat, flow, *_ in ITEMS: w.writerow([item, canon, cat, flow, MAPPING_NOTES.get(canon, ""), DEBT_TYPES.get(canon, ""), "yes" if canon in FUNDS else ""])
    write_balances(out, [f"{y}-{m:02d}" for y, m in months], kept, earlier)
    write_decisions(out, months_rows)
    for name, obj in [("tax_outcomes.json", TAX_OUTCOMES), ("goals.json", GOALS), ("events.json", [{"m": e[0], "label": e[1], "kind": e[2], **({"person": e[3]} if e[3] else {}), **({"on_chart": False} if len(e) > 4 and not e[4] else {}), **({"new_normal": True} if (e[0], e[1]) in NEW_NORMAL else {})} for e in early_events + EVENTS]), ("rules.json", RULES), ("household.json", HOUSEHOLD), ("appearance.json", APPEARANCE)]:
        (out / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Write the synthetic sample household's exports and seed files.")
    here = Path(__file__).resolve().parent
    ap.add_argument("out", nargs="?", type=Path, help="output directory (default: beside this script; required with --years)")
    ap.add_argument("--years", type=int, help="whole years of exports, ending where the shipped ones end (#167); at least 2")
    a = ap.parse_args()
    if a.years is not None and (a.out is None or a.out.resolve() == here):   # the shipped files are written only without --years
        ap.error("--years needs an output directory of its own")
    main(a.out or here, a.years)
