"""#330: one budget item, month by month, on the Last month tab."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from conftest import ROOT

PAGE = (ROOT / "app/web/templates/dashboard.html").read_text()


def test_the_card_sits_on_the_last_month_tab_and_reads_only_datasets():
    card = PAGE[PAGE.index('<div class="card" id="lm-item-card">'):PAGE.index('<nav class="page-turn"')]
    assert "One item, month by month" in card
    for draw in ("lm-item-lead", "lm-item-pick", "lm-item-chart", "dt-lm-item"):
        assert f'data-draw="{draw}"' in card
        assert f"dash.draw('{draw}'" in PAGE
    assert "item_trend" in card and "budget_items" in card
    assert '<details class="datatable">' in card   # the figures behind the chart (DS-A11Y)
    assert PAGE.index('id="lastmonth"') < PAGE.index('id="lm-item-card"') < PAGE.index('id="quarter"')


def test_the_pick_is_kept_in_the_page_parameters():
    pick = PAGE[PAGE.index("dash.draw('lm-item-pick'"):PAGE.index("dash.draw('lm-item-lead'")]
    assert "dash.setParams({ item:" in pick and "optgroup" in pick


def _run(trend, items, param=None):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    helpers = PAGE[PAGE.index("const itemPicked"):PAGE.index("dash.draw('lm-item-pick'")]
    data = {"item_trend": trend, "budget_items": items}
    prog = (
        f"const DATA = {json.dumps(data)};\n"
        "const dash = { data: (k) => ({ status: 'ok', data: DATA[k] }), params: () => ("
        f"{json.dumps({'item': param} if param else {})}) }};\n"
        "const trendRows = () => DATA.item_trend;\n"
        + helpers
        + "\nconst r = itemPicked(); process.stdout.write(JSON.stringify({ item: r && r.item, months: itemMonths(r) }));"
    )
    return json.loads(subprocess.run([node, "-e", prog], check=True, capture_output=True, text=True).stdout)


TREND = [
    {"item": "Groceries", "category": "Food", "m": "2026-03", "avg_from": "2026-01", "vs_avg": 9, "flag": False},
    {"item": "Car Maintenance", "category": "Car", "m": "2026-03", "avg_from": "2026-01", "vs_avg": -73, "flag": True},
]
ITEMS = [
    {"m": "2025-12", "canonical": "Groceries", "item": "Grocery", "planned": 700, "actual": 650},
    {"m": "2026-01", "canonical": "Groceries", "item": "Grocery", "planned": 700, "actual": 690},
    {"m": "2026-01", "canonical": "Groceries", "item": "Grocery 2", "planned": 0, "actual": 20},
    {"m": "2026-02", "canonical": "Car Maintenance", "item": "Car", "planned": 60, "actual": 160},
    {"m": "2026-03", "canonical": "Groceries", "item": "Grocery", "planned": 700, "actual": 727},
]


def test_the_first_item_shown_is_the_one_furthest_from_its_average():
    assert _run(TREND, ITEMS)["item"] == "Car Maintenance"


def test_a_picked_item_is_kept_and_an_unknown_one_falls_back():
    assert _run(TREND, ITEMS, "Groceries")["item"] == "Groceries"
    assert _run(TREND, ITEMS, "Gone")["item"] == "Car Maintenance"


def test_months_cover_the_average_merge_renamed_copies_and_fill_empty_months():
    out = _run(TREND, ITEMS, "Groceries")["months"]
    assert [r["m"] for r in out] == ["2026-01", "2026-02", "2026-03"]   # from avg_from, not before
    assert out[0] == {"m": "2026-01", "planned": 700, "spent": 710}       # Grocery and Grocery 2 are one item
    assert out[1] == {"m": "2026-02", "planned": 0, "spent": 0}           # a loaded month with no row is a month of nothing


def test_no_rows_no_pick():
    assert _run([], ITEMS) == {"item": None, "months": []}


def test_the_sentence_judges_only_what_the_detail_table_judges():
    lead = PAGE[PAGE.index("dash.draw('lm-item-lead'"):PAGE.index("dash.draw('lm-item-chart'")]
    assert "r.set_aside ?" in lead and "r.yearly_bill ?" in lead and "is not judged" in lead
    assert "if (r.flag) el.append(' ', HL.stamp('off'))" in lead      # Needs a look, as in Detail
    assert "r.flow === 'income' ? 'brought in'" in lead


def test_the_chart_labels_the_latest_month_and_cases_its_marks():
    chart = PAGE[PAGE.index("dash.draw('lm-item-chart'"):PAGE.index("dash.draw('dt-lm-item'")]
    assert "(rows.length - 1 - i) % every === 0" in chart               # the month the sentence is about
    assert chart.count("'var(--surface-200)'") == 2                    # plan and average keep 3:1 across a bar (DS-COLOR-3)


def test_a_sinking_fund_is_told_by_its_plan_against_its_cost_not_its_month():
    """#318 part 2 on this card: a fund gets no under/over verdict, in the sentence or the table."""
    lead = PAGE[PAGE.index("dash.draw('lm-item-lead'"):PAGE.index("dash.draw('lm-item-chart'")]
    assert "if (r.fund)" in lead and "It is a sinking fund: it costs" in lead and "return; }" in lead
    table = PAGE[PAGE.index("dash.draw('dt-lm-item'"):]
    assert "(r.set_aside || r.yearly_bill || r.fund) ? HL.signed" in table[:600]
    fund = {"item": "Car Repairs", "category": "Car", "m": "2026-03", "avg_from": "2026-01", "vs_avg": -90, "flag": True,
            "fund": True, "need": 60, "planned": 20}
    assert _run([TREND[0], fund], ITEMS)["item"] == "Car Repairs"   # flagged first, ranked by how short its plan is
