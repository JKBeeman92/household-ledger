"""The 1.0.0 UX re-check on the dashboard's tables: one name for net kept (207-09), the estimate mark that keeps the Net worth
digits in line (255-99), the Quarter tab's empty state (207-14), and "also last year" said once when most rows carry it (207-13)."""
from __future__ import annotations
import json
import re
import shutil
import subprocess

import pytest

from conftest import ROOT

PAGE = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text(encoding="utf-8")
CSS = (ROOT / "app" / "web" / "static" / "app.css").read_text(encoding="utf-8")


def test_the_year_by_year_heads_use_the_names_the_rest_of_the_page_uses():
    """207-09 (DS-WORD-3): the tab's chart and the Overview tile say Net kept and Living spend, so the table does too."""
    head = PAGE[PAGE.index('data-row-key="y"'):PAGE.index('<tbody data-draw="yearly">')]
    names = re.findall(r'<th data-field="[a-z_]+">([^<]+)</th>', head)
    assert names == ["Year", "Months", "Income", "Living spend", "Debt payments", "Net kept", "Savings rate", "Savings rate incl. pre-tax saving",
                     "Income (real)", "Living spend (real)", "Net kept (real)"]
    assert "Debt paid" not in PAGE and "savings rate is net kept ÷ income" in PAGE


def test_the_net_worth_figures_keep_their_digits_in_line():
    """255-99 (DS-TYPE-3): no suffix on one row; every cell ends in the same slot, and one note under the table explains the mark."""
    assert "' (est.)'" not in PAGE and "(r) => nwCell(r)," in PAGE
    assert "className: 'est', textContent: r.estimated ? '*' : ''" in PAGE and "f.lastChild.setAttribute('aria-hidden', 'true')" in PAGE
    assert "className: 'visually-hidden', textContent: ', estimated'" in PAGE   # a screen reader hears the word, not the star
    assert '<p class="note" data-draw="dt-nw-note" data-source="net_worth"></p>' in PAGE and "some((r) => r.estimated) ? '* includes an estimated debt balance' : ''" in PAGE
    assert '.hl .card .note[data-draw$="-note"]:empty { display: none; }' in CSS.replace('.hl .card .note[data-draw$="-since"]:empty, ', '')   # the shim draws nothing hidden, so an empty note is collapsed instead
    assert re.search(r"\.hl td \.est \{ display: inline-block; width: [\d.]+ch;", CSS)
    assert "if (v instanceof Node) td.replaceChildren(v); else td.textContent" in PAGE   # fillTable takes a node as well as text


def test_the_quarter_tab_with_no_quarter_shows_only_its_sentence_and_button():
    """207-14 (DS-EMPTY-1): the three cards that need a quarter are hidden until there is one."""
    for card in ("q-compare-card", "q-movers-card", "q-next-card"):
        assert f'<div class="card" id="{card}">' in PAGE
    assert "for (const id of ['q-compare-card', 'q-movers-card', 'q-next-card']) document.getElementById(id).hidden = !r;" in PAGE
    intro = PAGE[PAGE.index("dash.draw('q-intro'"):PAGE.index("dash.draw('q-head-this'")]
    assert intro.index(".hidden = !r") < intro.index("if (!r)") and "Go to Close a month" in intro


def _q_season(rows):
    """Run the page's own qSeason() in node (skipped where node is not installed)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    m = re.search(r"^const qSeason = .*?\}; \};$", PAGE, re.S | re.M)
    assert m, "qSeason() is missing from the dashboard"
    prog = m.group(0) + f"\nprocess.stdout.write(JSON.stringify(qSeason({json.dumps(rows)})));"
    return json.loads(subprocess.run([node, "-e", prog], check=True, capture_output=True, text=True).stdout)


def test_also_last_year_is_said_once_when_most_rows_carry_it():
    """207-13: on half the rows or more the stamp moves to one sentence under the table; on fewer it stays on its rows."""
    also, plain, new = {"also_last_year": True}, {"also_last_year": False}, {"new": True, "also_last_year": True}
    assert _q_season([also] * 5 + [plain]) == {"stamp": False, "note": "5 of 6 of these moves also happened a year before: seasons or yearly bills, not new habits."}
    assert _q_season([also] * 3) == {"stamp": False, "note": "All 3 of these moves also happened a year before: seasons or yearly bills, not new habits."}
    assert _q_season([also]) == {"stamp": False, "note": "This move also happened a year before: a season or a yearly bill, not a new habit."}
    assert _q_season([also, plain, plain]) == {"stamp": True, "note": ""}
    assert _q_season([new, new, also]) == {"stamp": True, "note": ""}   # a new line says "new this quarter", not "also last year"
    assert _q_season([]) == {"stamp": True, "note": ""}
    assert "x.also_last_year && season.stamp ? 'also last year' : ''" in PAGE
    for key in ("prev", "ago"):
        assert f'<p class="note" data-draw="q-movers-{key}-note" data-source="quarter_review"></p>' in PAGE
