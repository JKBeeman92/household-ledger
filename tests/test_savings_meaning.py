"""#300, the pre-1.0.0 review: a savings envelope is judged one way on a page, and the words say what living spend, net kept and
take-home mean. auditor-1: what a savings group's envelope does not move out stays set aside (as the tax, yearly-bill and purchase
figures count it), so the Last month tab never calls it short and the suggested plan keeps it. auditor-2 (wording only): the
definitions say that living spend includes savings deposits and that contract income counts before tax. auditor-5: take-home is net
paychecks; a figure over all income says income. auditor-9: an account that is both the emergency fund and a purchase's says so.
auditor-13 and layperson-4: the headline's comparison is named for its months, and the table's Average is one word."""
from __future__ import annotations
import re

import pytest

from conftest import ROOT
from test_appearance import browser, sample, server   # noqa: F401  (fixtures: the app in a process, the sample loaded)
from test_release_ux_090 import run

PAGE = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text(encoding="utf-8")
STANDING = (ROOT / "app" / "web" / "templates" / "checkin" / "_standing.html").read_text(encoding="utf-8")


def test_the_definitions_say_what_the_figures_count():
    """auditor-2: the 'living' definition no longer says debt principal, and where living spend, net kept and the emergency fund's
    outgo are shown, the page says that savings deposits are in living spend and contract income counts before its tax."""
    assert "debt principal" not in PAGE and "the savings groups are in the rows above" not in PAGE
    living = re.search(r'<dfn title="([^"]+)">living</dfn>', PAGE).group(1)
    assert "a debt payment (interest included)" in living and "what is put into savings envelopes" in living
    assert re.search(r'<dfn title="[^"]*contract income before its tax is paid[^"]*">took in</dfn>', PAGE)
    said = "Living spend includes what is put into savings envelopes, and income counts contract income before its tax is paid."
    assert PAGE.count(said) == 2   # the Last month headline's note and Year by year's How to read
    assert "money moved into the emergency fund itself counts as outgo" in PAGE
    assert "what went into the savings envelopes is counted in the Living spend row but not listed here" in PAGE
    assert "Living spend includes what was put into savings envelopes, and income counts contract income before its tax is paid." in STANDING


def test_take_home_is_net_paychecks_only():
    """auditor-5: the savings rate and the check-in's kept share are over all income, so they say income, not take-home."""
    assert "of take-home kept" not in PAGE and "' of income kept'" in PAGE
    assert "of take-home)" not in STANDING and "|share }} of income)" in STANDING
    assert "both as they reach the budget (take-home)" not in PAGE


def test_the_headline_names_the_months_it_compares_with():
    """auditor-13 (DS-WORD-3): the headline's net is set against the budget months before, the month left out, and says so; the
    table's key no longer says the average is the months before it, and Before setting next month says average, not usual."""
    assert "your usual month" not in PAGE and "the average is the months before it" not in PAGE and "vs usual" not in PAGE and "than usual</li>" not in PAGE
    assert "return [{ row: 'last', month: last, avg_months: prev.length," in PAGE
    assert "'Planned and spent are this budget month; Average is over the months named above, this one included'" in PAGE


@browser
def test_the_last_month_tab_on_the_sample_household(sample):   # noqa: F811
    s = run(sample, width=1280, theme="light", checkin="2026-06")
    lm = s["lastmonth"]
    # auditor-1, layperson-4: June's Savings envelopes were planned $930 and moved out $300; the $630 left is still set aside,
    # so the headline says so, the chip is not stamped, and Before setting next month does not call it short
    assert lm["take"] == "$1,061 more than planned ($630 of it still set aside in savings envelopes), $34 below the average of the 12 budget months before."
    assert "Savings $300 moved out · $630 still set aside" in lm["chips"]
    assert not [c for c in lm["chips"] if c.startswith("Needs a look") and "Savings" in c]
    assert lm["summary"] and not [r for r in lm["summary"] if r.startswith("Savings")] and not [r for r in lm["summary"] if "usual" in r]
    assert "Savings" not in lm["fdVar"]   # the finding does not name the money left in a savings envelope as spending under plan
    assert "=Savings keeps its plan: what a savings envelope does not move out stays set aside" in lm["catsKey"]   # "=" is the key mark
    savings = next(r for r in lm["cats"] if r[0] == "Savings")
    assert savings[1].startswith("= $930")   # the suggested plan keeps the plan; it no longer offers a cut to $320
    # auditor-9: Green Hills Savings is the emergency fund and the cart's savings
    assert "The same money is counted in full by the planned purchase A new cart: spending it on one leaves less for the other." in lm["ef"]


def test_one_name_and_the_average_caption_skips_envelopes():
    """ux-critique DS-WORD-3: the dashboard says 'savings envelopes', never 'savings groups', in user-facing copy; and the
    Against-the-average caption leaves savings envelopes out as the Over-and-under caption does."""
    assert "Choose savings groups" not in PAGE and "the savings groups are" not in PAGE
    assert "(r) => r.flow !== 'income' && !r.set_aside)" in PAGE
