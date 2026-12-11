#!/usr/bin/env python3 -I
"""Build the canonical ledger from the staged monthly exports (the internal format, or EveryDollar's; pipeline/filenames.py) + item_mapping.csv + cpi_u.csv."""
import csv, os, re, json, collections, statistics
from decimal import Decimal as D
import sys as _sys; _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # filenames.py sits beside this script
import filenames   # noqa: E402

def norm(x): return re.sub(r"\s+"," ",(x or "").replace(" "," ")).strip()

# ---- reference tables ----
mapping = {norm(r["Item"]): r for r in csv.DictReader(open("item_mapping.csv", newline=""))}
cpi = {r["month"]: float(r["cpi"]) for r in csv.DictReader(open("cpi_u.csv"))}
# ---- rules (configurable; rules.json in the working dir overrides these defaults) ----
RULES = {
  "cpi_base_month": None,              # default: latest month in cpi_u.csv
  "people": [],                        # earners/payers, e.g. ["A", "B"]
  "income_by_person": {},              # person -> list of CanonicalItem names that are their income
  "payer_prefix_by_person": {},        # person -> item-name prefixes that mark their personal spending
  "payer_items_by_person": {},         # person -> explicit item names
  "employers": [],                     # [{"match": regex on merchant, "name": "Employer"}]
  "employer_before": None,             # {"month": "YYYY-MM", "name": "..."}: paychecks before this month with no merchant
  "debt_plug_until": None,             # "YYYY-MM": debt "Interest" rows up to here are balancing plugs, not payments
  "transfer_item_words": None,         # item-name words that mark a transfer ("Transfer to <word>"; regex), or None for the defaults
  "transfer_merchants": None,          # regex of whole merchant names that are envelope moves (e.g. "office redistribution"), tried with the defaults
  "item_name_suffixes": None,          # regexes for the suffixes an envelope's name gains between years (" 2", " Fund", " Goal"); None = those. Settings hints and the mapping draft only
  "transfer_item_names": None,         # regex of whole item names that are fund moves ("Fund Transfer"), drafted as Flow transfer; None = the built-in list. Mapping draft only
  "verify_transfer_prefixes": [],      # CanonicalItem prefixes whose "verify" rows are moves between envelopes, not spending
  "catchall_items": [],                # CanonicalItem names that act as catch-alls (the Where it went tab charts them)
  "paycheck_min": 500,                 # a paycheck row (paycheck_items) above this many dollars counts as one deposit; smaller ones are deductions
  "goal_giving_categories": ["Giving"],              # categories whose spend is giving, for the Goals tab
  "goal_housing_categories": ["Housing", "Utilities"],  # categories counted against the housing cap
  "goal_savings_groups": [],           # budget groups whose planned amounts count toward the savings target
  # ---- roles: names the pipeline and the page act on (issue #162); the only place these defaults live outside the schema ----
  "paycheck_items": ["Paycheck"],      # CanonicalItems that are paychecks: employers, deposits (paycheck_min), the Employer chart, the review's count
  "recurring_categories": ["Subscriptions", "Utilities", "Insurance"],   # categories whose expense rows the Recurring tab lists
  "plan_keep_categories": ["Housing", "Debt", "Insurance"],              # categories whose suggested plan stays the current plan (Last month tab)
  "income_groups": ["Income"],         # budget groups that hold income: no carry-forward-into-a-fund there; source profiles and the draft default to them
  "debt_groups": ["Debt"],             # budget groups that hold debt payments: the debt-plug rule and the off-budget outflow count
  "assumed_growth_pct": None,          # the look ahead (#148): a yearly % applied to asset balances only, labelled wherever used; none by default
  "year_start_month": 1,               # the household's year starts in this month: the check-in's quarter and year modes (#164); not read by the scripts
  "contract_income_items": [],        # CanonicalItems of income with no tax withheld: estimated tax is set aside from them (#153)
  "tax_set_aside_items": [],          # the envelopes (CanonicalItems) or accounts that tax is set aside in (#153)
  "tax_deadlines": [],
  "withholding_note_at": 1000,         # a refund or a bill this large two tax years running: "consider adjusting withholding" (#153)                # [{"m": "YYYY-MM", "label": "Q3 federal estimate"}]: the household keeps them current (#153)
  "yearly_bill_tolerance": 1,         # a yearly bill is paid within this many months of the same month each year (#151)
  "yearly_bill_min_years": 2,         # ... in at least this many of the last three budget years (#151)
  "decision_partly_over": 0.10,        # a spend cap missed by up to this share counts as "partly" kept (#155)
  "decision_partly_share": 0.5,        # a save or an extra payment that reaches this share of its aim counts as "partly" kept (#155)
  "trend_window_months": 15,           # the item trend (#318): each item's average is over this many budget months (a new normal cuts it)
  "trend_flag_share": 0.25,            # ... and an item is worth a look when last month is this share of its average away from it
  "trend_flag_min": 25,                # ... and at least this many dollars away
  "debt_paid_off_months": 3,           # a debt with no payment in this many months is folded under "Paid off" on the Debts tab (#141)
  "loan_categories": ["Family Loan"],  # categories of loans between family: their inflows and repayments are counted on the Method tab
  "offbudget_since": None,             # "YYYY-MM": count unpaired off-budget outflows from here (exclusions table)
  # ---- money held for someone else (#107): a month's net inflow on an expense or debt item that is usually quiet, more than
  # pass_through_multiple times its usual month and more than a floor: pass_through_income_share of the household's usual monthly
  # income, and never under pass_through_floor dollars; the item's usual month must also be at most pass_through_quiet_share of
  # that income. The pass_through_window budget months after it are shown as evidence, never a condition. Empty (null) in rules.json
  # turns the check off (the window: the evidence; the quiet share: only that part), unlike the other rules, where null keeps the
  # default ----
  "pass_through_multiple": 5,
  "pass_through_income_share": 1.0,      # more than a month of the household's usual income; lower it to catch smaller sums (a group gift)
  "pass_through_floor": 250,
  "pass_through_quiet_share": 0.01,
  "pass_through_window": 3,
  "merchant_rules": [                  # [regex, display name]; household extras go in rules.json and are tried first
    [r"^(amzn|amazon)", "Amazon"], [r"^wal-?mart|^wm supercenter", "Walmart"], [r"^sams ?club\b", "Sam's Club"], [r"^costco\b", "Costco"],
    [r"^target\b", "Target"], [r"home depot", "Home Depot"], [r"walgreens", "Walgreens"], [r"^cvs\b", "CVS"], [r"starbucks", "Starbucks"],
    [r"chipotle", "Chipotle"], [r"chick.?fil", "Chick-fil-A"], [r"taco bell", "Taco Bell"], [r"wholefds|whole foods", "Whole Foods"],
    [r"spotify", "Spotify"], [r"netflix", "Netflix"], [r"\bhulu\b", "Hulu"], [r"microsoft|\bxbox\b", "Microsoft"], [r"\bvenmo\b", "Venmo"],
    [r"\bzelle\b|\bquickpay\b", "Zelle"], [r"^shell\b", "Shell"], [r"chevron", "Chevron"], [r"\birs\b|\bus treas", "IRS"], [r"turbotax|\bintuit\b", "TurboTax"],
  ],
}
_r = {}
if os.path.exists("rules.json"):
    _r = json.load(open("rules.json"))
    if _r.get("merchant_rules"): _r["merchant_rules"] = list(_r["merchant_rules"]) + RULES["merchant_rules"]
    RULES.update({k: v for k, v in _r.items() if v is not None})
