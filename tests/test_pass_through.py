"""Money held for someone else (#107): a month where an expense or debt item that is usually quiet (its usual month small beside
the item's inflow and beside the household's income) takes in a sum that is large for the household (over a share of its usual
monthly income) is a finding, beside UNMAPPED and reconciliation; what went back out
through the item after is shown as evidence, never a condition. Runs build_ledger.py standalone on the sample household (whose
Venmo Pass-Through is mapped exclude, so the test maps it expense, as a household that has not set exclude yet would have it) and on
a synthetic household that reproduces what a real back catalogue showed, then end to end through the build log and Close a month."""
from __future__ import annotations
import csv, json, os, re, shutil, socket, subprocess, sys, time, urllib.request
from pathlib import Path

import psycopg
import pytest

from conftest import GOLDEN, ROOT, SAMPLE
from pipeline import import_exports
from pipeline.run_pipeline import describe_pass_through

HELD = [("2025-09", "Venmo Pass-Through"), ("2026-03", "Venmo Pass-Through")]   # generate.py's PASS_THROUGH: collected, then paid out


def run_build(wd: Path) -> list[dict]:
    p = subprocess.run([sys.executable, "-I", str(ROOT / "pipeline" / "build_ledger.py")], cwd=wd, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    return json.loads((wd / "pass_through.json").read_text())


def build(wd: Path, rules: dict | None = None, venmo: str = "expense", extra: dict[str, list[list[str]]] | None = None) -> list[dict]:
    """build_ledger.py on the sample household in a folder of CSVs; extra: export file name -> rows appended to it."""
    (wd / "txns").mkdir(parents=True); (wd / "summaries").mkdir()
    for f in SAMPLE.glob("*.csv"):
        if "ransactions" in f.name: shutil.copy(f, wd / "txns" / f.name)
        elif "udget" in f.name: shutil.copy(f, wd / "summaries" / f.name)
    shutil.copy(GOLDEN / "cpi_u.csv", wd / "cpi_u.csv")
    (wd / "rules.json").write_text(json.dumps({**json.loads((SAMPLE / "rules.json").read_text()), **(rules or {})}))
    mapping = list(csv.DictReader(open(SAMPLE / "item_mapping.csv", newline="")))
    with open(wd / "item_mapping.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mapping[0])); w.writeheader()
        w.writerows([dict(r, Flow=venmo) if r["Item"] == "Venmo Pass-Through" else r for r in mapping])
    for name, rows in (extra or {}).items():
        with open(wd / "txns" / name, "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    return run_build(wd)


def hits(found: list[dict]) -> list[tuple[str, str]]:
    return [(h["m"], h["item"]) for h in found]


def test_sample_households_pass_through_months_are_flagged(tmp_path):
    found = build(tmp_path)
    assert hits(found) == HELD
    sep, mar = found
    assert sep["items"] == ["Venmo Pass-Through"] and sep["inflow"] == 10800 and mar["inflow"] == 9600 and sep["median"] == 0
    assert sep["window"] == 3
    # the floor is a month of the household's usual monthly income over the 12 months before (pass_through_income_share 1.0),
    # and each collection is well over it: the barn fund about 1.8 months of it, the reunion about 1.6
    assert sep["floor"] == sep["income"] and mar["floor"] == mar["income"] and 5000 < mar["floor"] < sep["floor"] < 7000
    assert 1.75 < sep["inflow"] / sep["floor"] < 1.9 and 1.55 < mar["inflow"] / mar["floor"] < 1.7
    # usually quiet: its usual month is under a hundredth of that income (pass_through_quiet_share 0.01)
    assert sep["quiet"] == round(sep["income"] * 0.01, 2) and sep["median"] < sep["quiet"]
    # evidence, not a condition: the barn fund paid over, plus the dinner splits of the months after
    assert sep["later_outflows"] >= 10800 and mar["later_outflows"] >= 9600 and sep["months_after"] == 3


def test_an_item_already_excluded_is_not_flagged_and_nothing_else_in_the_sample_is(tmp_path):
    assert build(tmp_path, venmo="exclude") == []


JUNE, JULY, AUGUST = ("5ca1ab1e-06-2025-EveryDollar-Transactions.csv", "5ca1ab1e-07-2025-EveryDollar-Transactions.csv",
                      "5ca1ab1e-08-2025-EveryDollar-Transactions.csv")


# A household that wants smaller sums listed (a group gift) lowers the income share to a tenth of a month's income; the refund
# tests below use it, so that what they show is the item's usual month and the quiet share, not the income floor.
LOW = {"pass_through_income_share": 0.1}


def eating_out(day: str, amount: str) -> list[str]:
    return ["Food", "Eating Out", "Income" if amount[0] != "-" else "Expense", day, "Michel Delving Kitchen", "Bywater Checking", amount, ""]


def test_a_refund_on_an_item_spent_every_month_is_not_flagged(tmp_path):
    """Eating Out is spent every month (median about 140): a refund there nets about 500, over the dollar floor but under five usual
    months, so its usual month is what keeps it out, whatever the income floor; at twice usual, with the quiet share off, it would
    be listed."""
    extra = {JUNE: [eating_out("06/16/2025", "650.00")]}
    assert hits(build(tmp_path / "default", venmo="exclude", extra=extra)) == []
    assert hits(build(tmp_path / "no-income-floor", {"pass_through_income_share": 0, "pass_through_quiet_share": None},
                      venmo="exclude", extra=extra)) == []
    assert hits(build(tmp_path / "m2", {"pass_through_income_share": 0, "pass_through_multiple": 2, "pass_through_quiet_share": None},
                      venmo="exclude", extra=extra)) == [("2025-06", "Eating Out")]


SUPPLIES = ["Household", "Household Supplies", "Income", "06/16/2025", "Bywater Hardware", "Bywater Checking", "1200.00", ""]


def test_a_large_refund_on_an_item_spent_every_month_is_not_flagged(tmp_path):
    """A 1,200 refund on Eating Out (usual month about 140) or on Household Supplies (about 93) is more than five usual months and
    over the floor of a household that lowered the income share to a tenth (about 590), but neither item is usually quiet: its
    usual month is over a hundredth of the household's usual monthly income (about 59), so neither is listed; with the default
    share (a month's income) they are under the floor as well."""
    for rules in (LOW, None):
        assert build(tmp_path / f"eat{bool(rules)}", rules, venmo="exclude", extra={JUNE: [eating_out("06/16/2025", "1200.00")]}) == []
        assert build(tmp_path / f"sup{bool(rules)}", rules, venmo="exclude", extra={JUNE: [SUPPLIES]}) == []


def test_with_the_quiet_share_off_a_large_refund_on_an_item_spent_every_month_is_flagged(tmp_path):
    """pass_through_quiet_share null leaves only the multiple, as before it: both refunds are listed again (with the income share
    lowered to a tenth: under the default, a month's income, both are under the floor)."""
    off = {**LOW, "pass_through_quiet_share": None}
    found = build(tmp_path / "eat", off, venmo="exclude", extra={JUNE: [eating_out("06/16/2025", "1200.00")]})
    assert hits(found) == [("2025-06", "Eating Out")] and 5 * found[0]["median"] < found[0]["inflow"] < 10 * found[0]["median"]
    assert found[0]["quiet"] is None
    assert hits(build(tmp_path / "sup", off, venmo="exclude", extra={JUNE: [SUPPLIES]})) == [("2025-06", "Household Supplies")]
    # with the default quiet share each usual month is over the quiet limit, which is what keeps them out
    assert hits(build(tmp_path / "pad", {**LOW, "pass_through_quiet_share": 0.05}, venmo="exclude",
                      extra={JUNE: [eating_out("06/16/2025", "1200.00")]})) == [("2025-06", "Eating Out")]


REFUND = ["Vehicle", "Cart Registration", "Income", "06/16/2025", "Hobbiton Cart Office", "Bywater Checking", "1200.00", "refund"]


def test_a_large_refund_on_an_item_that_is_usually_empty_is_flagged(tmp_path):
    """A refund on an item usually empty (README): Cart Registration is paid once a year, so its usual month is 0, and a refund over the household's
    floor looks like money held for someone else. Nothing went back out through it, and the finding says so. A refund this size
    (1,200) is over the floor of a household that lowered the income share to a tenth, not over the default (a month's income)."""
    assert build(tmp_path / "default", venmo="exclude", extra={JUNE: [REFUND]}) == []
    found = build(tmp_path / "low", LOW, venmo="exclude", extra={JUNE: [REFUND]})
    assert hits(found) == [("2025-06", "Cart Registration")] and found[0]["median"] == 0 and found[0]["later_outflows"] == 0
    assert "none went back out through it in the 3 months after (a transfer may have carried it)" in describe_pass_through(found)[0]


def test_the_window_rule_moves_the_evidence_not_the_finding(tmp_path):
    """Paid out in August, two months after the June inflow: inside a window of 3, outside a window of 1. Listed either way."""
    paid_late = ["Vehicle", "Cart Registration", "Expense", "08/05/2025", "Hobbiton Cart Office", "Bywater Checking", "-1100.00", ""]
    extra = {JUNE: [REFUND], AUGUST: [paid_late]}
    w3 = build(tmp_path / "w3", LOW, venmo="exclude", extra=extra)
    w1 = build(tmp_path / "w1", {**LOW, "pass_through_window": 1}, venmo="exclude", extra=extra)
    off = build(tmp_path / "off", {**LOW, "pass_through_window": None}, venmo="exclude", extra=extra)
    assert hits(w3) == hits(w1) == hits(off) == [("2025-06", "Cart Registration")]
    assert w3[0]["later_outflows"] == 1100 and w1[0]["later_outflows"] == 0 and off[0]["later_outflows"] is None
    assert "1,100.00 more than usual went back out through it in the 3 months after" in describe_pass_through(w3)[0]
    assert "went back out" not in describe_pass_through(off)[0]


@pytest.mark.parametrize("key", ["pass_through_multiple", "pass_through_income_share", "pass_through_floor"])
def test_emptying_a_threshold_rule_turns_the_finding_off(tmp_path, key):
    assert build(tmp_path, {key: None}) == []


def test_emptying_the_quiet_share_turns_only_that_part_off(tmp_path):
    found = build(tmp_path, {"pass_through_quiet_share": None})
    assert hits(found) == HELD and all(h["quiet"] is None for h in found)


def test_the_rules_are_the_thresholds(tmp_path):
    assert hits(build(tmp_path / "floor", {"pass_through_floor": 10000})) == HELD[:1]          # 9,600 is under it, 10,800 is not
    assert hits(build(tmp_path / "share", {"pass_through_income_share": 1.7})) == HELD[:1]    # about 10,000: the same
    assert hits(build(tmp_path / "window", {"pass_through_window": 1})) == HELD               # the window is evidence only
    assert build(tmp_path / "pad", {"pass_through_floor": 0, "pass_through_income_share": 0, "pass_through_multiple": 1}) != HELD


# ---- a household that reproduces what a real back catalogue showed, without its numbers ----
# Usual monthly income 9,000. Five quiet items (savings and giving envelopes, usually 0 to 120 a month) each take in a few hundred
# dollars once (a fund topped back up, a tax refund), then spend far more the month after: the earlier, paid-back-out test listed
# all five. One envelope that is always empty collects 22,500 for a relative (2.5 months of income); 29% of it leaves through the
# envelope over the next months and the rest is handed over by a transfer, which the ledger leaves out: the earlier test missed it.
MONTHS = [f"{2024 + i // 12}-{i % 12 + 1:02d}" for i in range(20)]   # 2024-01 .. 2025-08
QUIET = {   # item: (usual monthly outflow, month of the inflow, inflow, spent the month after)
    "Emergency Fund": (-50.00, "2024-11", 600.00, -2400.00),
    "Vacation Fund": (0.00, "2025-02", 520.00, -1900.00),
    "Tax Payments": (-80.00, "2025-03", 450.00, -1500.00),
    "Education Fund": (-25.00, "2025-04", 640.00, -1200.00),
    "Tithe": (-120.00, "2025-05", 700.00, -800.00),   # usually over the quiet limit (90): kept out by the quiet share too
}
DONATION = ("Family Help", "2025-01")


def quiet_household(wd: Path, rules: dict | None = None) -> Path:
    (wd / "txns").mkdir(parents=True)
    shutil.copy(GOLDEN / "cpi_u.csv", wd / "cpi_u.csv")
    (wd / "rules.json").write_text(json.dumps(rules or {}))
    with open(wd / "item_mapping.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(["Item", "CanonicalItem", "Category", "Flow", "Note"])
        w.writerows([["Paycheck", "Paycheck", "Income", "income", ""], ["Groceries", "Groceries", "Food", "expense", ""],
                     [DONATION[0], DONATION[0], "Giving", "expense", ""]] + [[i, i, "Savings", "expense", ""] for i in QUIET])
    for k, m in enumerate(MONTHS):
        nxt = MONTHS[k - 1] if k else ""
        rows = [["Income", "Paycheck", "Income", f"{m}-01", "Employer Payroll", "Checking", "4500.00", ""],
                ["Income", "Paycheck", "Income", f"{m}-15", "Employer Payroll", "Checking", "4500.00", ""],
                ["Food", "Groceries", "Expense", f"{m}-10", "Market", "Checking", f"{-900 - 7 * (k % 5):.2f}", ""]]
        for item, (usual, at, inflow, after) in QUIET.items():
            if usual and m != at: rows.append(["Savings", item, "Expense", f"{m}-05", "Bank", "Checking", f"{usual:.2f}", ""])
            if m == at: rows.append(["Savings", item, "Income", f"{m}-20", "Bank", "Checking", f"{inflow:.2f}", "back into the fund"])
            if nxt == at: rows.append(["Savings", item, "Expense", f"{m}-12", "Outfitter", "Checking", f"{after:.2f}", ""])
        if m == DONATION[1]:
            rows += [["Giving", DONATION[0], "Income", f"{m}-{d:02d}", "Friends", "Checking", "2500.00", "for Mum and Dad"] for d in range(3, 28, 3)]
            rows.append(["Giving", DONATION[0], "Expense", f"{m}-28", "Transfer", "Checking", "-15975.00", "handed over"])
        if MONTHS.index(m) - MONTHS.index(DONATION[1]) in (1, 2):
            rows.append(["Giving", DONATION[0], "Expense", f"{m}-09", "Pharmacy", "Checking", "-3262.50", "for Mum and Dad"])
        with open(wd / "txns" / f"{m}-transactions.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n"); w.writerow(["Group", "Item", "Type", "Date", "Merchant", "Account", "Amount", "Note"])
            w.writerows(rows)
    return wd


def test_sinking_fund_inflows_on_quiet_items_are_not_flagged_and_a_donation_left_by_transfer_is(tmp_path):
    found = run_build(quiet_household(tmp_path))
    assert hits(found) == [DONATION[::-1]]
    d = found[0]
    assert d["inflow"] == 22500 and d["median"] == 0 and d["income"] == 9000 and d["floor"] == 9000 and d["quiet"] == 90
    # most of it left by the transfer, which the ledger leaves out: only what left through the envelope (29%) is evidence
    assert d["later_outflows"] == 6525 and d["months_after"] == 3
    assert "6,525.00 more than usual went back out through it in the 3 months after" in describe_pass_through(found)[0]


def test_a_one_off_deposit_into_an_empty_fund_is_not_listed_by_default_and_a_tenth_lists_it(tmp_path):
    """The calibration on a real back catalogue, in shares of income: the household's own one-off deposits into sinking funds and
    project envelopes that are usually empty came to up to about half a month's income each, with little or nothing paid back out;
    the one real case was 2.5 months' income, 29% of it paid out through the envelope. The default share (a month's income) lists
    only the real case; a tenth, as before, lists the sinking fund too."""
    def roof_fund(wd: Path) -> Path:
        with open(wd / "item_mapping.csv", "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(["Roof Fund", "Roof Fund", "Savings", "expense", ""])
        with open(wd / "txns" / "2025-06-transactions.csv", "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(["Savings", "Roof Fund", "Income", "2025-06-12", "Bank", "Checking", "4500.00", "set aside"])
        return wd
    found = run_build(roof_fund(quiet_household(tmp_path / "default")))
    assert hits(found) == [DONATION[::-1]]
    d = found[0]
    assert d["inflow"] / d["income"] == 2.5 and round(d["later_outflows"] / d["inflow"], 2) == 0.29 and d["floor"] == d["income"]
    found = run_build(roof_fund(quiet_household(tmp_path / "tenth", LOW)))
    assert hits(found) == [DONATION[::-1], ("2025-06", "Roof Fund")]
    r = found[1]
    assert r["inflow"] / r["income"] == 0.5 and r["median"] == 0 and r["later_outflows"] == 0 and r["floor"] == 900


def test_the_quiet_items_are_kept_out_by_the_income_floor(tmp_path):
    """Every one of the five passes the multiple and the dollar floor, and four are within the quiet limit (90, a hundredth of
    9,000): the income floor is what keeps those four out. Tithe (usually 120, over 90) is kept out by the quiet share as well."""
    found = run_build(quiet_household(tmp_path / "share0", {"pass_through_income_share": 0}))
    assert sorted(hits(found)) == sorted([DONATION[::-1]] + [(at, item) for item, (_, at, _, _) in QUIET.items() if item != "Tithe"])
    found = run_build(quiet_household(tmp_path / "both-off", {"pass_through_income_share": 0, "pass_through_quiet_share": None}))
    assert sorted(hits(found)) == sorted([DONATION[::-1]] + [(at, item) for item, (_, at, _, _) in QUIET.items()])


def test_a_quiet_share_of_0_looks_only_at_items_that_are_usually_empty(tmp_path):
    """0 is a limit, not off: an item whose usual month is 0 is within it (the donation, and Vacation Fund once the income floor is
    off); every item spent from at all is out."""
    assert hits(run_build(quiet_household(tmp_path / "q0", {"pass_through_quiet_share": 0}))) == [DONATION[::-1]]
    found = run_build(quiet_household(tmp_path / "q0-share0", {"pass_through_quiet_share": 0, "pass_through_income_share": 0}))
    assert sorted(hits(found)) == sorted([DONATION[::-1], ("2025-02", "Vacation Fund")]) and all(h["quiet"] == 0 for h in found)


def test_a_household_with_no_counted_income_still_sees_inflows_on_empty_items(tmp_path):
    """With no Flow income the usual income is 0, so the quiet limit is 0 and the floor is pass_through_floor (250): an inflow on an
    item that is usually empty is still listed, one on an item spent from is not."""
    wd = quiet_household(tmp_path)
    mapping = (wd / "item_mapping.csv").read_text()
    (wd / "item_mapping.csv").write_text(mapping.replace("Paycheck,Paycheck,Income,income,", "Paycheck,Paycheck,Income,exclude,"))
    found = run_build(wd)
    assert sorted(hits(found)) == sorted([DONATION[::-1], ("2025-02", "Vacation Fund")])
    assert all(h["income"] == 0 and h["quiet"] == 0 and h["floor"] == 250 for h in found)


def test_a_large_refund_on_a_small_everyday_item_is_listed(tmp_path):
    """The other side of the quiet share (README): a subscription envelope spent from every month (usually 60, within the quiet
    limit of 90) that gets a 1,500 refund is listed once the income share is lowered to a tenth (floor 900); leave it as it is.
    Under the default share (a month's income, 9,000) it is not."""
    wd = quiet_household(tmp_path, LOW)
    with open(wd / "item_mapping.csv", "a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(["Streaming", "Streaming", "Fun", "expense", ""])
    for m in MONTHS:
        rows = [["Fun", "Streaming", "Expense", f"{m}-07", "Streaming Service", "Checking", "-60.00", ""]]
        if m == "2025-06":
            rows.append(["Fun", "Streaming", "Income", f"{m}-18", "Streaming Service", "Checking", "1500.00", "refund"])
        with open(wd / "txns" / f"{m}-transactions.csv", "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)
    found = run_build(wd)
    assert hits(found) == [DONATION[::-1], ("2025-06", "Streaming")] and found[1]["median"] == 60 and found[1]["quiet"] == 90
    (wd / "rules.json").write_text("{}")
    assert hits(run_build(wd)) == [DONATION[::-1]]


def test_money_held_for_someone_else_in_an_envelope_used_every_month_is_missed(tmp_path):
    """The known trade-off (README): gift money collected for someone else in a Gifts envelope the household also spends from
    every month (usually 150, over the quiet limit of 90) is not listed, though it is far over the floor of a household that
    lowered the income share to a tenth (900); with the quiet share off it would be."""
    def gifts(wd: Path) -> Path:
        with open(wd / "item_mapping.csv", "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(["Gifts", "Gifts", "Giving", "expense", ""])
        for m in MONTHS:
            rows = [["Giving", "Gifts", "Expense", f"{m}-14", "Gift Shop", "Checking", "-150.00", ""]]
            if m == "2025-06":
                rows += [["Giving", "Gifts", "Income", f"{m}-{d:02d}", "Friends", "Checking", "1000.00", "for the wedding gift"] for d in (2, 4, 6)]
            with open(wd / "txns" / f"{m}-transactions.csv", "a", newline="") as f:
                csv.writer(f, lineterminator="\n").writerows(rows)
        return wd
    assert hits(run_build(gifts(quiet_household(tmp_path / "low", LOW)))) == [DONATION[::-1]]
    found = run_build(gifts(quiet_household(tmp_path / "off", {**LOW, "pass_through_quiet_share": None})))
    assert hits(found) == [DONATION[::-1], ("2025-06", "Gifts")] and found[1]["median"] == 150


def test_a_loan_from_family_is_not_flagged(tmp_path):
    """A debt item in a loan_categories category (Family Loan by default) takes in the loan and repays it by design; the Method tab
    counts it, so it is never money held for someone else. With the category taken out of the rule it would be listed."""
    wd = quiet_household(tmp_path / "loan")
    with open(wd / "item_mapping.csv", "a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(["Loan From Parents", "Loan From Parents", "Family Loan", "debt", ""])
    for k, m in enumerate(MONTHS[12:16]):
        row = ["Debt", "Loan From Parents", "Income", f"{m}-07", "Parents", "Checking", "15000.00", ""] if not k else \
              ["Debt", "Loan From Parents", "Expense", f"{m}-07", "Parents", "Checking", "-500.00", ""]
        with open(wd / "txns" / f"{m}-transactions.csv", "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(row)
    assert hits(run_build(wd)) == [DONATION[::-1]]
    (wd / "rules.json").write_text(json.dumps({"loan_categories": ["None Here"]}))
    assert sorted(hits(run_build(wd))) == sorted([DONATION[::-1], (MONTHS[12], "Loan From Parents")])


def test_the_first_export_month_is_not_judged(tmp_path):
    """With no month before it there is no usual month or usual income to compare with, so even a large inflow is left alone."""
    wd = quiet_household(tmp_path)
    with open(wd / "txns" / f"{MONTHS[0]}-transactions.csv", "a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(["Giving", DONATION[0], "Income", f"{MONTHS[0]}-20", "Friends", "Checking", "25000.00", ""])
    assert hits(run_build(wd)) == [DONATION[::-1]]


def test_the_finding_reaches_the_build_log_and_close_a_month(client, reset_db):
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    assert 'id="pass-through-panel"' not in client.get("/upload").text   # as shipped the item is excluded: nothing to say
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("UPDATE item_mapping SET flow='expense' WHERE item='Venmo Pass-Through'"); conn.commit()
    client.post("/rebuild")
    assert client.get("/api/build").json()["state"] == "ok"
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        findings, detail = conn.execute("SELECT findings, detail FROM build_log ORDER BY id DESC LIMIT 1").fetchone()
    assert hits(findings["pass_through"]) == HELD and findings["reconciliation"]["clean"] and findings["unmapped"] == []
    assert "\nPass-through: 2025-09 Venmo Pass-Through: 10,800.00 came in, against a usual 0.00 a month and a floor of " in detail
    assert "more than usual went back out through it in the 3 months after. Money held" in detail and "Set Flow exclude on Venmo Pass-Through." in detail
    page = client.get("/upload").text
    assert 'id="pass-through-panel"' in page and 'id="pass-through-intro">An item that is usually quiet took in a sum that is large' in page   # one item, two months
    assert "more than usual, in the 3 months after" in page and "for this household</div>" in page   # the evidence and the floor
    # each flagged item links to its own mapping row, and the table scrolls by keyboard as well (DS-A11Y-1)
    assert page.count('<a href="/settings?find=Venmo%20Pass-Through#mapping">Venmo Pass-Through</a>') == 2
    assert 'aria-label="Months with money held for someone else"' in page
    # the two sentences of each log line are apart
    assert "after. Money held for someone else? Set Flow exclude on Venmo Pass-Through." in detail
    # nothing went back out through the item (handed over by a transfer), or the window rule emptied: the page says which
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        held = [dict(findings["pass_through"][0], later_outflows=0), dict(findings["pass_through"][1], later_outflows=None)]
        conn.execute("UPDATE build_log SET findings = findings || jsonb_build_object('pass_through', %s::jsonb) "
                     "WHERE id = (SELECT max(id) FROM build_log)", (json.dumps(held),)); conn.commit()
    page = client.get("/upload").text
    assert "None through this item in the 3 months after<div class=\"muted\">A transfer may have carried it.</div>" in page
    assert '<span class="muted">Not shown</span>' in page


PANEL_WORDS = {   # the panel's copy (UX review of #224, DS-WORD-4): what was seen, what to do, when to do nothing; the rules in the note
    "pass-through-intro": "An item that is usually quiet took in a sum that is large for this household. That can be money held for "
                          "someone else, such as a group gift.",
    "pass-through-do": "If it was, open the item below and set its Flow to exclude in Item mapping, then rebuild. If it was a refund or "
                       "your own money, do nothing.",
    "pass-through-note": "With Flow exclude its rows stay in the exports and in reconciliation, and leave the ledger and the charts. "
                         "What counts as usually quiet and as large for this household is set by the pass_through_* rules in Settings → "
                         "Pipeline rules.",
}


def text_of(page: str, id_: str) -> str:
    return re.sub(r"<[^>]+>", "", re.search(rf'<p [^>]*id="{id_}">(.*?)</p>', page, re.S).group(1))


@pytest.fixture
def held_sample(client, reset_db):
    """The sample household with Venmo Pass-Through mapped expense and rebuilt, so Close a month lists its two months."""
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("UPDATE item_mapping SET flow='expense' WHERE item='Venmo Pass-Through'"); conn.commit()
    client.post("/rebuild")
    assert client.get("/api/build").json()["state"] == "ok"


def test_the_panel_says_what_was_seen_what_to_do_and_when_to_do_nothing_in_few_words(client, held_sample):
    page = client.get("/upload").text
    assert {k: text_of(page, k) for k in PANEL_WORDS} == PANEL_WORDS
    # before the table: two short paragraphs of two sentences each (DS-WORD-4); the rules and their names wait under it
    before = " ".join(text_of(page, k) for k in ("pass-through-intro", "pass-through-do"))
    assert len(before.split()) <= 60 and "pass_through" not in before   # it was over 100
    assert '<a href="/settings#rules">Settings → Pipeline rules</a>' in page
    # the same words as the build log and the README for the check and its fix (DS-WORD-3)
    assert "Money held for someone else?" in page and "Flow <code>exclude</code>" in page


def test_with_several_items_the_panel_says_what_to_do_with_each():
    """The intro counts the items; what to do follows it, so it says each item, not the item."""
    from app.web_helpers import templates
    held = [{"m": m, "items": [i], "links": [(i, i)], "inflow": 900, "median": 10, "later_outflows": None}
            for m, i in (("2025-09-01", "Gift fund"), ("2025-10-01", "Cabin fund"))]
    page = templates.env.get_template("_findings.html").render(
        findings={"build_id": 1, "unmapped": [], "reconciliation": {"clean": True, "checked": 1}, "pass_through": held}, build={"state": "ok"})
    assert text_of(page, "pass-through-intro").startswith("2 items that are usually quiet took in sums that are large")
    assert text_of(page, "pass-through-do").startswith("If it was, open each item below and set its Flow to exclude")

def test_an_item_link_finds_the_row_by_the_name_item_mapping_stores(client, held_sample):
    """The build names an item as it matched it, whitespace collapsed; the Settings filter matches the row's text, so the link carries
    the name the Item mapping row stores, and the page still shows the name the build found."""
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("UPDATE item_mapping SET item='Venmo  Pass-Through' WHERE item='Venmo Pass-Through'"); conn.commit()
    page = client.get("/upload").text
    assert page.count('<a href="/settings?find=Venmo%20%20Pass-Through#mapping">Venmo Pass-Through</a>') == 2


def test_item_links_in_the_panel_are_phone_sized_targets():
    """DS-LAYOUT-2: a link alone in a table cell is a control, so on a phone it is 44 px tall, by the rule the other lone links use;
    other tables keep their rows as they are."""
    css = (ROOT / "app" / "web" / "static" / "app.css").read_text()
    phone = css[css.index("@media (max-width: 820px) {"):]
    rule = re.search(r"^\s*([^{}]*#pass-through-panel td a[^{}]*)\{([^}]*)\}", phone, re.M)
    assert rule and "min-height: 44px" in rule.group(2) and phone.index(rule.group(0)) < phone.index("\n}")
    assert "td a" not in rule.group(1).replace("#pass-through-panel td a", "")


def _node_ok() -> bool:
    if shutil.which("node") is None:
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.fixture(scope="module")
def server(client):
    """The app in a process of its own, on the test database, for a real browser."""
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--no-access-log", "--no-proxy-headers"],
                         cwd=ROOT, env={**os.environ, "AUTH_DISABLED": "true"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/status", timeout=1); break
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    yield url
    p.terminate(); p.wait(10)


@pytest.mark.skipif(not _node_ok(), reason="node with playwright is not installed")
@pytest.mark.parametrize("width,theme", [(390, "light"), (390, "dark"), (1280, "light"), (1280, "dark")])
def test_an_item_link_lands_on_its_row_and_says_what_the_filter_shows(server, held_sample, width, theme):
    """In a real browser: the item links are 44 px tall on a phone (DS-LAYOUT-2); one opens Item mapping filtered to the item, with
    the count said in the polite #rowstatus and the row in view; a name no row has says so plainly. No sideways scroll, no errors."""
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "find_harness.js"), server, json.dumps({"width": width, "theme": theme})],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [] and not out["sideways"] and not out["found"]["sideways"]
    assert [x["href"] for x in out["links"]] == ["/settings?find=Venmo%20Pass-Through#mapping"] * 2
    if width == 390:   # by the rule itself: a one-line link is shorter than 44 px, and this name wraps to 61 px with or without it
        assert all(x["display"] == "inline-flex" and x["minHeight"] == "44px" and x["height"] >= 44 for x in out["links"]), out["links"]
    f = out["found"]
    assert f["filter"] == "Venmo Pass-Through" and f["rows"] == ["Venmo Pass-Through"] and f["inView"]
    assert re.fullmatch(r"Showing 1 of \d+ Item mapping rows matching “Venmo Pass-Through”\. Clear the filter to see them all\.", f["status"]), f["status"]
    assert f["cls"] == "rowstatus ok"
    c = out["cleared"]   # the count no longer holds once the filter is cleared, so it goes (and nothing new is said)
    assert c["rows"] == c["all"] > 1 and c["status"] == "" and c["cls"] == "rowstatus"
    m = out["missing"]
    assert m["rows"] == 0 and m["cls"] == "rowstatus bad" and m["filterInView"]
    assert re.fullmatch(r"No Item mapping row matches “No such item”\. Clear the filter to see all \d+ Item mapping rows\.", m["status"]), m["status"]
