"""The 0.9.0 release-wide UX review (ux-critique run wf_cfde9d5b-1a1), the dashboard and check-in half: the check-in's look ahead and
year in short sentences (DS-WORD-4), the per-person rules in plain words (DS-WORD-4), unmapped items said one way on the check-in and on
Close a month, with the ledger waiting on them (DS-WORD-3), and on the dashboard one minus and one signed formatter (DS-WORD-6), named
Change columns, budget months (DS-MONTH-1), a chip filter that matches nothing saying so, and an unavailable window that says why."""
from __future__ import annotations
import json, re, subprocess

import pytest

from conftest import GOLDEN, ROOT, SAMPLE, upload_files
from test_appearance import browser, sample, server   # noqa: F401  (fixtures: the app in a process, the sample loaded)
from app import db

PAGE = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
SHIM = (ROOT / "app" / "web" / "static" / "dash-shim.js").read_text()
CHECKIN = ROOT / "app" / "web" / "templates" / "checkin"


# ------------------------------------------------------------------ the check-in and Close a month, as served

def test_unmapped_items_read_the_same_on_the_check_in_and_on_close_a_month(client, reset_db):
    """across 2 (DS-WORD-3): both say the item has no Item mapping row, so the ledger could not be built; both say "add" the rows; the
    check-in's names sit behind a count (low 30, AGENTS.md "Long lists") and its link names what it does."""
    upload_files(client, GOLDEN / "exports")
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM item_mapping WHERE item='Electric'"); conn.commit()
    client.post("/rebuild")
    said = "has no Item mapping row, so the ledger could not be built."
    books = client.get("/checkin/2025-04").text
    assert f'<p id="books-unmapped">1 item in the exports {said} <a href="/upload#unmapped-panel">Add Item mapping rows on Close a month</a>, and the ledger is rebuilt.</p>' in books
    assert re.search(r'<details open><summary>Show the 1 item</summary><ul data-list="unbounded"><li>Electric</li></ul></details>', books)
    assert "Map them" not in books and "without an Item mapping row" not in books
    upload = client.get("/upload").text
    assert "<h2>Unmapped items: add Item mapping rows</h2>" in upload and f"1 item in the exports {said}" in upload
    assert ">Add to Item mapping and rebuild</button>" in upload   # the one verb on both pages


def test_a_long_unmapped_list_on_the_check_in_is_behind_a_closed_count():
    src = (CHECKIN / "_books.html").read_text()
    assert '<details {% if n <= 8 %}open{% endif %}><summary>Show the {{ n }} item' in src and '<ul data-list="unbounded">' in src
    assert "|join(', ')" not in src   # no longer a sentence that grows with the data


def test_the_check_in_names_the_per_person_rules_in_plain_words():
    """across 1 (DS-WORD-4): the earner and payer rules by what they do; the keys stay inside the JSON editor. The dashboard's Income by
    earner card says it the same way."""
    src = (CHECKIN / "_standing.html").read_text()
    assert "Earned comes from the earner rule: which income items are each person's." in src
    assert "Own envelopes come from the payer rules: which items, or items whose names start a certain way, are each person's spending." in src
    for key in ("income_by_person", "payer_prefix_by_person", "payer_items_by_person"):
        assert key not in src and key not in PAGE


def test_the_check_in_reads_in_short_sentences_on_the_sample(client, reset_db):
    """confirmed 5 (DS-WORD-4): the look ahead says the pace in one sentence, the last three beside it; low 31: net worth's split is on
    its own line, each part said once; low 32: a quarter change that rounds to nothing reads "no change", as Where we stand says it."""
    reset_db(SAMPLE)
    upload_files(client, SAMPLE)
    page = client.get("/checkin/2026-06").text
    assert '<p class="muted">Estimates, if the household keeps its pace: not a plan. Net kept a month averages <span class="nowrap">+$' in page
    assert re.search(r'</span> over the last 12 budget months \(<span class="nowrap">[+−]\$[\d,]+</span> over the last three\)\.', page)
    assert "the average net kept a month, over" not in page
    # #300: the sample's June balances are not entered, so what happened is held back; what you did is said on its own
    assert re.search(r'What you did, <span class="nowrap">\+\$[\d,]+</span>: income less living spend, what the household kept and paid down\.</span>', page) and "What happened," not in page
    assert "(you did " not in page
    assert re.search(r'<tr><th scope="row">Debt payments</th><td class="num">\$275</td>\s*<td class="num">no change</td>\s*<td class="num">no change</td></tr>', page)
    assert '<td class="num">$0' not in page