for _k in ("pass_through_multiple", "pass_through_income_share", "pass_through_floor", "pass_through_quiet_share", "pass_through_window"):   # #107: here an empty value means off, not the default
    if _k in _r and _r[_k] in (None, ""): RULES[_k] = None
CPI_BASE_MONTH = RULES["cpi_base_month"] or max(cpi); CPI_BASE = cpi[CPI_BASE_MONTH]
PAYCHECK_ITEMS, INCOME_GROUPS, DEBT_GROUPS = set(RULES["paycheck_items"]), set(RULES["income_groups"]), set(RULES["debt_groups"])

def employer(bm, merchant):
    m = merchant.lower()
    for e in RULES["employers"]:
        if re.search(e["match"], m): return e["name"]
    eb = RULES.get("employer_before")
    if eb and bm <= eb["month"]: return eb["name"]
    return ""

ITEM_WORDS = RULES.get("transfer_item_words") or r"savings|checking|emergency(?: fund)?|sinking fund|slush|fund|budget"
TRANSFER_RX = re.compile(
    r"^(transfer|rebalance|fund rebalance|fund transfer|redistribution|"
    + (r"(?:" + RULES["transfer_merchants"] + r")|" if RULES.get("transfer_merchants") else "")
    + r"transfer(?:ring)? (?:to|from) (?:" + ITEM_WORDS + r")\b.*)$", re.I)

