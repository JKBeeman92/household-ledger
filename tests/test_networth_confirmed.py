"""Pre-1.0.0 review (#300): a net-worth change, and its "what happened to you" split, is not presented as fact for a month whose
balances are gaps (carried or estimated), keyed on the confirmed flag, not on the source name; the look ahead counts the stated
pre-tax saving as the history does, and its worked sum adds up as shown; real pre-tax saving is deflated by the price index; a
trailing-twelve figure whose window is shorter says so."""
from __future__ import annotations
import importlib.util
from pathlib import Path

import pytest

from conftest import SAMPLE
from pipeline import balances as bal

_spec = importlib.util.spec_from_file_location("look_ahead_rules", Path(__file__).resolve().parent.parent / "pipeline" / "look_ahead.py")
la = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(la)
_q = importlib.util.spec_from_file_location("quarters_rules", Path(__file__).resolve().parent.parent / "pipeline" / "quarters.py")
quarters = importlib.util.module_from_spec(_q); _q.loader.exec_module(quarters)
DASH = (Path(__file__).resolve().parent.parent / "app" / "web" / "templates" / "dashboard.html").read_text()


def acct(name, kind="asset", typ="savings"):
    return {"name": name, "kind": kind, "type": typ, "person": None, "debt_item": None, "apr": None, "escrow": None,
            "emergency": False, "in_net_worth": True, "active": True}


def test_gap_months_are_counted_and_their_change_is_not_settled():
    accts = [acct("Savings"), acct("Brokerage", typ="brokerage"), acct("Loan", "debt", "student")]
    stored = {("Savings", "2025-01"): (1000, "entered"), ("Brokerage", "2025-01"): (500, "entered"), ("Loan", "2025-01"): (5000, "entered"),
              # February: Savings typed but unchanged, accepted as a suggestion (stored as carried, yet confirmed); the rest typed
              ("Savings", "2025-02"): (1000, "carried"), ("Brokerage", "2025-02"): (520, "entered"), ("Loan", "2025-02"): (4800, "entered")}
    rows = bal.series(accts, stored, {}, "2025-03")   # March: no balance typed at all
    nw = {r["m"]: r for r in bal.net_worth(rows, {"2025-02": 200.0, "2025-03": 300.0})}
    feb, mar = nw["2025-02"], nw["2025-03"]
    assert feb["confirmed"] and feb["unconfirmed"] == 0 and feb["carried"] == 0 and feb["change_confirmed"] is True   # a typed "carried" counts
    assert not mar["confirmed"] and mar["unconfirmed"] == 3 and mar["carried"] == 2 and mar["estimated"] == 1
    assert mar["change_confirmed"] is False
    assert mar["you_did"] == 300 and mar["happened"] is not None   # the dataset keeps every figure (additive only); readers hold it back
    assert nw["2025-01"]["change_confirmed"] is None and nw["2025-01"]["change_12_confirmed"] is None


def test_twelve_month_change_is_settled_only_when_both_ends_are_typed():
    months = bal.months("2024-01", "2025-02")
    stored = {("Savings", m): (1000 + 10 * i, "entered") for i, m in enumerate(months[:-1])}   # Feb 2025 left a gap
    nw = {r["m"]: r for r in bal.net_worth(bal.series([acct("Savings")], stored, {}, "2025-02"), {m: 10.0 for m in months})}
    assert nw["2025-01"]["change_12_confirmed"] is True and nw["2025-02"]["change_12_confirmed"] is False


def test_quarter_change_says_whether_its_ends_are_typed():
    rows = [{"quarter": "2026-Q2", "first": "2026-04", "last": "2026-06", "months": 3, "partial": False, "loaded": ["2026-04", "2026-05", "2026-06"],
             "savings_rate": 0.1, **{f: 0 for f in quarters.FIELDS}, **{f + "_real": 0 for f in quarters.FIELDS}}]
    nw = [{"m": "2026-03", "net_worth": 100.0, "confirmed": True}, {"m": "2026-06", "net_worth": 300.0, "confirmed": False}]
    r = quarters.compare("2026-Q2", rows, [], nw)
    assert r["net_worth_change"] == 200.0 and r["net_worth_confirmed"] is False
    nw[1]["confirmed"] = True
    assert quarters.compare("2026-Q2", rows, [], nw)["net_worth_confirmed"] is True
    assert quarters.compare("2026-Q2", rows, [], [])["net_worth_confirmed"] is None


