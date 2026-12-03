"""#300 (UI chain, 6 of 8): the phone tab strip, the chosen tab in view, chart help and empty states, no-script fallbacks, the
masthead and tiles saying things once, the graticule's reach, and the currency mark on money fields. Source checks where a test can
see the page's own text; the server's routes and filters through the client."""
from __future__ import annotations
import re

from conftest import ROOT

DASH = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
BASE = (ROOT / "app" / "web" / "templates" / "base.html").read_text()
CSS = (ROOT / "app" / "web" / "static" / "app.css").read_text()


def test_the_tab_strip_fades_where_more_tabs_hide():
    # layperson-2: a wide fade on the edge that has more (set by base.html's data-more); not a second row, so the first screen keeps its height
    for edge in ("end", "start", "both"):
        assert re.search(rf'#dash-root\.hl \.tabs\[data-more="{edge}"\] \{{ mask-image: [^}}]*48px', CSS), edge
    assert "dataset.more" in BASE


def test_showing_a_tab_scrolls_the_tab_row_and_only_the_row():
    # eng-frontend-3: the row's scrollLeft moves (DS-NAV-6: scrollIntoView would take the page from the #fragment)
    body = DASH[DASH.index("const showTab = (name) =>"):DASH.index("tabs.forEach((b) => b.addEventListener('click'")]
    assert "row.scrollLeft +=" in body and ".scrollIntoView(" not in body


def test_the_main_charts_help_describes_lines_not_a_ring_of_months():
    # layperson-6
    assert "<p>Each ring is a month." not in DASH
    assert "<p>Each line has a ring for every month. The gap between the income line and the spend plus debt line" in DASH


def test_charts_with_no_rows_draw_their_empty_state():
    # eng-frontend-5: the two draws that threw, and the stacked chart that drew a $1 axis
    assert "if (!rows.length) { HL.empty(el, 'Income and outgo show here once a month is loaded." in DASH
    assert "if (!xs.length) { empty(el," in DASH
    for draw in ("dash.draw('net', (el) => {", "const keys = ['income', 'spend', 'debt'], names = ["):   # the yearly bars and net kept by year drew a NaN zero line
        i = DASH.index(draw); assert "if (!rows.length) { HL.empty(el, 'Each year shows here" in DASH[max(0, i - 200):i + 600], draw
    assert re.search(r"const lmName = \(\) => \{[^\n]*\^\\d\{4\}-\\d\{2\}/\.test", DASH)


def test_the_dashboard_explains_itself_without_script_and_the_theme_follows_the_os(client, reset_db):
    # eng-frontend-4
    assert re.search(r"<noscript><p class=\"note\">The dashboard draws its figures with JavaScript", DASH)
    assert '<noscript><link rel="stylesheet" href="/brand/theme-os.css"></noscript>' in BASE and "theme_mode" not in BASE
    css = client.get("/brand/theme-os.css")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css")
    assert css.text.startswith("@media (prefers-color-scheme: light) { :root:not([data-theme]) { color-scheme: light;")
    assert "--surface-100: #efe9d8" in css.text and "--series-3:" in css.text   # the shipped kit's day tokens
    # the marks follow only without script: with it, night mode under a light OS also has no data-theme and keeps the night mark
    assert ":root:not([data-theme]) .mark-day { display: inline-block !important; }" in css.text and ".mark-day" not in CSS.split(".mark-day { display: none !important; }")[0]


def test_the_masthead_and_tiles_say_things_once():
    # ux-marketing-12: the household's name in the eyebrow is for a phone, where the header leaves it out; the no-prior-year line is one note
    assert '<span class="hh-name">' in DASH and "household.name or 'Household'" not in DASH
    assert re.search(r"@media \(min-width: 601px\) \{ #dash-root \.eyebrow \.hh-name \{ display: none; \} \}", CSS)
    assert 'data-draw="tiles-note"' in DASH and "no full year before to compare (" not in DASH
    # the note is for a short history only; with a full year before, a tile whose change is missing (no debt that year) says so itself
    assert "el.textContent = r && n != null && n < 12 ?" in DASH and "n >= 12 ? 'none the year before to compare'" in DASH


def test_the_graticule_runs_to_the_foot_of_a_short_page():
    # ux-marketing-13
    assert re.search(r"\nbody \{ min-height: 100vh; min-height: 100dvh; background-image: linear-gradient\(var\(--graticule\)", CSS)


def test_a_money_field_in_the_balances_form_shows_the_currency(client, reset_db):
    # ux-marketing-15: the mark is beside the field, not in its value
    from app import web_helpers
    assert web_helpers.templates.env.get_template("_balances.html").render
    src = (ROOT / "app" / "web" / "templates" / "_balances.html").read_text()
    assert '<span class="money-in" style="--cur-w: {{ cur|length }}"><span class="cur" aria-hidden="true">{{ cur }}</span><input id="bal-' in src
    assert "var(--cur-w, 1)" in CSS   # a wider mark (CHF, kr) widens the field's left padding, so it never sits over the figure
    tpl = web_helpers.templates.env.from_string("{{ currency_symbol() }}")
    assert tpl.render(fmt={"currency": "USD", "locale": "en-US"}) == "$"
    assert tpl.render(fmt={"currency": "EUR", "locale": "de-DE"}) == "€"


def test_a_tab_inside_the_edge_fade_counts_as_off_screen():
    # ux-critique: the selected tab (and its focus ring) must not sit under the 48px mask, in the dashboard's row or the top bar's
    body = DASH[DASH.index("const showTab = (name) =>"):DASH.index("tabs.forEach((b) => b.addEventListener('click'")]
    assert "n.left + m" in body and "n.right - m" in body and "paddingLeft" not in body
    shell = BASE[BASE.index("const showCurrent"):BASE.index("let lastWidth")]
    assert "n.left + m" in shell and "n.right - m" in shell and "paddingLeft" not in shell
    assert re.search(r"\.topbar nav, #dash-root\.hl \.tabs \{ scroll-padding-inline: 48px", CSS)
