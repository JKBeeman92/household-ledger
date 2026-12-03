"""Dashboard period filter (issue #116): one range for every timeline, resolved against the loaded months. Behaviour (presets,
disabled ones, URL and reload) is checked in a real browser in the PR; these guard the wiring it depends on."""
from __future__ import annotations
import re

from conftest import ROOT

SRC = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
TIMELINES = ["monthly", "employer", "goal-lines", "annual", "net", "cat-stack", "debts", "slush", "earner", "payer"]
UNFILTERED = ["t-inc-n", "lm-var", "lm-cats", "lm-review", "goal-table", "cat-pivot", "yearly"]


def _draw_body(name: str) -> str:
    i = SRC.index(f"dash.draw('{name}'")
    return SRC[i:SRC.index("\ndash.draw(", i + 1)] if "\ndash.draw(" in SRC[i + 1:] else SRC[i:]


def test_every_timeline_reads_through_the_range():
    for name in TIMELINES:
        body = _draw_body(name)[:600]
        assert "HL.rd(" in body, f"{name} draws every month regardless of the period"


def test_tiles_last_month_and_tables_are_not_filtered():
    for name in UNFILTERED:
        if f"dash.draw('{name}'" in SRC:
            assert "HL.rd(" not in _draw_body(name)[:400], f"{name} should show its own fixed period"


def test_control_is_labelled_and_announces_the_period(client, reset_db):
    html = client.get("/").text
    assert re.search(r'<label for="range-pick">Period</label>\s*<select id="range-pick">', html)
    assert 'id="range-status" class="range-status" role="status" aria-live="polite"' in html
    assert "URLSearchParams(location.search).get('range')" in html   # a view can be linked


def test_presets_cover_the_requested_periods():
    for key, label in [("all", "All time"), ("12m", "Last 12 months"), ("ytd", "This year"), ("ly", "Last year"), ("5y", "Last 5 years")]:
        assert f"['{key}', '{label}']" in SRC
    assert "since:" in SRC and "custom:" in SRC


def test_more_is_better_for_income_giving_and_debt_and_savings_are_never_good_for_falling_short():
    """Last month colours: a shortfall on giving or debt is not "under budget, good" (issue #121). A savings group's envelope is not
    judged either way (#300): what it does not move out stays set aside, so under plan is neither good nor a shortfall."""
    assert "dash.calc('lm_cats', { inputs: ['budget_items', 'goal_config']" in SRC
    assert "const want_more = flow === 'income' || flow === 'debt' || giveCats.has(c);" in SRC
    assert "const set_aside = budget_items.some((r) => r.category === c && saveGroups.has(r.group));" in SRC
    assert "HL.tone = (r, gap) => r.set_aside || Math.abs(gap) < 0.5 ? 'neutral' : ((r.want_more ? gap > 0 : gap < 0) ? 'good' : 'off');" in SRC


def test_people_charts_avoid_the_good_and_bad_hues_and_shared_spend_is_a_caption():
    assert "r.role === 'payer' && r.who !== 'Household'" in SRC and 'data-draw="payer-shared"' in SRC
    # the people stacks and their legends start at slot 3; a person given a colour keeps it instead (#132, dash.colorFor's skip)
    assert SRC.count("skip: 2, dimension: 'person' }") == 2
    assert "HL.legend(el, payerOrder, { skip: 2, dimension: 'person', chart: 'payer' })" in SRC and "HL.legend(el, earnerOrder, { skip: 2, dimension: 'person', chart: 'earner' })" in SRC


def test_the_period_note_sits_under_the_picker_and_says_the_tiles_keep_twelve_months():
    """#300 (layperson-1, DS-TILE-1): the tiles are not filtered by design; the note saying so is read where the picker is."""
    picker = SRC.index('<select id="range-pick">')
    assert SRC.index('id="range-status"') > picker and SRC.index('id="range-status"') < SRC.index('class="tabs"')
    assert "The tiles always show the last 12 months" in SRC


def test_year_views_say_they_show_whole_years_and_this_year_follows_the_budget_year():
    """#300 (auditor-8): a year-grain view under a period says it shows the whole years overlapping it; This year and Last year start
    at the household's year_start_month, as the Quarter tab's year does."""
    assert SRC.count('data-draw="yr-scope"') >= 6 and "the years that overlap the period" in SRC
    assert "key === 'ytd') from = yStart(last)" in SRC and "yearOf(last) + '-01'" not in SRC


CSS = (ROOT / "app" / "web" / "static" / "app.css").read_text()


def test_year_tables_wrap_their_heads_so_change_is_in_view_at_390():
    """#300 (ux-critique, DS-TABLE-2): both four-column year tables use the compact .movers treatment."""
    assert 'class="tbl movers" role="region" tabindex="0" aria-labelledby="q-year"' in SRC
    assert 'class="tbl short movers" role="region" tabindex="0" aria-labelledby="y-movers-h"' in SRC


def test_custom_range_selects_are_44px_and_take_their_own_row_on_the_phone():
    """#300 (ux-critique, DS-LAYOUT-2): From and To are 44 px tall and the range wraps instead of widening the page."""
    assert "#range-custom select { min-height: 44px" in CSS
    assert ".range:has(#range-custom:not([hidden])) { grid-column: 1 / -1; flex-wrap: wrap; }" in CSS


def test_price_index_source_column_wraps_and_reads_left():
    """#300 (ux-critique, DS-TABLE-2): the longer Source labels wrap rather than clip at 390 px."""
    assert '<table class="cpi-src"' in SRC and "table.cpi-src td:nth-child(3)" in CSS
