"""The item trend (#318, part 1): each budget item against its own average over trend_window_months, with a recommended plan and a
flag for the few that moved; and averaging.window's own trailing length for it."""
from __future__ import annotations

from pipeline import averaging, item_trend as it


def _rows(item, amounts, start=(2025, 1), planned=None, category="Food", group="Food", flow="expense", canonical=None):
    y, m = start
    out = []
    for a in amounts:
        out.append({"m": f"{y:04d}-{m:02d}", "group": group, "item": item, "canonical": canonical or item, "category": category, "flow": flow,
                    "planned": planned if planned is not None else 100.0, "actual": a})
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _win(n=15, events=()):
    return lambda ms: averaging.window(ms, None, list(events), n)


def test_an_item_is_averaged_over_the_trend_window_and_rounded_up_to_ten():
    rows = _rows("Groceries", [100.0] * 17 + [130.0])   # 18 months: the window is the last 15, this one included
    r = it.trend(rows, _win())[0]
    assert (r["m"], r["win_months"], r["avg_months"], r["avg_from"]) == ("2026-06", 15, 15, "2025-04")
    assert r["avg"] == 102.0 and r["vs_avg"] == 28.0 and r["suggest"] == 110.0
    assert r["flag"] is True   # 28 is over $25 and over 25% of 102


def test_a_small_or_a_proportionally_small_gap_is_not_flagged():
    assert it.trend(_rows("Coffee", [10.0] * 14 + [30.0]), _win())[0]["flag"] is False   # 200% but under $25
    assert it.trend(_rows("Rent", [1500.0] * 14 + [1600.0], planned=1500.0), _win())[0]["flag"] is False   # $100 but under 25%
    r = it.trend(_rows("Coffee", [10.0] * 14 + [30.0]), _win(), flag_min=5)[0]
    assert r["flag"] is True   # the household's own minimum


def test_a_new_item_is_averaged_over_its_own_months_and_short_ones_get_no_recommendation():
    rows = _rows("Groceries", [100.0] * 15) + _rows("Baby Things", [0.0] * 11 + [150.0] * 4, planned=0.0, category="Baby", group="Baby")
    for r in rows:
        if r["item"] == "Baby Things" and r["actual"]:
            r["planned"] = 150.0
    baby = next(r for r in it.trend(rows, _win()) if r["item"] == "Baby Things")
    assert (baby["avg_months"], baby["avg"], baby["suggest"], baby["flag"]) == (4, 150.0, None, False)   # under six months: no plan


def test_kept_savings_and_yearly_bill_items():
    rows = (_rows("Rent", [1500.0] * 15, planned=1500.0, category="Housing", group="Housing")
            + _rows("Holiday", [0.0] * 14 + [600.0], planned=50.0, category="Savings", group="Savings")
            + _rows("Smial Insurance", [0.0] * 11 + [768.0] + [0.0] * 3, planned=0.0, category="Insurance", group="Insurance"))
    out = {r["item"]: r for r in it.trend(rows, _win(), keep=["Housing"], savings_groups=["Savings"], yearly={"Smial Insurance"})}
    assert out["Rent"]["kept"] and out["Rent"]["suggest"] == 1500.0
    assert out["Holiday"]["set_aside"] and out["Holiday"]["suggest"] == 50.0 and not out["Holiday"]["flag"]   # a savings envelope is not judged
    assert out["Smial Insurance"]["yearly_bill"] and out["Smial Insurance"]["suggest"] is None and not out["Smial Insurance"]["flag"]


def test_one_row_per_canonical_item_with_its_latest_category():
    rows = _rows("Groceries", [100.0] * 7, canonical="Groceries") + _rows("Grocery Store", [120.0] * 8, start=(2025, 8), canonical="Groceries")
    out = it.trend(rows, _win())
    assert [r["item"] for r in out] == ["Groceries"] and out[0]["avg_months"] == 15 and out[0]["spent"] == 120.0


def test_want_more_for_income_debt_and_giving():
    rows = (_rows("Paycheck", [4000.0] * 15, flow="income", category="Income", group="Income")
            + _rows("Generosity", [300.0] * 15, category="Giving", group="Giving"))
    assert {r["item"]: r["want_more"] for r in it.trend(rows, _win(), giving=["Giving"])} == {"Generosity": True, "Paycheck": True}


def test_a_new_normal_cuts_the_trend_window_and_holds_until_the_longer_window_has_passed():
    months = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 13)]
    ev = [{"m": "2025-06", "label": "Baby", "new_normal": True}]
    w = averaging.window(months[:12], None, ev, 15)   # 2025-12: six months after June are in, so the window is June..December
    assert w["since"] == "Baby" and w["from"] == "2025-06" and w["n"] == 7
    w = averaging.window(months[:19], None, ev, 15)   # 2026-07: past #236's twelve-month cap, still under fifteen
    assert w["since"] == "Baby" and w["from"] == "2025-06" and w["n"] == 14
    w = averaging.window(months, None, ev, 15)   # 2026-12: eighteen months on, the plain fifteen are all after it
    assert w["since"] is None and w["n"] == 15 and w["from"] == "2025-10"
    assert averaging.window(months[:19], None, ev)["since"] is None   # #236's own twelve are unchanged


def test_the_next_month_step_offers_an_item_worth_a_look_as_a_plan_change(client, reset_db):
    """#318: the check-in's Next month step lists the flagged items, each an item plan change in one press."""
    import json
    from conftest import GOLDEN, upload_files
    from app import checkin, db
    upload_files(client, GOLDEN / "exports")   # 2025-01 … 2025-04: too short for any item to be flagged, so one is written in
    row = {"m": "2025-04", "item": "Car Maintenance", "category": "Transportation", "group": "Transportation", "flow": "expense",
           "planned": 60.0, "spent": 0.0, "avg": 73.03, "vs_avg": -73.03, "suggest": 80.0, "avg_from": "2024-01", "avg_months": 15,
           "kept": False, "set_aside": False, "yearly_bill": False, "flag": True, "want_more": False, "win_from": "2024-02", "win_months": 15,
           "win_since": None, "win_switch": None, "win_switch_since": None, "win_switch_event": None}
    with db.pool.connection() as conn:
        conn.execute("UPDATE datasets SET rows=%s::jsonb WHERE name='item_trend'", (json.dumps([row, {**row, "item": "Groceries", "flag": False}]),))
        conn.commit()
        ctx = next(s for s in checkin.overview(conn, "2025-04")["steps"] if s["key"] == "next")["context"]
    assert [r["item"] for r in ctx["trend_items"]] == ["Car Maintenance"]
    page = client.get("/checkin/2025-04").text
    assert "1 item plan worth a look</summary>" in page and "over the last 15 budget months" in page
    assert "Car Maintenance (Transportation): $0 in Apr 2025, average $73. Plan: $60 to $80, up $20" in page
    assert '<input type="hidden" name="what" value="item:Car Maintenance">' in page and 'aria-label="Add to the plan: item Car Maintenance at $80"' in page
