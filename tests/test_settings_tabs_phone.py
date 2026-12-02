"""Settings tab strips on a phone, and what a tab is called (DS-NAV-8, DS-A11Y-2; the 1.0.0 UX re-check, 255-91 and 255-93).

At 390 px the strips used to wrap into rows (the main strip into four, Pipeline rules into two), so a #rules/roles link opened with
the Roles heading below the fold. They now stay one row and scroll sideways, and the page script scrolls the selected tab into view.
A tab's count is read after a comma ("Items, 28", not "Items 28"), and Chart appearance's "· not saved" is the tab's description,
not part of its name. The browser check of the scroll is the UX review's; these pin the markup, the style and the script."""
from __future__ import annotations
import re

from conftest import ROOT, SAMPLE, upload_files

CSS = (ROOT / "app" / "web" / "static" / "app.css").read_text(encoding="utf-8")
PAGE = (ROOT / "app" / "web" / "templates" / "settings.html").read_text(encoding="utf-8")


def _phone_rules() -> str:
    """The body of the 600 px block that holds the .subtabs rules."""
    i = CSS.index("@media (max-width: 600px) {\n  .subtabs")
    return CSS[i:CSS.index("\n}\n", i)]


def test_a_tab_strip_is_one_row_that_scrolls_sideways_on_a_phone():
    phone = _phone_rules()
    strip = re.search(r"\.subtabs \{([^}]*)\}", phone).group(1)
    assert "flex-wrap: nowrap" in strip and "overflow-x: auto" in strip
    assert "scroll-snap" not in phone   # snapping undid the script's scroll and left the selected tab cut off
    assert "padding: var(--space-1)" in strip and "scroll-padding-inline: var(--space-1)" in strip   # room for the focus ring (DS-FOCUS-1)
    assert "position: relative" in strip   # the tabs' .sr commas are absolutely positioned: the scroller must contain them
    tab = re.search(r"\.subtabs \[role=tab\] \{([^}]*)\}", phone).group(1)
    assert "flex: none" in tab and "white-space: nowrap" in tab
    # wider than a phone the strips still wrap, as before
    assert ".subtabs { display: flex; flex-wrap: wrap;" in CSS
    assert "DS-NAV-8" in (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")


def test_the_selected_tab_is_scrolled_into_view():
    assert "const reveal = (t) => t.scrollIntoView({ block: 'nearest', inline: 'nearest' });" in PAGE
    assert "show(list, t, focus); reveal(t);" in PAGE   # a click or an arrow key
    assert "const revealLinked = () => { if (location.hash) for (const l of lists)" in PAGE   # a #tab/sub link: each shown strip's tab
    assert "    revealLinked();   // a #tab/sub link" in PAGE and "addEventListener('load', revealLinked);" in PAGE   # and again once the fonts are in


def test_a_tab_count_is_read_apart_from_the_tab_name(client, reset_db):
    reset_db(SAMPLE)
    upload_files(client, SAMPLE)
    page = client.get("/settings").text
    tabs = re.findall(r'<button type="button" role="tab" id="(st-[\w-]+)"[^>]*>(.*?)</button>', page)
    counted = [(i, inner) for i, inner in tabs if 'class="count"' in inner]
    assert {"st-mapping-items", "st-mapping-categories", "st-mapping-canonical", "st-mapping-debts", "st-goals-targets",
            "st-goals-purchases", "st-accounts-list", "st-appearance-category"} <= {i for i, _ in counted}
    for i, inner in counted:
        assert re.fullmatch(r'[^<]*[^\s<]<span class="sr">,</span> <span class="count">\d+</span>', inner), (i, inner)
    # the orphan tab's count is still the one .count settings.js rewrites after a delete
    js = (ROOT / "app" / "web" / "static" / "settings.js").read_text(encoding="utf-8")
    assert 'count = tab && tab.querySelector(".count")' in js


def test_not_saved_is_the_tab_description_not_its_name():
    assert "s.textContent = ' · not saved'; s.setAttribute('aria-hidden', 'true'); tab.append(s);" in PAGE
    assert "d.id = tab.id + '-unsaved'; d.className = 'sr'; d.textContent = 'Changes not saved';" in PAGE
    assert "panel.append(d); tab.setAttribute('aria-describedby', d.id); };" in PAGE
    # the status line still takes the tab's own words, before the hidden comma and the count
    assert "const name = tab.firstChild.textContent.trim();" in PAGE


def test_chart_appearance_tab_is_marked_while_a_sub_tab_is_not_saved():
    """Another top-level tab hides the sub-tab strip, so the top-level Chart appearance tab carries the same mark
    (the 1.0.0 UX re-check of this PR, low FLOW finding settings-unsaved-marker). Saving reloads the page, which clears both."""
    assert "const top = document.getElementById('st-appearance');" in PAGE
    assert "flag(tab, f.closest('[role=tabpanel]')); flag(top, top && document.getElementById(top.getAttribute('aria-controls')));" in PAGE
    # marked once however many sub-tabs are dirty: a tab already described is left alone
    assert "if (!tab || tab.hasAttribute('aria-describedby')) return;" in PAGE
