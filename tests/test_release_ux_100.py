"""The 1.0.0 release-wide UX review (base v0.9.0, release pass): the findings fixed for the release, each pinned by what a household
reads or can do. The waypoint words (DS-CHART-3), the Balances table at 390 px (DS-TABLE-2), the confirm page's question (DS-FORM-4)
and its live region (DS-A11Y-6) are pinned beside the code they test (test_chart_captions_and_goals.py, test_mobile_css.py,
test_review_audit.py); this file holds the cross-page ones."""
from __future__ import annotations
import re

from conftest import ROOT

TEMPLATES = ROOT / "app" / "web" / "templates"


def _text(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def _after_intro(page: str, h1: str) -> str:
    """What follows the page's first paragraph after its heading: the place DS-BACK-1 puts the way back."""
    i = page.index(h1) + len(h1)
    j = page.index("</p>\n", page.index("<p", i)) + len("</p>\n")   # the intro
    return page[j:page.index("\n", j)]


# ---------------------------------------------------------------- DS-BACK-1: one place and one shape for the way back
def test_pages_opened_from_settings_have_back_to_settings_under_the_intro():
    """Review provider sat under Settings' Elsewhere with only a bare-arrow link to Reviews above its intro; CPI and Suggest a feature
    had no way back at all. Each now has Back to Settings, an a.back of its own, right under the intro, as Sources, API tokens and
    Webhooks do (the CPI one lands on the Settings tab that sent it)."""
    for name, h1, href in (("reviews.html", '<h1 class="page-title">Review provider</h1>', "/settings"),
                           ("cpi.html", '<h1 class="page-title">Consumer price index (CPI)</h1>', "/settings#cpi"),
                           ("suggest.html", '<h1 class="page-title">Suggest a feature</h1>', "/settings"),
                           ("tokens.html", '<h1 class="page-title">API tokens</h1>', "/settings")):
        line = _after_intro(_text(name), h1)
        assert f'<a class="back" href="{href}">Back to Settings</a>' in line, (name, line)
    assert "← All reviews" not in _text("reviews.html")
    assert '<a class="back" href="/reviews">Back to Reviews</a>' in _after_intro(_text("reviews.html"), '<h1 class="page-title">Review provider</h1>')
    links = re.search(r'<p class="linkrow muted">Elsewhere: (.*?)</p>', _text("settings.html")).group(1)
    for href in ("/reviews/provider", "/settings/tokens", "/settings/sources", "/webhooks", "/suggest"):
        assert f'href="{href}"' in links, href   # every page Settings sends the household to is one checked above or in its own test


def test_sub_pages_have_their_way_back_as_a_link_of_its_own_not_the_end_of_a_sentence():
    """Review instructions ended its intro with an inline Back to Reviews; the draft Item mapping page ended a sentence with its way
    back in one state and had none in the other. Both now carry an a.back under the heading, in both states."""
    prompt = _text("reviews_prompt.html")
    assert '<p><a class="back" href="/reviews">Back to Reviews</a></p>' in _after_intro(prompt, '<h1 class="page-title">Review instructions</h1>')
    assert prompt.count("Back to Reviews") == 1
    draft = _text("mapping_draft.html")
    h1 = '<h1 class="page-title">Draft Item mapping rows</h1>\n'
    assert draft[draft.index(h1) + len(h1):].startswith('<p><a class="back" href="/settings#mapping">Back to Item mapping</a></p>\n{% if not rows %}')
    assert draft.count("Back to Item mapping") == 1


def test_design_names_every_page_the_back_rule_covers():
    rule = (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")
    rule = rule[rule.index("- **DS-BACK-1**"):rule.index("- **DS-ONCE-1**")]
    for page in ("Sources", "API tokens", "Webhooks", "Review provider", "CPI", "Suggest a feature", "*Back to Reviews*", "*Back to Item mapping*"):
        assert page in rule, page


# ---------------------------------------------------------------- lows fixed because they were trivial and clearly right
def test_net_kept_has_one_name_on_the_overview():
    """DS-WORD-3: the tiles, lede and Position tab say Net kept; the two Overview figures tables, the By year key and two tooltips
    still said Net."""
    page = _text("dashboard.html")
    assert '<th scope="col">Net</th>' not in page and page.count('<th scope="col">Net kept</th>') >= 3
    assert "net kept is income − living spend − debt payments</li>" in page and "net is income − spend − debt" not in page
    assert '<div class="t">Net kept ${HL.esc(HL.usd0(r.income - r.outgo))}</div>' in page and "<div>Net kept ${HL.esc(HL.usd0(r.v))}</div>" in page
    assert not re.search(r"<div[^>]*>Net \$\{", page)


def test_the_review_pages_have_one_name_each():
    """DS-WORD-3: the history page was Prompts sent, Past reviews, prompts and edits, and Past reviews; the instructions page had a
    longer second name. Every link now uses the page's own heading."""
    for name in ("reviews_list.html", "reviews.html"):
        t = _text(name)
        assert '<a href="/reviews/history">Past reviews</a>' in t and '<a href="/reviews/prompt">Review instructions</a>' in t, name
    assert '<h1 class="page-title">Past reviews</h1>' in _text("reviews_history.html")
    every = "".join(p.read_text(encoding="utf-8") for p in TEMPLATES.rglob("*.html"))
    for old in ("Prompts sent", "Past reviews, prompts and edits", "Review instructions and context preview", "← All reviews"):
        assert old not in every, old
    assert "Written by {{ r.model|model }}." in _text("reviews_edit.html")   # the model in people's words, as on the other review pages


def test_locked_review_controls_say_why_beside_them():
    """DS-BTN-3: Reset to default, Preview and Test connection are each tied with aria-describedby to visible words that say why
    they are locked and when they unlock."""
    prompt = _text("reviews_prompt.html")
    assert 'id="preview-btn" aria-describedby="preview-note"' in prompt and "this unlocks once one is." in prompt
    assert 'disabled aria-describedby="reset-note"' in prompt and '<span class="muted" id="reset-note">Already using the built-in instructions; this unlocks once you save your own.</span>' in prompt
    prov = _text("reviews.html")
    assert 'disabled aria-describedby="prov-status"' in prov and 'id="prov-status"' in prov and "Write review and Test connection stay unavailable." in prov


def test_the_sign_in_page_has_a_skip_link_and_says_signed_out_first():
    """DS-A11Y-4: the skip link is the first thing the keyboard reaches here too; DS-FLASH-2: the outcome of Sign out comes before
    the prompt to sign in, and is announced."""
    login = _text("login.html")
    assert login.index('<body><a class="skip" href="#main">Skip to the page</a>') < login.index("<main")
    assert login.index('<p class="flash ok" role="status">You are signed out.</p>') < login.index("{{ words.login_line }}")