def is_transfer_merchant(m):
    m = norm(m).lower()
    return bool(TRANSFER_RX.match(m))

# US state, DC and territory codes, less the ones that are also words at the end of a business name (Co, In, Or, Me, Hi, Ok,
# De, La, Pa, Ma, Id, Oh): stripping "Pizza Co" to "Pizza" is worse than leaving "Denver Co" unstripped. merchant_rules can tidy those.
STATES = ("al|ak|az|ar|ca|ct|dc|fl|ga|il|ia|ks|ky|md|mi|mn|ms|mo|mt|ne|nv|nh|nj|nm|ny|nc|nd|"
          "ri|sc|sd|tn|tx|ut|vt|va|wa|wv|wi|wy|pr|gu|vi")

def merchant_norm(m):
    s = norm(m)
    s = re.sub(r"^(paypal|pp\*?|tst\*?|sq\*?|sp\s{1,2})\s*", "", s, flags=re.I)
    s = re.sub(r"\b(direct dep|dir dep|payroll|web pmts|autopay|debit card purchase|purchase)\b.*$", "", s, flags=re.I)
    s = re.sub(r"[#*].*$", "", s)
    s = re.sub(r"\b[a-z]*\d+[a-z0-9]*\b", "", s, flags=re.I)         # store codes / confirmation numbers
    s = re.sub(r"\b(" + STATES + r")\b$", "", s.strip(), flags=re.I)  # trailing state or territory code
    s = re.sub(r"\s+", " ", s).strip(" -.,")
    for pat, name in RULES["merchant_rules"]:
        if re.search(pat, s, flags=re.I): return name
    return s.title() if s else ""

# ---- load ----
rows = []
for bm, fn in filenames.exports("txns", "transactions"):
    with open(os.path.join("txns", fn), newline="", encoding="utf-8-sig") as f:
        for i, r in enumerate(csv.DictReader(f)):
            rows.append({"BudgetMonth": bm, "SourceFile": fn, "SourceRow": i+2,
                         "Group": norm(r["Group"]), "Item": norm(r["Item"]), "Type": r["Type"],
                         "Date": r["Date"], "Merchant": norm(r["Merchant"]), "Amount": D(r["Amount"]), "Note": r.get("Note","")})

excluded = collections.Counter(); excluded_amt = collections.defaultdict(float)
out = []
for r in rows:
    mp = mapping.get(r["Item"])
    if mp is None: raise SystemExit(f"unmapped item: {r['Item']!r}")
    flow = mp["Flow"]
    if flow == "exclude": excluded[r["Item"]] += 1; excluded_amt[r["Item"]] += abs(float(r["Amount"])); continue
    yy, mm, dd = filenames.iso_date(r["Date"])
    cal = f"{yy}-{mm}"
    amt = float(r["Amount"])
    is_plug = (flow == "plug") or (r["Group"] in DEBT_GROUPS and flow == "debt" and amt > 0 and r["BudgetMonth"] <= (RULES["debt_plug_until"] or "0000-00"))
    # merchant == item name only counts as a transfer when it is an inflow (carry-forward/rebalance into a fund);
    # 2018 hand-typed outflows ("Rent"/"Rent", "Spotify"/"Spotify") are real bills.
    is_transfer = (flow == "transfer") or is_transfer_merchant(r["Merchant"]) or \
                  (norm(r["Merchant"]).lower() == r["Item"].lower() and amt > 0 and r["Group"] not in INCOME_GROUPS)
    ci = mp["CanonicalItem"]
    if flow == "verify" and RULES["verify_transfer_prefixes"] and ci.startswith(tuple(RULES["verify_transfer_prefixes"])):
        flow, is_transfer = "transfer", True; ci = "Transfer"
    earner = ""
    if flow == "income":
        earner = next((p for p, items in RULES["income_by_person"].items() if ci in items), "Household")
    payer = ""
    if flow in ("expense","debt"):
        payer = next((p for p, pre in RULES["payer_prefix_by_person"].items() if ci.startswith(tuple(pre))), None) \
             or next((p for p, items in RULES["payer_items_by_person"].items() if ci in items), None) or "Household"
    emp = employer(r["BudgetMonth"], r["Merchant"]) if ci in PAYCHECK_ITEMS else ""
    c = cpi.get(cal) or cpi.get(r["BudgetMonth"]) or CPI_BASE
    out.append({
        "BudgetMonth": r["BudgetMonth"], "CalendarMonth": cal, "Date": f"{yy}-{mm}-{dd}",
        "Group": r["Group"], "Item": r["Item"], "Type": r["Type"],
        "CanonicalItem": ci, "Category": mp["Category"], "Flow": flow,
        "Merchant": r["Merchant"], "MerchantNorm": merchant_norm(r["Merchant"]),
        "Amount": f"{amt:.2f}", "AmountReal": f"{amt * CPI_BASE / c:.2f}",
        "Earner": earner, "Payer": payer, "Employer": emp,
        "IsTransfer": int(is_transfer), "IsPlug": int(is_plug), "InTotals": int(not (is_transfer or is_plug or flow in ("verify",))),
        "HasNote": int(bool(r["Note"].strip())), "Note": r["Note"].replace("\n"," / "),
        "SourceFile": r["SourceFile"], "SourceRow": r["SourceRow"],
    })

