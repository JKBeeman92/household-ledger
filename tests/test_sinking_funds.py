"""Sinking funds (#318, part 2): a canonical item marked as a fund, the mapping CSV's optional Fund column, every way a mark gets in
and out, and the item trend's accrual rule for a fund."""
from __future__ import annotations
import io, zipfile

from conftest import SAMPLE
from app import admin, db
from pipeline import averaging, item_trend as it, mapping_store
from test_item_trend import _rows


def _win(n=15):
    return lambda ms: averaging.window(ms, None, [], n)


# ---- the accrual rule ----

REPAIRS = [0.0, 0.0, 300.0, 0.0, 0.0, 0.0, 450.0, 0.0, 0.0, 0.0, 0.0, 150.0, 0.0, 0.0, 0.0]   # 15 months, 900 spent in three lumps


def test_a_fund_is_judged_on_its_long_run_cost_not_its_month():
    r = it.trend(_rows("Car Repairs", REPAIRS, planned=40.0), _win(), funds={"Car Repairs"})[0]
    assert r["fund"] is True and r["cost"] == 60.0 and r["need"] == 60.0   # 900 / 15
    assert r["balance"] == 15 * 40.0 - 900.0                               # planned minus spent since it began
    assert r["suggest"] == 60.0 and r["kept"] is False and r["set_aside"] is False
    assert r["flag"] is False   # the plan trails cost by $20: under the $25 minimum, though a quiet month is $60 under its average


def test_a_fund_planned_well_short_of_its_cost_is_flagged_and_a_spike_alone_never_is():
    short = it.trend(_rows("Car Repairs", REPAIRS, planned=20.0), _win(), funds={"Car Repairs"})[0]
    assert short["flag"] is True and short["suggest"] == 60.0                # $40 short, two thirds of the cost
    spike = it.trend(_rows("Car Repairs", REPAIRS[:-1] + [900.0], planned=120.0), _win(), funds={"Car Repairs"})[0]
    assert spike["vs_avg"] > 700 and spike["flag"] is False                  # a lump this month, but the plan covers the cost
    plain = it.trend(_rows("Car Repairs", REPAIRS[:-1] + [900.0], planned=120.0), _win())[0]
    assert plain["flag"] is True and plain["fund"] is False                  # unmarked, the same month is flagged


def test_a_yearly_bills_need_raises_the_plan_and_a_marked_fund_beats_savings():
    r = it.trend(_rows("Car Repairs", REPAIRS, planned=40.0), _win(), funds={"Car Repairs"}, bill_need={"Car Repairs": 85.0})[0]
    assert r["need"] == 85.0 and r["suggest"] == 90.0 and r["flag"] is True
    s = it.trend(_rows("Car Repairs", REPAIRS, planned=40.0, group="Savings"), _win(), savings_groups=["Savings"], funds={"Car Repairs"})[0]
    assert s["fund"] is True and s["kept"] is False and s["suggest"] == 60.0
    kept = it.trend(_rows("Holiday", [100.0] * 15, planned=100.0, group="Savings"), _win(), savings_groups=["Savings"])[0]
    assert kept["fund"] is False and kept["kept"] is True                    # savings that are never drawn stay kept (decision Q4)


def test_a_young_fund_waits_for_six_months_unless_a_bill_gives_its_need():
    young = _rows("Gutters", [0.0, 0.0, 200.0], planned=30.0)
    assert it.trend(young, _win(), funds={"Gutters"})[0]["suggest"] is None
    assert it.trend(young, _win(), funds={"Gutters"}, bill_need={"Gutters": 50.0})[0]["suggest"] == 70.0   # max(cost 66.67, 50)


def test_a_yearly_bill_itself_is_never_a_fund():
    r = it.trend(_rows("Smial Insurance", [0.0] * 14 + [600.0]), _win(), yearly={"Smial Insurance"}, funds={"Smial Insurance"})[0]
    assert r["fund"] is False and r["yearly_bill"] is True and r["cost"] is None


# ---- the mark, in and out ----

def _csv(conn) -> str:
    from app.routes.settings import _mapping_csv
    return _mapping_csv(conn)


def test_unmarked_by_default_and_older_csvs_keep_marks(client, reset_db):
    with db.pool.connection() as conn:
        assert mapping_store.funds_of(conn) == set()
        mapping_store.set_fund(conn, "Groceries", True); conn.commit()
        body = _csv(conn)
    head, *lines = body.splitlines()
    assert head == "Item,CanonicalItem,Category,Flow,Note,DebtType,Fund"
    six = "\n".join([head.rsplit(",", 1)[0]] + [l.rsplit(",", 1)[0] for l in lines]) + "\n"
    client.post("/settings/mapping", data={"body": six})
    with db.pool.connection() as conn:
        assert mapping_store.funds_of(conn) == {"Groceries"}   # a CSV without the column leaves marks alone
    client.post("/settings/mapping", data={"body": body.replace(",yes\r\n", ",\r\n")})
    with db.pool.connection() as conn:
        assert mapping_store.funds_of(conn) == set()            # with it, an empty Fund clears the mark


