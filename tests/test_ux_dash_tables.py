"""The 1.0.0 UX re-check on the dashboard's tables: one name for net kept (207-09), the estimate mark that keeps the Net worth
digits in line (255-99), the Quarter tab's empty state (207-14), and "also a year before" said once when most rows carry it (207-13)."""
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
    assert "className: 'est', textContent: on ? '*' : ''" in PAGE and "f.lastChild.setAttribute('aria-hidden', 'true')" in PAGE
    assert "className: 'visually-hidden', textContent: sr" in PAGE and "', includes balances not entered'" in PAGE   # a screen reader hears the words, not the star
    # #300: the mark covers any balance not entered (an estimated debt or a carried asset), not only an estimated debt
    assert '<p class="note" data-draw="dt-nw-note" data-source="net_worth"></p>' in PAGE and "some(nwGap) ? '* includes a balance not entered for the month" in PAGE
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


def _node(expr: str):
    """Run the page's own quarter helpers in node (skipped where node is not installed)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    parts = []
    for name in ("qWord", "qSeason", "qNotes"):
        m = re.search(rf"^const {name} = .*?;$(?=\n(?:const |//))", PAGE, re.S | re.M)
        assert m, f"{name}() is missing from the dashboard"
        parts.append(m.group(0))
    prog = "\n".join(parts) + f"\nprocess.stdout.write(JSON.stringify({expr}));"
    return json.loads(subprocess.run([node, "-e", prog], check=True, capture_output=True, text=True).stdout)


def _q_season(rows):
    return _node(f"qSeason({json.dumps(rows)})")


def test_also_a_year_before_is_said_once_when_most_rows_carry_it():
    """207-13: on half the rows or more the stamp moves to one sentence under the table; on fewer it stays on its rows.
    UX review (DS-WORD-4): the count reads as words, with no doubled "of"."""
    also, plain, new = {"also_last_year": True}, {"also_last_year": False}, {"new": True, "also_last_year": True}
    assert _q_season([also] * 5 + [plain]) == {"stamp": False, "note": "Five of the six moves also happened a year before: seasons or yearly bills, not new habits."}
    assert _q_season([also] * 3) == {"stamp": False, "note": "All three moves also happened a year before: seasons or yearly bills, not new habits."}
    assert _q_season([also]) == {"stamp": False, "note": "This move also happened a year before: a season or a yearly bill, not a new habit."}
    assert _q_season([also] * 11 + [plain]) == {"stamp": False, "note": "11 of the 12 moves also happened a year before: seasons or yearly bills, not new habits."}
    assert _q_season([also, plain, plain]) == {"stamp": True, "note": ""}
    assert _q_season([new, new, also]) == {"stamp": True, "note": ""}   # a new line says "new this quarter", not "also a year before"
    assert _q_season([]) == {"stamp": True, "note": ""}
    assert " of these moves" not in PAGE
    for key in ("prev", "ago"):
        assert f'<p class="note" data-draw="q-movers-{key}-note" data-source="quarter_review"></p>' in PAGE


def test_one_name_for_a_move_that_happened_a_year_before():
    """UX review (DS-WORD-3): key, stamp and note all say "a year before"; the key line shows only while a row is stamped."""
    assert "also last year" not in PAGE
    assert '<li id="q-also-key"><span><span class="muted">also a year before</span>: the same move happened a year before' in PAGE
    assert "x.also_last_year && stamp ? 'also a year before' : ''" in PAGE
    assert "k.hidden = !qStamped();" in PAGE


def test_a_movers_row_keeps_its_notes_under_the_name_so_change_stays_in_view():
    """UX review (judgement, now DS-TABLE-2): at 390 px the Change column was cut off by a second line in its cell. The notes
    go under the category name; the set-apart mark is skipped when the name already says savings or debt (DS-WORD-4)."""
    assert _node("qNotes({category: 'Savings', also_last_year: true}, true, true)") == "also a year before"
    assert _node("qNotes({category: 'Car loan'}, true, true)") == "debt or savings"
    assert _node("qNotes({category: 'Pets', new: true, also_last_year: true}, true, true)") == "debt or savings · new this quarter"
    assert _node("qNotes({category: 'Groceries', also_last_year: true}, false, false)") == ""
    draw = PAGE[PAGE.index("const qMovers = "):PAGE.index("const qMoversNote = ")]
    assert "if (!i && note)" in draw and "i === 3 && note" not in draw and "(debt or savings)" not in PAGE
    assert PAGE.count('<div class="tbl short movers" role="region"') == 3   # the quarter's two, and the year's
    phone = CSS[CSS.index("@media (max-width: 820px)"):]
    assert "#dash-root.hl .tbl.movers th, #dash-root.hl .tbl.movers td { padding-inline: var(--space-1); }" in phone
    assert "#dash-root.hl .tbl.movers thead th, #dash-root.hl .tbl.movers tbody th { white-space: normal; overflow-wrap: anywhere; }" in phone


def test_net_kept_is_one_name_on_every_tab():
    """UX review (DS-WORD-3): the Overview's "How to read this" texts say net kept, as the Position tab does."""
    assert "Net kept is income minus living spend minus debt payments." in PAGE and "Net is income minus" not in PAGE
    assert "the month’s net kept." in PAGE