def test_look_ahead_counts_pretax_on_its_own_line_and_keeps_net_worth():
    monthly = [{"m": f"2026-{i:02d}", "net": 1000.0, "pretax": 650.0} for i in range(1, 7)]
    nw = [{"m": "2026-06", "net_worth": 50000.0, "confirmed": False}]
    r = next(x for x in la.look_ahead(monthly, [], nw, [], [], [], "2026-06") if x["h"] == 12)
    assert r["net_worth"] == 50000 + 12 * 1000                       # unchanged: without pre-tax, as at 0.9
    assert r["pretax"] == 650 * 12 and r["net_worth_pretax"] == r["net_worth"] + 650 * 12 and r["net_worth_3_pretax"] == r["net_worth_3"] + 650 * 12
    assert r["net_worth_now_confirmed"] is False
    none = next(x for x in la.look_ahead([{**m, "pretax": None} for m in monthly], [], nw, [], [], [], "2026-06") if x["h"] == 12)
    assert none["pretax"] is None and none["net_worth_pretax"] == none["net_worth"]


def test_dashboard_holds_the_split_and_shows_the_worked_sum_in_cents():
    assert "r.change_confirmed === false" in DASH and "r.change_12_confirmed === false" in DASH and "r.net_worth_confirmed === false" in DASH
    assert "carried from the month before" in DASH and "net_worth_now_confirmed === false" in DASH
    assert "c2(r.net_worth_now)" in DASH and "c2(aheadNw(r))" in DASH            # the redo-by-hand sum adds up as displayed
    assert DASH.count("plus the pre-tax saving you state (Settings → Goals). The net-worth history") == 2                     # both "How it is worked out" copies
    assert "Mw(r.m, r.months_12)" in DASH and "Mw(r.m, r.outgo_months)" in DASH    # a short trailing window says how many months


@pytest.fixture
def sample(client, reset_db):
    from pipeline import import_exports
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0


def test_sample_household_june_is_not_settled_and_pretax_is_projected(client, sample):
    ds = client.get("/api/datasets").json()
    jun = next(r for r in ds["net_worth"] if r["m"] == "2026-06")
    assert jun["unconfirmed"] == 6 and jun["carried"] == 5 and jun["change_confirmed"] is False   # no June balances in the sample
    page = client.get("/checkin/2026-06").text
    assert "What happened," not in page and "wait for the 6 balances not entered yet (5 carried from the month before, 1 estimated)" in page
    assert "not settled: it ends or starts on balances not entered yet" in page   # the quarter step
    q = next(r for r in ds["quarter_review"] if r["quarter"] == "2026-Q2")
    assert q["net_worth_confirmed"] is False
    r12 = next(r for r in ds["look_ahead"] if r["h"] == 12)
    pre = next(r for r in ds["monthly"] if r["m"] == "2026-06")["pretax"]
    assert pre and r12["pretax"] == round(pre * 12, 2) and r12["net_worth_pretax"] == round(r12["net_worth"] + r12["pretax"], 2)
    assert r12["net_worth_now_confirmed"] is False
    # real pre-tax saving: the stated figure × the price index's factor for the month, not a ratio of net figures
    cpi = {r["month"]: r["cpi"] for r in ds["cpi"]}; base = ds["build_meta"][0]["cpi_base"]
    for r in ds["monthly"]:
        if cpi.get(r["m"]):
            assert r["pretax_real"] == round(r["pretax"] * base / cpi[r["m"]], 2)


def test_standing_names_where_the_gap_is_when_this_month_is_entered():
    # this month typed in full, the month before not: the gap is last month's, not one the Balances step can fill
    from app.web_helpers import templates
    nw = {"net_worth": 1000.0, "change": 50.0, "you_did": 40.0, "happened": 10.0, "change_confirmed": False, "unconfirmed": 0, "carried": 0, "estimated": 0}
    page = templates.env.get_template("checkin/_standing.html").render(c={"nw": nw}, household={}, month="2026-06", request=None, csrf_field=lambda req: "")
    assert "last month's balances, not all entered yet" in page and "Balances history" in page and "Balances step" not in page
    assert "What happened," not in page


def test_dashboard_pretax_worked_line_is_in_cents_and_the_gap_end_is_named():
    assert "`${dash.fmt.money2(r.pretax / r.h)} × ${r.h} = ${dash.fmt.money2(r.pretax)}`" in DASH   # a stated share has cents
    assert "waiting('for the month before')" in DASH and "waiting('for the month a year before')" in DASH