def test_the_year_in_review_says_its_pace_the_same_way():
    src = (CHECKIN / "_year_review.html").read_text()
    # #237: the pace estimate is the quarter step's, in full; the year says its 12-month line and links there
    assert '<a href="#step-quarter/quarter-pace">The quarter step</a> has the estimate in full.' in src
    assert "window_months" not in src and "not a plan" not in src and "at its pace, the average" not in src
    assert 'id="quarter-pace" tabindex="-1"' in (CHECKIN / "_quarter.html").read_text()


# ------------------------------------------------------------------ the dashboard's source

def test_the_dashboard_has_one_minus_and_one_signed_formatter():
    """lows 6 and 7 (DS-WORD-6): dash.fmt writes U+2212, as app/formatting.py does, so an axis, a figure and a change read alike; a change
    is signed by dash.fmt.signed0 (no sign when it rounds to nothing, low 5), a rate's change in points by dash.fmt.dec(1, true) (low 2)."""
    assert "const fixed = (f) => (v) => f.format(v).replace(/-/g, '\\u2212');" in SHIM
    assert "signed0: fixed(cur({ minimumFractionDigits: 0, maximumFractionDigits: 0, signDisplay: 'exceptZero' }))" in SHIM
    assert "HL.signed = (v) => (v == null ? '—' : dash.fmt.signed0(v));" in PAGE and "HL.points = (d) => dash.fmt.dec(1, true)(d * 100);" in PAGE
    assert "(v > 0 ? '+' : v < 0 ? '−' : '') + HL.usd0(Math.abs(v))" not in PAGE and ".toFixed(1) + ' points'" not in PAGE
    assert "Math.abs(d * 100).toFixed(1)" not in PAGE
    # no sign built by hand on a money figure or a percent: each goes through dash.fmt (the review of this branch, finding 1)
    assert "? '+' : '−') + HL.usd0" not in PAGE and "? '+' : '−') + HL.esc" not in PAGE and "'−' : ''}${dash.fmt.pct(0)" not in PAGE
    assert "pct: (n, signed) => fixed(nf({ style: 'percent', minimumFractionDigits: n, maximumFractionDigits: n, signDisplay: signed ? 'exceptZero' : 'auto' }))" in SHIM


def test_the_quarter_names_each_change_column_and_keeps_the_key_line_whole():
    """low 8 (DS-A11Y-2): each Change header says which quarter it is against; low 9: the key line is one flex item."""
    assert '<th scope="col" class="num">Change</th>' not in PAGE[PAGE.index('id="q-compare"'):PAGE.index('data-draw="q-compare" data-source')]
    assert "dash.draw('q-head-prev-ch'" in PAGE and "dash.draw('q-head-ago-ch'" in PAGE
    assert "<li id=\"q-also-key\"><span><span class=\"muted\">also a year before</span>: the same move happened a year before" in PAGE   # styled as the cell (207-13)


def test_the_look_ahead_inputs_are_short_rows_and_freed_is_defined_once_in_each_card():
    """#240 (DS-WORD-4), checked in the source so CI covers it: the browser test in test_before_after.py is skipped there (no node).
    Each horizon is its own short dt/dd rows, the old one-line formula is gone, and both "How it is worked out" paragraphs (Last month
    and Quarter) define "freed" once."""
    draw = PAGE[PAGE.index("dash.draw('ahead-inputs'"):PAGE.index("dash.draw('lm-payoff-empty'")]
    for label in ("kept", "freed", "paid down", "growth", "net worth"):
        assert f"add(`In ${{r.h}} months, {label}`" in draw, label
    assert "debts paid down ${" not in PAGE and "'; growth '" not in PAGE and "; net worth ${" not in PAGE
    freed = "Freed is a debt's monthly payment once that debt is paid off"
    assert PAGE.count(freed) == 2
    hows = re.findall(r'<details class="how"><summary>How it is worked out</summary><p>(.*?)</p><dl class="dti" data-draw="ahead-inputs"', PAGE)
    assert len(hows) == 2 and all(h.count(freed) == 1 for h in hows)


