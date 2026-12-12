"""Sort and filter on the dashboard's longer tables (#332), as the Settings grids have them: a sort button in each head cell of a
table marked data-sortable (app/web/static/sort-table.js) and a filter box over the longest (filter-table.js), both kept through a
redraw."""
from __future__ import annotations
import json, re, subprocess

import pytest

from conftest import ROOT, SAMPLE
from test_pass_through import _node_ok, server  # noqa: F401  (the app in a process of its own)

PAGE = (ROOT / "app/web/templates/dashboard.html").read_text()
SORTED = ("lm_cats", "lm_items", "cat_pivot", "item_pivot", "recurring", "reconciliation", "verify")


def test_the_longer_tables_sort_and_the_longest_filter():
    for src in SORTED:
        assert re.search(rf'<table[^>]*data-source="{src}"[^>]*data-sortable', PAGE), src
    assert '<table id="lm-trend-table" data-list="unbounded" data-sortable>' in PAGE
    for table, one in (("lm-trend-table", "item"), ("recurring-rows", "recurring cost"), ("verify-rows", "unverified inflow")):
        m = re.search(rf'<input type="search" id="([\w-]+)" data-filter-table="{table}" data-filter-hide data-filter-one="{one}"[^>]*aria-describedby="([\w-]+)"', PAGE)
        assert m and f'<label for="{m.group(1)}">' in PAGE and f'id="{m.group(2)}" aria-live="polite"' in PAGE, table
    assert "static_url('sort-table.js') }}\" defer" in PAGE and "static_url('filter-table.js') }}\" defer" in PAGE


def test_a_month_sorts_by_its_date_not_its_name():
    assert "td.dataset.v = r[m]" in PAGE and PAGE.count("td.dataset.v = r.m; return HL.mo(r.m);") == 2   # recurring, reconciliation, verify


@pytest.fixture
def built_sample(client, reset_db):
    from pipeline import import_exports
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    client.post("/rebuild")
    assert client.get("/api/build").json()["state"] == "ok"


@pytest.mark.skipif(not _node_ok(), reason="node with playwright is not installed")
@pytest.mark.parametrize("width,theme", [(390, "light"), (1280, "dark")])
def test_sorting_and_filtering_in_a_browser(server, built_sample, width, theme):  # noqa: F811
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "sort_harness.js"), server, json.dumps({"width": width, "theme": theme})],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    o = json.loads(p.stdout)
    assert o["errors"] == [] and not o["sideways"]
    assert all(o["heads"]) and len(o["heads"]) == 6
    if width == 390:
        assert all(h >= 44 for h in o["heights"]), o["heights"]   # DS-LAYOUT-2
    def num(s):
        return None if s in ("covered",) else float(s.replace("−", "-").replace("$", "").replace(",", "").replace(" short", ""))
    asc = [num(s) for s in o["asc"] if not s.endswith("short") and s != "covered"]
    assert o["ascSort"] == "ascending" and asc == sorted(asc) and o["descSort"] == "descending"
    assert o["thirdSort"] is None and o["third"][0] == "Household Supplies"   # a third press gives back the drawn order: flagged first
    assert o["names"] == sorted(o["names"], key=str.lower)
    assert o["emptyTable"] == 0   # a table with nothing to order has no sort buttons
    assert o["filtered"] == ["Eating Out", "Groceries"] and re.fullmatch(r"Showing 2 of \d+ items\.", o["said"])
    assert o["redrawn"] == o["filtered"] and all(o["headAfter"])   # a redraw keeps the filter, the sort and the buttons
    firsts = [f for f in o["firsts"] if f]
    assert firsts == sorted(firsts) and firsts
    totals = [float(t.replace("$", "").replace(",", "")) for t in o["totals"]]
    assert totals == sorted(totals, reverse=True)
