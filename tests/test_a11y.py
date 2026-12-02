"""Dashboard accessibility wiring (issue #15): tabs, panels, chart and definition helpers, print. Keyboard behaviour itself is checked in a
real browser (see the issue's PR); these guard the markup and files that behaviour depends on."""
from __future__ import annotations
import re

from conftest import ROOT

STATIC = ROOT / "app" / "web" / "static"
CSS = (STATIC / "app.css").read_text()
JS = (STATIC / "a11y.js").read_text()


def test_tabs_are_wired_to_panels(client, reset_db):
    html = client.get("/").text
    tabs = re.findall(r'<button[^>]*role="tab"[^>]*>', html)
    assert len(tabs) == 9   # Quarter (#147)
    for t in tabs:
        name = re.search(r'data-tab="(\w+)"', t).group(1)
        assert f'id="tab-{name}"' in t and f'aria-controls="{name}"' in t
        assert re.search(rf'<section id="{name}" class="page" role="tabpanel" aria-labelledby="tab-{name}" tabindex="0"', html)
    assert [re.search(r'tabindex="(-?\d)"', t).group(1) for t in tabs] == ["0"] + ["-1"] * 8, "roving tabindex: only the selected tab is in the tab order"


def test_tab_keys_and_helper_script(client, reset_db):
    html = client.get("/").text
    for key in ("ArrowRight", "ArrowLeft", "Home", "End"):
        assert key in html
    assert '<script src="/static/a11y.js"></script>' in html
    assert client.get("/static/a11y.js").status_code == 200
    assert not re.search(r"\son(click|keydown|pointer\w+|load)=", html), "the CSP blocks inline handlers"


def test_helper_covers_charts_definitions_and_print():
    assert "role', 'img'" in JS and "aria-label" in JS
    assert "dfn[title]" in JS and "tabIndex = 0" in JS and "Escape" in JS and "click" in JS
    assert "beforeprint" in JS and "matchMedia('print')" in JS


def test_print_stylesheet_hides_chrome_and_uses_tokens_only():
    m = re.search(r"@media print \{(.*?)\n\}", CSS, re.S)
    assert m, "no print stylesheet"
    block = m.group(1)
    assert re.search(r"\.topbar[^{]*\{[^}]*display: none", block) and ".controls" in block
    assert "max-height: none" in block and "break-inside: avoid" in block
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"#dash-root", "", block))


def test_accent_2_text_variant_used_for_small_text(client, reset_db):
    assert "color: var(--accent-2-text" in CSS
    assert "var(--accent-2-text" in client.get("/").text


def test_charts_without_a_table_get_one_and_say_their_span():
    """Issue #122: the figures behind each chart are reachable without a mouse, and the label states the data's own range."""
    html = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
    for name in ("monthly", "annual", "employer", "goal-lines", "debts", "net", "dti", "nw", "ef", "slush", "radar", "lm-var", "lm-avg"):   # slush, radar, lm-var, lm-avg: DS-CHART-5 (#191)
        assert f'data-draw="dt-{name}"' in html, name
    assert html.count('<details class="datatable"><summary>Show the figures as a table</summary>') == 13
    assert "if (chart.dataset.span) parts.push('Figures from ' + chart.dataset.span + '.');" in JS
    assert "The same figures are in a table after the chart." in JS


def test_suggest_page_is_labelled_and_announces_a_cut(client, reset_db):
    """Suggest a feature (#256): one main after the skip link, a visible label for every field, hints tied to their fields, the cut
    announced in a live region, and the link named for what it does, with the new tab said beside it."""
    html = client.get("/suggest").text
    assert html.count("<main") == 1 and html.index('class="skip" href="#main"') < html.index("<main")
    for m in re.finditer(r'<(?:input|textarea) id="(f-\w+)"([^>]*)>', html):
        fid, attrs = m.groups()
        assert f'<label for="{fid}">' in html, fid
        if (d := re.search(r'aria-describedby="([\w-]+)"', attrs)):
            assert f'id="{d.group(1)}"' in html, fid
    assert re.search(r'<p class="flash warn" id="suggest-trimmed" role="status" hidden></p>', html)
    assert re.search(r'<a class="btn primary" id="suggest-open"[^>]*aria-describedby="suggest-tab"[^>]*>Open the feature request on GitHub</a>', html)
    assert 'id="suggest-tab">Opens in a new tab.' in html
    assert not re.search(r"\son(click|input|keydown|load)=", html), "the CSP blocks inline handlers"