# ---- pair transfers (same budget month, |amount| equal, opposite sign, different item, both flagged or one flagged) ----
by = collections.defaultdict(list)
for i, o in enumerate(out):
    if o["IsTransfer"]: by[(o["BudgetMonth"], abs(float(o["Amount"])))].append(i)
pair_id = 0
for k, idxs in by.items():
    pos = [i for i in idxs if float(out[i]["Amount"]) > 0]; neg = [i for i in idxs if float(out[i]["Amount"]) < 0]
    for a, b in zip(pos, neg):
        pair_id += 1; out[a]["TransferPair"] = out[b]["TransferPair"] = pair_id
for o in out: o.setdefault("TransferPair", "")

cols = ["BudgetMonth","CalendarMonth","Date","Group","Item","Type","CanonicalItem","Category","Flow","Merchant","MerchantNorm",
        "Amount","AmountReal","Earner","Payer","Employer","IsTransfer","IsPlug","TransferPair","InTotals","HasNote","Note","SourceFile","SourceRow"]
with open("ledger.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)

# ---- money held for someone else (#107) ----
# A household that collects money for someone else (donations for a relative, a group gift, a bill friends pay back) into an expense
# envelope sees one month of large negative spend, then inflated spending in the months it is paid out, or none at all when it is
# handed over by a transfer, which the ledger leaves out. Flow exclude on the item fixes the charts (its rows stay in the exports and
# in reconciliation, and leave the ledger above); this finding points at where it is needed.
# Per (budget month, canonical item) over expense and debt rows that are real money (not transfers or plugs, and not in a
# loan_categories category: a loan from family comes in and is paid back by design, and the Method tab counts it), both must hold:
#   1. the item is usually quiet: the month's net inflow is more than pass_through_multiple times the item's usual month, the median
#      absolute monthly net over the trailing 12 budget months (a month with no rows counts as 0; months before the first export
#      are not counted, and the first export month, with none before it, is not judged), and that usual month is at
#      most pass_through_quiet_share times the household's usual monthly income (null leaves only the multiple; 0, or a household
#      with no counted income, leaves only items that are usually empty);
#   2. the inflow is large for this household: more than pass_through_income_share times its usual monthly income (the median, over
#      the same months, of income as the ledger counts it: Flow income, not transfers or plugs), and more than pass_through_floor.
# Money held for someone else in practice goes through an envelope kept for it, normally empty. A refund on an item whose usual
# month is over the quiet share (a returned appliance on Household Supplies, a large refund on Eating Out) stays out by it; one
# over the income share on an item that is usually empty (a yearly bill refunded) or small beside the income (a subscription
# envelope) is listed.
# The known trade-off: money held for someone else that passes through an envelope the household also uses regularly (gift
# money in a Gifts envelope) is missed. The sinking-fund kind of inflow (a one-off deposit into a fund or project envelope that
# is usually empty, up to about half a month's income on a real back catalogue) stays out because it is under a month of the
# household's income, the default share; so does a smaller sum held for someone else (a group gift), unless the share is lowered.
# What went back out is evidence, shown with the finding and never a condition: the item's outflows in the pass_through_window budget
# months after, counting in each only what is above the usual month. Money handed over by a transfer never shows there.
# Items already excluded never reach here.
# Grouped by canonical item so that a renamed envelope ("Gifts 2") keeps its history; the finding names the raw items, where Flow is set.
def add_months(m, n):
    k = int(m[:4]) * 12 + int(m[5:7]) - 1 + n
    return f"{k // 12}-{k % 12 + 1:02d}"

def pass_through(out, first_month, multiple, income_share, floor, window, loan_categories=(), quiet_share=None):
    if multiple is None or income_share is None or floor is None: return []
    multiple, income_share, floor = float(multiple), float(income_share), float(floor)
    quiet_share = None if quiet_share is None else float(quiet_share)
    window, loans = None if window is None else int(window), set(loan_categories or ())
    net, spent, raw, income = collections.defaultdict(float), collections.defaultdict(float), collections.defaultdict(set), collections.defaultdict(float)
    for o in out:
        if o["IsTransfer"] or o["IsPlug"]: continue
        if o["Flow"] == "income": income[o["BudgetMonth"]] += float(o["Amount"]); continue
        if o["Flow"] not in ("expense", "debt") or o["Category"] in loans: continue
        k, a = (o["BudgetMonth"], o["CanonicalItem"]), float(o["Amount"])
        net[k] += a; raw[k].add(o["Item"])
        if a < 0: spent[k] -= a
    last_month = max((m for m, _ in net), default=first_month)
    hits = []
    for (m, ci), inflow in sorted(net.items()):
        if inflow <= floor: continue
        months = [add_months(m, -i) for i in range(1, 13) if add_months(m, -i) >= first_month]
        if not months: continue   # the first export month: no usual month, no usual income to judge it by
        usual = statistics.median(abs(net.get((b, ci), 0.0)) for b in months)
        usual_income = statistics.median(income.get(b, 0.0) for b in months)
        bar = max(floor, income_share * usual_income)
        quiet = None if quiet_share is None else quiet_share * usual_income
        if inflow > multiple * usual and inflow > bar and (quiet is None or usual <= quiet):
            h = {"m": m, "item": ci, "items": sorted(raw[(m, ci)]), "inflow": round(inflow, 2), "median": round(usual, 2),
                 "quiet": None if quiet is None else round(quiet, 2), "floor": round(bar, 2), "income": round(usual_income, 2),
                 "later_outflows": None, "window": window, "months_after": 0}
            if window:
                after = [add_months(m, i) for i in range(1, window + 1) if add_months(m, i) <= last_month]
                h["later_outflows"] = round(sum(max(0.0, spent.get((a, ci), 0.0) - usual) for a in after), 2)
                h["months_after"] = len(after)
            hits.append(h)
    return hits

_pt = pass_through(out, min((r["BudgetMonth"] for r in rows), default="0000-01"), RULES["pass_through_multiple"],
                   RULES["pass_through_income_share"], RULES["pass_through_floor"], RULES["pass_through_window"], RULES["loan_categories"],
                   RULES["pass_through_quiet_share"])
json.dump(_pt, open("pass_through.json", "w"))   # read back by run_pipeline into the build's findings, beside UNMAPPED and reconciliation
print(f"pass-through findings: {len(_pt)}")   # worded once, by run_pipeline.describe_pass_through, in the build log and the CLI

json.dump(dict(excluded), open("excluded.json", "w"))
json.dump({k: round(v, 2) for k, v in excluded_amt.items()}, open("excluded_amounts.json", "w"))   # gross dollars moved per excluded item (pass-through money nets to about zero)
print(f"rows in: {len(rows)}  excluded: {dict(excluded)}  rows out: {len(out)}")
print(f"transfers: {sum(o['IsTransfer'] for o in out)}  paired: {sum(1 for o in out if o['TransferPair'])}  plugs: {sum(o['IsPlug'] for o in out)}")
print(f"in totals: {sum(o['InTotals'] for o in out)}  CPI base {CPI_BASE_MONTH}={CPI_BASE}")
flows = collections.Counter(o["Flow"] for o in out); print("flows:", dict(flows))
