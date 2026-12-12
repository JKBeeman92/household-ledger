"""From a figure to the ledger rows behind it (#331): /export/ledger.csv filtered to one item or category and a budget month (or a
span), linked from the dashboard's figures. The page itself never shows a ledger row, and the rows reach only a signed-in browser."""
from __future__ import annotations
import csv, io

from conftest import GOLDEN, ROOT, upload_files
from test_export import auth_on  # noqa: F401

PAGE = (ROOT / "app/web/templates/dashboard.html").read_text()


def _rows(client, q):
    r = client.get("/export/ledger.csv?" + q)
    assert r.status_code == 200, r.text
    return r, list(csv.DictReader(io.StringIO(r.text)))


def test_the_rows_behind_one_item_or_category_and_month(client, reset_db):
    upload_files(client, GOLDEN / "exports")
    _, every = _rows(client, "")
    month = max(r["BudgetMonth"] for r in every)
    item = next(r["CanonicalItem"] for r in every if r["BudgetMonth"] == month and r["Flow"] == "expense")
    r, rows = _rows(client, f"item={item}&m={month}")
    assert rows and rows == [x for x in every if x["CanonicalItem"] == item and x["BudgetMonth"] == month]
    assert r.headers["content-disposition"] == f'attachment; filename="ledger-{item.lower().replace(" ", "-")}-{month}.csv"'
    cat = rows[0]["Category"]
    _, by_cat = _rows(client, f"category={cat}&m={month}")
    assert by_cat == [x for x in every if x["Category"] == cat and x["BudgetMonth"] == month]
    first = min(r["BudgetMonth"] for r in every)
    _, span = _rows(client, f"item={item}&from={first}&to={month}")
    assert span == [x for x in every if x["CanonicalItem"] == item]


def test_a_bad_filter_is_refused_and_the_whole_ledger_is_unchanged(client, reset_db):
    for q in ("item=a&category=b", "m=2026-6", "m=2026-06&from=2026-01", "from=June"):
        assert client.get("/export/ledger.csv?" + q).status_code == 400, q
    r = client.get("/export/ledger.csv")
    assert r.status_code == 200 and 'filename="ledger.csv"' in r.headers["content-disposition"]


def test_the_filtered_rows_need_a_signed_in_browser(client, reset_db, auth_on):  # noqa: F811
    r = client.get("/export/ledger.csv?category=Food&m=2025-01", follow_redirects=False)
    assert r.status_code in (303, 307)


def test_the_dashboard_links_its_figures_and_shows_no_row():
    assert "HL.rowsLink = (what, name, from, to = from, label)" in PAGE and "a.setAttribute('download', '')" in PAGE
    assert "HL.rowsNote(tr.cells[0], r.actual, 'category', r.category, lm)" in PAGE   # Detail, By category: last month, under the name
    assert "HL.rowsNote(name, r.spent, 'item', r.item, r.m)" in PAGE                  # Detail, Items against their average
    assert "HL.rowsNote(tb.rows[i].cells[0], d.spent, 'item', r.item, d.m)" in PAGE and "HL.rowsLink('item', r.item, r.avg_from, r.m," in PAGE
    assert "if (Math.abs(Number(spent) || 0) < 0.5) return;" in PAGE                  # nothing spent: no link to an empty file
    assert "'Ledger rows (CSV)'" in PAGE and "`Ledger rows (CSV) behind ${name}, ${span}`" in PAGE   # the visible words lead the name
    assert "dash.data('ledger')" not in PAGE                                   # still no ledger rows on the page