def test_bad_or_conflicting_marks_are_refused_by_line(client, reset_db):
    body = "Item,CanonicalItem,Category,Flow,Note,DebtType,Fund\nA,Car,Car,expense,,,yes\nB,Car,Car,expense,,,\nC,Boat,Car,expense,,,maybe\n"
    page = client.get(client.post("/settings/mapping", data={"body": body}).headers["location"]).text
    assert "Fund &#39;maybe&#39; is not yes or empty" in page and "Car is given Fund (empty), but line 2 gives it yes" not in page   # bad values first
    body = body.replace(",maybe", ",")
    page = client.get(client.post("/settings/mapping", data={"body": body}).headers["location"]).text
    assert "line 3: Car is given Fund (empty), but line 2 gives it yes" in page


def test_settings_cli_zip_and_seed_carry_the_mark(client, reset_db):
    page = client.get("/settings").text
    assert 'action="/settings/mapping/canonical/fund"' in page and 'aria-label="Mark Groceries as a sinking fund"' in page
    assert client.post("/settings/mapping/canonical/fund", data={"name": "Groceries", "fund": "1"}).status_code == 303
    assert 'aria-label="Groceries is a sinking fund: unmark it"' in client.get("/settings").text
    zf = zipfile.ZipFile(io.BytesIO(client.get("/export/settings.zip").content))
    assert any(l.startswith("Groceries,") and l.endswith(",yes") for l in zf.read("item_mapping.csv").decode().splitlines())
    assert admin.main(["set-fund", "Groceries", "no"]) == 0
    with db.pool.connection() as conn:
        assert mapping_store.funds_of(conn) == set()
    assert admin.main(["set-fund", "Nothing Such", "yes"]) == 1
    reset_db(SAMPLE)
    with db.pool.connection() as conn:
        assert mapping_store.funds_of(conn) == {"Car Maintenance"}   # the sample household marks its car repairs


def test_merging_a_fund_into_another_item_marks_it(client, reset_db):
    from app import renames
    with db.pool.connection() as conn:
        mapping_store.write_rows(conn, [{"item": "Car Fix", "canonical_item": "Car Fix", "category": "Car", "flow": "expense", "note": "", "fund": True},
                                        {"item": "Repairs", "canonical_item": "Repairs", "category": "Car", "flow": "expense", "note": ""}])
        renames.rename_canonical(conn, "Car Fix", "Repairs", "t")
        assert "Repairs" in mapping_store.funds_of(conn)
        conn.rollback()


def test_the_next_month_step_says_a_fund_is_short_of_what_it_costs(client, reset_db):
    import json
    from conftest import GOLDEN, upload_files
    from app import checkin
    upload_files(client, GOLDEN / "exports")
    row = {"m": "2025-04", "item": "Car Maintenance", "category": "Transportation", "group": "Transportation", "flow": "expense",
           "planned": 20.0, "spent": 0.0, "avg": 60.0, "vs_avg": -60.0, "suggest": 60.0, "avg_from": "2024-02", "avg_months": 15,
           "kept": False, "set_aside": False, "yearly_bill": False, "flag": True, "want_more": False, "fund": True, "cost": 60.0, "need": 60.0,
           "balance": -300.0, "win_from": "2024-02", "win_months": 15, "win_since": None, "win_switch": None, "win_switch_since": None, "win_switch_event": None}
    other = {**row, "item": "Groceries", "fund": False, "cost": None, "need": None, "balance": None, "planned": 100.0, "spent": 170.0,
             "avg": 100.0, "vs_avg": 70.0, "suggest": 110.0}
    with db.pool.connection() as conn:
        conn.execute("UPDATE datasets SET rows=%s::jsonb WHERE name='item_trend'", (json.dumps([other, row]),)); conn.commit()
        ctx = next(s for s in checkin.overview(conn, "2025-04")["steps"] if s["key"] == "next")["context"]
    assert [r["item"] for r in ctx["trend_items"]] == ["Groceries", "Car Maintenance"]   # by size: a $70 gap, then a fund $40 short
    page = client.get("/checkin/2025-04").text
    assert "Car Maintenance (Transportation, a sinking fund): costs $60 a month, overdrawn $300. Plan: $20 to $60, up $40" in page