def test_the_look_ahead_how_text_is_short_sentences_with_the_definitions_first():
    """#240 UX review (DS-WORD-4): "How it is worked out" was one ~55-word sentence before the definitions. Now the definitions the
    rows use come first, and every sentence is short, in both cards (Last month and Quarter)."""
    hows = re.findall(r'<details class="how"><summary>How it is worked out</summary>(.*?)<dl class="dti" data-draw="ahead-inputs"', PAGE)
    assert len(hows) == 2 and hows[0] == hows[1]
    paras = re.findall(r"<p>(.*?)</p>", hows[0])
    assert paras[0].startswith("Freed is a debt's monthly payment") and "Net worth is today's" in paras[0]
    sentences = [x for p in paras for x in re.split(r"(?<=\.) ", p)]
    assert all(len(x.split()) <= 25 for x in sentences), [x for x in sentences if len(x.split()) > 25]


# ------------------------------------------------------------------ in a real browser, at a phone's width and a desk's, both modes

def run(url: str, **opts) -> dict:
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "release_090_harness.js"), url, json.dumps(opts)], capture_output=True, text=True, timeout=240)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [], out["errors"]
    return out


@browser
@pytest.mark.parametrize("width,theme", [(390, "dark"), (1280, "light")])
def test_the_fixes_in_a_browser(sample, width, theme):   # noqa: F811
    s = run(sample, width=width, theme=theme, checkin="2026-06")
    assert all(v <= 0 for v in s["sideways"].values()), s["sideways"]   # DS-LAYOUT-1, every step of the check-in opened too
    # Before and after: an unavailable window is described by its reason (low 0); budget months (low 1); points in the locale (low 2)
    ba = s["ba"]
    assert [b["describedby"] for b in ba["seg"]] == [None, None, "ba-gone"] and ba["seg"][2]["ariaDisabled"] == "true"
    assert ba["focused"] == {"n": "12", "description": "No 12-month comparison: no budget month is loaded in that many months before the event."}
    assert ba["finding"].endswith("against the 3 budget months before.")
    assert ba["key"][0] == "every figure is a month's average: the budget months before the event against its month and the budget months after"
    assert re.fullmatch(r"[+−]\d+\.\d points", ba["savings"][3])
    # a chip filter that matches nothing says so (low 3)
    assert s["noMatch"] == {"shown": True, "summary": "Life events in this period (0)",
                            "items": ["No life event in this period matches Health and Rosie. Choose All or Everyone to see them."]}
    # ... and so does Coming up; with no life event in the period at all, no "to see them" (review findings 5, 6)
    assert s["comingNoMatch"] == {"shown": True, "summary": "Coming up (0)",
                                  "items": ["Nothing coming up matches Health and Rosie. Choose All or Everyone to see it."]}
    assert s["noneInPeriod"]["items"] == ["No life event in this period matches Health and Rosie."]
    # Last month: one minus, and a gap that rounds to nothing is $0 (lows 5, 6); Joint said by the table (low 4)
    lm = s["lastmonth"]
    figures = lm["avg"] + lm["plan"] + lm["ticks"]
    assert figures and not [f for f in figures if re.search(s["hyphen"], f)] and "+$0" not in figures and "−$0" not in figures and "$0" in lm["avg"]
    cats = [c for row in lm["cats"] for c in row[1:]]   # Detail, By category: no signed zero there either (review finding 1)
    assert cats and not [c for c in cats if re.search(s["hyphen"], c)] and "+$0" not in cats and "−$0" not in cats and "$0" in cats
    assert "Joint: the income and envelopes no rule gives to one person" in lm["peopleKey"]
    # Quarter: named Change columns (low 8), one minus glyph in every table (low 7), the key line one item on one row (low 9)
    q = s["quarter"]
    assert q["heads"] == ["Figure", "2026 Q2", "2026 Q1", "Change from 2026 Q1", "2025 Q2", "Change from 2025 Q2"]
    for t in (q["compare"], q["year"], q["movers"]):
        assert not re.search(s["hyphen"], t)
    for t in (q["compare"], q["movers"]):   # the year table compares the same months since #300: in the sample every change is a rise
        assert "−" in t
    assert q["alsoItems"] == 1
    assert q["alsoHidden"] is True   # the sample's previous-quarter table says it once under the table; no row is stamped
    # a change that rounds to nothing is "no change" in both quarter tables, as the check-in says it (review finding 2)
    assert "Debt payments$275$275no change$275no change" in q["compare"] and "(0%)" not in q["compare"]
    # the check-in: the look ahead's sentences, the net worth line, no rule keys
    c = s["checkin"]
    assert "Estimates, if the household keeps its pace: not a plan. Net kept a month averages +$" in c["quarter"] and "over the last three)." in c["quarter"]
    assert "Debt payments\t$275\tno change\tno change" in c["quarter"]
    assert "What you did, +$" in c["standing"] and "_by_person" not in c["standing"]
