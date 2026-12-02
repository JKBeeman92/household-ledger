"""The mobile layout pass (issue #24) is CSS; these guard its load-bearing rules and the token-only colour rule."""
from __future__ import annotations
import re

from conftest import ROOT

CSS = (ROOT / "app" / "web" / "static" / "app.css").read_text()


def phone_block() -> str:
    m = re.search(r"@media \(max-width: 820px\) \{(.*?)\n\}\n@media", CSS, re.S)
    assert m, "no phone breakpoint in app.css"
    return m.group(1)


def test_tabs_scroll_and_tap_targets():
    b = phone_block()
    assert re.search(r"\.tabs \{[^}]*flex-wrap: nowrap;[^}]*overflow-x: auto", b)
    assert "min-height: 44px" in b


def test_year_tables_keep_first_column():
    assert re.search(r"\.tbl th:first-child, #dash-root\.hl \.tbl td:first-child \{[^}]*position: sticky; left: 0", phone_block())


def test_radars_stack_on_phones():
    assert re.search(r"max-width: 600px\) \{[^}]*\.radars[^}]*grid-template-columns: (?:minmax\(0, )?1fr", CSS, re.S)


def test_no_hex_colours_in_app_css():
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b(?![-\w])", re.sub(r"#dash-root|#theme-toggle", "", CSS))


def test_page_is_scalable_viewport(client, reset_db):
    assert "width=device-width, initial-scale=1" in client.get("/").text


def test_settings_editor_tables_scroll_inside_their_panel():
    # grid items must be allowed to shrink below their min-content width (else a wide table widens the panel and the page),
    # and a table is the containing block for its visually-hidden .sr labels so a scrolled table cannot widen the page either
    assert re.search(r"\.stack > \* \{ min-width: 0; \}", CSS)
    assert re.search(r"table\.plain \{ position: relative; \}", CSS)
    assert re.search(r"\.tablewrap \{[^}]*overflow-x: auto", CSS)


def test_stacked_grids_let_a_wide_table_scroll_in_its_box():
    """The #147 UX review: a 1fr track grows to a table's min-content and scrolls the whole page at 390px; minmax(0, 1fr) does not."""
    assert re.search(r"max-width: 600px\) \{[^}]*\.grid[^}]*grid-template-columns: minmax\(0, 1fr\)", CSS, re.S)


def test_the_balances_table_fits_a_phone_with_its_status_in_view():
    """Release ux-critique (DS-TABLE-2): Balances at the latest month-end has four columns, so it fits at 390 px. Its cells wrap and
    the name column is not cut at 11rem, so Status (Estimated, Carried: what the household is told to confirm) is never off-screen;
    the not-in-net-worth note and the account's type go on a second line, and Kind and Status, words, sit left (DS-TABLE-1)."""
    b = phone_block()
    assert re.search(r"\.tbl\.balances th, #dash-root\.hl \.tbl\.balances td \{[^}]*white-space: normal;[^}]*overflow-wrap: anywhere", b)
    assert re.search(r"\.tbl\.balances td:first-child \{ max-width: none; overflow: visible; \}", b)
    assert ".hl .tbl.balances th:nth-child(4), .hl .tbl.balances td:nth-child(4) { text-align: left; }" in CSS
    page = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
    assert '<div class="tbl short balances" role="region" tabindex="0" aria-labelledby="balances-table"><table class="words2">' in page
    draw = page[page.index("dash.draw('balances-latest'"):]
    draw = draw[:draw.index("\n// Debts")]
    assert "two(r.account, r.in_net_worth ? '' : 'not in net worth')" in draw and "two(r.kind, r.type)" in draw and "(not in net worth)" not in draw
