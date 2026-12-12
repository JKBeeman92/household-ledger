"""Dashboard accessibility wiring (issue #15): tabs, panels, chart and definition helpers, print. Keyboard behaviour itself is checked in a
real browser (see the issue's PR); these guard the markup and files that behaviour depends on."""
from __future__ import annotations
from app.web_helpers import static_url
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from html.parser import HTMLParser

import pytest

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
    assert f'<script src="{static_url("a11y.js")}"></script>' in html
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
    for name in ("monthly", "annual", "employer", "goal-lines", "debts", "net", "dti", "nw", "ef", "slush", "radar", "lm-var", "lm-avg", "lm-item"):   # slush, radar, lm-var, lm-avg: DS-CHART-5 (#191); lm-item: #330
        assert f'data-draw="dt-{name}"' in html, name
    assert html.count('<details class="datatable"><summary>Show the figures as a table</summary>') == 14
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


# ------------------------------------------------------------------ the 1.0.0 pages (#167, "Accessibility and UX pass")
# The check-in in each of its modes and every step it draws, Balances (at the check-in and on Close a month), the decisions log
# (the verdicts and the next-month form, with an error showing), the dashboard's Quarter tab (with its year card) and Position (the
# year-end view), and Settings → Chart appearance. Checked on the HTML the server sends, so the CI suite runs them; what scripts draw
# afterwards is checked in a browser at the end of the file, where one is installed.

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CONTROLS = {"input", "select", "textarea"}
UNLABELLED_INPUTS = {"hidden", "submit", "button", "reset", "image"}   # not shown, or named by their value


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self.text = tag, {k: (v or "") for k, v in attrs}, parent, [], ""

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n; n = n.parent

    def words(self) -> str:
        """The text a screen reader reads: what aria-hidden hides is left out, an image's alt is in."""
        if self.attrs.get("aria-hidden") == "true":
            return ""
        own = self.attrs.get("alt", "") if self.tag == "img" else ""
        return (self.text + own + "".join(c.words() for c in self.children)).strip()


class Tree(HTMLParser):
    def __init__(self, html: str):
        super().__init__(); self.root = Node("root", [], None); self.cur = self.root
        self.feed(html); self.close()

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur); self.cur.children.append(n)
        if tag not in VOID: self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag: n = n.parent
        if n is not self.root: self.cur = n.parent

    def handle_data(self, data):
        if self.cur.tag not in ("script", "style"): self.cur.text += data

    def by_id(self, i: str) -> Node:
        return next(n for n in self.root.walk() if n.attrs.get("id") == i)


def _name(n: Node) -> str:
    return n.attrs.get("aria-label", "").strip() or n.attrs.get("aria-labelledby", "").strip() or n.attrs.get("title", "").strip() or n.words()


def a11y_problems(html: str, scope: str | None = None) -> list[str]:
    """What a screen reader or keyboard user would trip on in `html`. Page-wide: the landmarks, one h1, unique ids, and every id an
    attribute points at. Within `scope` (an element's id; the whole page when None): a label for every control, a name for every button
    and link, the tab pattern, a header cell in every table, and errors and flashes that announce themselves."""
    t = Tree(html); allnodes = list(t.root.walk()); out = []
    ids: dict[str, list[Node]] = {}
    for n in allnodes:
        if "id" in n.attrs: ids.setdefault(n.attrs["id"], []).append(n)
    out += [f"duplicate id {i!r} ({len(v)}×)" for i, v in ids.items() if len(v) > 1]
    tags = [n.tag for n in allnodes]
    if tags.count("main") != 1: out.append(f"{tags.count('main')} <main> landmarks")
    if "header" not in tags: out.append("no <header> landmark")
    out += [f"<nav> without a name: {n.words()[:40]!r}" for n in allnodes if n.tag == "nav" and not (n.attrs.get("aria-label") or n.attrs.get("aria-labelledby"))]
    if tags.count("h1") != 1: out.append(f"{tags.count('h1')} <h1> elements")
    for n in allnodes:   # every id an attribute points at is there
        for a in ("aria-describedby", "aria-labelledby", "aria-controls", "aria-errormessage", "for", "list"):
            if a in n.attrs and not (a == "for" and n.tag != "label"):
                out += [f"<{n.tag} {a}={r!r}>: no element has that id" for r in n.attrs[a].split() if r not in ids]
    if scope is not None:
        if scope not in ids: return out + [f"no #{scope} to check"]
        nodes = list(ids[scope][0].walk())
    else:
        nodes = allnodes
    labelled = {n.attrs["for"] for n in allnodes if n.tag == "label" and n.attrs.get("for")}
    for n in nodes:
        where = n.attrs.get("id") or n.attrs.get("name") or ""
        if n.tag in CONTROLS and n.attrs.get("type", "text") not in UNLABELLED_INPUTS:
            if not (n.attrs.get("id") in labelled or any(a.tag == "label" for a in n.ancestors())
                    or n.attrs.get("aria-label") or n.attrs.get("aria-labelledby") or n.attrs.get("title")):
                out.append(f"<{n.tag} {where}> has no label")
        if (n.tag == "button" or (n.tag == "input" and n.attrs.get("type") in ("submit", "button"))) and not (_name(n) or n.attrs.get("value")):
            out.append(f"<button {where}> has no accessible name")
        if n.tag == "a" and "href" in n.attrs and not _name(n):
            out.append(f"<a href={n.attrs['href']!r}> has no accessible name")
        if n.tag == "table" and n.attrs.get("role") != "presentation" and not any(c.tag == "th" for c in n.walk()):
            out.append(f"<table {where}> has no header cells")
        cls = n.attrs.get("class", "").split()
        if "err" in cls and n.attrs.get("role") != "alert":
            out.append(f"error message {where!r} is not role=alert")
        if "flash" in cls and n.attrs.get("role") not in ("alert", "status"):
            out.append(f"flash {n.words()[:40]!r} has no live role")
        if n.attrs.get("role") == "tablist":
            tabs = [c for c in n.walk() if c.attrs.get("role") == "tab"]
            name = n.attrs.get("aria-label") or n.attrs.get("aria-labelledby")
            if not name: out.append("a tablist without a name")
            if [c.attrs.get("aria-selected") for c in tabs].count("true") != 1:
                out.append(f"tablist {name!r}: not exactly one tab selected")
            if [c.attrs.get("tabindex") for c in tabs].count("0") != 1:
                out.append(f"tablist {name!r}: roving tabindex wants exactly one tab at 0")
            for c in tabs:
                p = ids.get(c.attrs.get("aria-controls", ""), [None])[0]
                if p is None or p.attrs.get("role") != "tabpanel" or c.attrs.get("id") not in p.attrs.get("aria-labelledby", "").split():
                    out.append(f"tab {c.attrs.get('id')!r} does not control a tabpanel labelled by it")
        if n.attrs.get("role") == "tab" and not any(a.attrs.get("role") == "tablist" for a in n.ancestors()):
            out.append(f"tab {n.attrs.get('id')!r} is outside a tablist")
        if n.tag == "details" and not (n.children and n.children[0].tag == "summary" and n.children[0].words()):
            out.append(f"<details {where}> does not open with a named <summary>")
        if n.tag == "input" and n.attrs.get("type") == "radio" and not any(
                (a.tag == "fieldset" and any(c.tag == "legend" and c.words() for c in a.children))
                or (a.attrs.get("role") == "radiogroup" and (a.attrs.get("aria-label") or a.attrs.get("aria-labelledby"))) for a in n.ancestors()):
            out.append(f"radio {where!r} is not in a named group")
    levels = [int(n.tag[1]) for n in nodes if re.fullmatch(r"h[1-6]", n.tag)]
    out += [f"heading jumps from h{a} to h{b}" for a, b in zip(levels, levels[1:]) if b > a + 1]
    return out


def test_the_checker_catches_each_kind_of_problem():
    shell = '<header><nav aria-label="Pages"><a href="/">Home</a></nav></header><main><h1>T</h1>{}</main>'
    assert a11y_problems(shell.format('<label for="a">A</label><input id="a"><button>Go</button><table><tr><th>x</th></tr></table>')) == []
    bad = shell.format('<input id="b"><button aria-describedby="nope"><span aria-hidden="true">→</span></button><p id="b"></p>'
                       '<a href="/x"></a><table><tr><td>1</td></tr></table><p class="err">No.</p><h1>Two</h1>'
                       '<div role="tablist" aria-label="T"><button role="tab" id="t1" aria-controls="p1" aria-selected="false" tabindex="0">One</button></div>'
                       '<details><p>x</p></details><label><input type="radio" name="r"> R</label><h3>Deep</h3>')
    got = "\n".join(a11y_problems(bad))
    for want in ("duplicate id 'b'", "2 <h1>", "aria-describedby='nope'>: no element", "<input b> has no label", "<button > has no accessible name",
                 "<a href='/x'> has no accessible name", "has no header cells", "is not role=alert", "not exactly one tab selected",
                 "tab 't1' does not control", "<details > does not open", "radio 'r' is not in a named group", "heading jumps from h1 to h3"):
        assert want in got, want


def _reset(refs) -> None:
    """What conftest's reset_db does, for a module-scoped fixture."""
    from conftest import TABLES
    from app import db
    from pipeline.run_pipeline import YEARLY_CHECKLIST_DEFAULTS, seed_reference_tables
    with db.pool.connection() as conn:
        conn.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
        for i, (k, label) in enumerate(YEARLY_CHECKLIST_DEFAULTS):
            conn.execute("INSERT INTO yearly_checklist_items (key, label, position, takes_amount) VALUES (%s, %s, %s, %s)", (k, label, (i + 1) * 10, k == "tax_outcome"))
        seed_reference_tables(conn, refs)
        db.put_setting(conn, "household", {"name": "Household", "title": "Household Ledger", "theme": "homestead", "currency": "USD"})
        conn.commit()


def _set_year_start(client, m: int) -> None:
    from app import db
    with db.pool.connection() as conn:
        rules = db.get_setting(conn, "rules", {}) or {}
        db.put_setting(conn, "rules", {**rules, "year_start_month": m}); conn.commit()
    client.post("/rebuild")


@pytest.fixture(scope="module")
def pages(client):
    """Every page and state this part checks, rendered once: the golden months for the month mode, a catch-up month and the error
    states; the sample household for the quarter and the year (June 2026 ends a quarter, and the budget year once it starts in July),
    the dashboard and Settings."""
    from conftest import GOLDEN, SAMPLE, upload_files
    from app import db, decisions
    from pipeline import import_exports
    got = {}
    _reset(GOLDEN); upload_files(client, GOLDEN / "exports")   # 2025-01 … 2025-04
    with db.pool.connection() as conn:
        decisions.add(conn, "2025-03", "Groceries under $50", "spend_cap", {"item": "Groceries", "max": 50}); conn.commit()   # in force in April
    got["month"] = client.get("/checkin/2025-04").text
    assert 'id="step-decisions"' in got["month"] and 'id="step-next"' in got["month"]
    client.post("/checkin/2025-04/decisions", data={"text": "Second breakfast once a week", "kind": "other"})   # one made: its Remove button
    client.post("/checkin/2025-04/decisions", data={"from": "form", "text": "Elevenses under twenty", "kind": "spend_cap", "what": "item:No Such Item", "amount": "20"})
    got["month-errors"] = client.get("/checkin/2025-04").text
    assert 'id="dec-err-what"' in got["month-errors"] and 'id="dec-remove-' in got["month-errors"]
    names = re.findall(r'<input type="hidden" name="account" value="([^"]+)">', got["month"])
    client.post("/balances/2025-04", data={"account": names, "amount": ["lots"] + [""] * (len(names) - 1), "next": "/checkin/2025-04#step-balances"})
    got["balances-error"] = client.get("/checkin/2025-04").text
    assert 'id="bal-err-1"' in got["balances-error"]
    got["catch-up"] = client.get("/checkin/2025-03").text   # a quarter's end, but an earlier month: the short form
    got["close"] = client.get("/upload").text   # Balances on Close a month

    _reset(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    got["quarter"] = client.get("/checkin/2026-06").text
    assert 'id="step-quarter"' in got["quarter"]
    got["dashboard"] = client.get("/").text
    got["settings"] = client.get("/settings").text
    client.post("/settings/appearance/save", data={"dimension": "category", "name": ["Food"], "color": ["not a colour"]})
    got["settings-error"] = client.get("/settings").text
    assert 'aria-invalid="true"' in got["settings-error"].split('id="sp-appearance"')[1]
    _set_year_start(client, 7)
    got["year"] = client.get("/checkin/2026-06").text
    assert 'id="step-year_review"' in got["year"] and 'id="step-yearly"' in got["year"]
    return got


@pytest.mark.parametrize("page", ["month", "month-errors", "balances-error", "catch-up", "quarter", "year"])
def test_check_in_pages_have_no_a11y_problems(pages, page):
    assert a11y_problems(pages[page]) == []


MONTH_STEPS = ("files", "books", "balances", "decisions", "goals", "standing", "coming_up", "review", "next")
STEPS = ([("month", s) for s in MONTH_STEPS] + [("catch-up", s) for s in ("files", "books", "balances")]
         + [("quarter", s) for s in MONTH_STEPS + ("quarter", "tax")]
         + [("year", s) for s in MONTH_STEPS + ("quarter", "year_review", "tax", "yearly")]
         + [("month-errors", "next"), ("balances-error", "balances")])


@pytest.mark.parametrize("page,step", STEPS)
def test_each_check_in_step_is_clean_and_says_its_state_in_words(pages, page, step):
    """Each step is a disclosure whose summary names it and says its state in words (not colour alone), and its body passes the checks."""
    html = pages[page]
    assert f'id="step-{step}"' in html, step
    s = next(c for c in Tree(html).by_id(f"step-{step}").children if c.tag == "summary")
    chip = next(c for c in s.walk() if "status-chip" in c.attrs.get("class", "").split())
    assert s.words() and chip.words(), step
    assert a11y_problems(html, scope=f"step-{step}") == []


def test_the_check_in_announces_what_is_left_and_says_errors_at_the_field(pages):
    assert 'aria-live="polite"' in re.search(r'<p [^>]*id="checkin-left"[^>]*>', pages["month"]).group(0)
    assert 'id="dec-what" name="what" aria-invalid="true" aria-describedby="dec-err-what"' in pages["month-errors"]
    assert 'aria-describedby="bal-how-1 bal-err-1" aria-invalid="true"' in pages["balances-error"]
    assert '<div class="flash bad" role="alert">' in pages["balances-error"]   # the verdict, announced


def test_decision_verdicts_are_a_named_group_and_each_button_says_which_decision(pages):
    step = Tree(pages["month"]).by_id("step-decisions")
    sets = [n for n in step.walk() if n.tag == "fieldset"]
    assert sets and all(any(c.tag == "legend" and c.words() for c in f.children) for f in sets)
    for f in sets:
        radios = [c for c in f.walk() if c.tag == "input" and c.attrs.get("type") == "radio"]
        assert len(radios) == 3 and len({r.attrs["name"] for r in radios}) == 1
    labels = [n.attrs.get("aria-label", "") for n in step.walk() if n.tag == "button"]
    assert labels and all(lab.endswith(": Groceries under $50") for lab in labels)
    nxt = Tree(pages["month-errors"]).by_id("step-next")
    assert [n.attrs.get("aria-label") for n in nxt.walk() if (n.attrs.get("id") or "").startswith("dec-remove-")] == ["Remove this decision: Second breakfast once a week"]


def test_every_titled_section_inside_a_check_in_step_is_an_h2_heading(pages):
    """DS-TYPE-6: a section inside a step (By person, Planned purchases, the pace, When the debts are gone, For the next month) is
    an h2.sub, so a screen reader's heading list finds every one; none is a strong paragraph, and none skips to h3."""
    seen = set()
    for name in ("month", "month-errors", "quarter", "year"):
        html = pages[name]
        assert 'class="step-sub"' not in html and '<h3 class="sub"' not in html, name
        seen |= set(re.findall(r'<h2 class="sub"[^>]*>([^<]+)</h2>', html))
    assert {"By person", "When the debts are gone", "Where the current pace leads"} <= seen, seen
    assert any(t.startswith("For ") for t in seen), seen


def test_balances_on_close_a_month_has_no_a11y_problems(pages):
    assert a11y_problems(pages["close"], scope="balances") == []
    assert a11y_problems(pages["close"]) == []


@pytest.mark.parametrize("panel", ["quarter", "position"])
def test_dashboard_quarter_and_year_views_have_no_a11y_problems(pages, panel):
    """The Quarter tab carries the quarter and the budget year (#147, #148); Position is the year-end view. Their tables are drawn by
    script, so here it is the markup they draw into: named scrolling regions the keyboard reaches, header rows, labelled controls."""
    html = pages["dashboard"]
    assert a11y_problems(html, scope=panel) == []
    p = Tree(html).by_id(panel)
    for r in (n for n in p.walk() if n.attrs.get("role") == "region"):
        assert (r.attrs.get("aria-labelledby") or r.attrs.get("aria-label")) and r.attrs.get("tabindex") == "0"
    tables = [n for n in p.walk() if n.tag == "table"]
    assert tables and all(any(c.tag == "thead" for c in tb.children) for tb in tables)
    assert a11y_problems(html) == []


@pytest.mark.parametrize("page", ["settings", "settings-error"])
def test_settings_chart_appearance_has_no_a11y_problems(pages, page):
    html = pages[page]
    assert a11y_problems(html, scope="sp-appearance") == []
    assert a11y_problems(html) == []


# ------------------------------------------------------------------ the same pages at 360 px, drawn, in a real browser
# Needs node with playwright (tests/js/a11y_harness.js) and is skipped without it, as the other browser tests are; CI does not
# install it today, so these run on a machine that has it. The markup checks above are the part CI always runs.

def _node_ok() -> bool:
    if shutil.which("node") is None:
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.fixture(scope="module")
def server(client):
    """The app in a process of its own, on the test database, for a real browser."""
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--no-access-log", "--no-proxy-headers"],
                         cwd=ROOT, env={**os.environ, "AUTH_DISABLED": "true"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/api/status", timeout=1); break
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    yield url
    p.terminate(); p.wait(10)


@pytest.mark.skipif(not _node_ok(), reason="node with playwright is not installed")
def test_the_pages_at_360_px_in_day_and_night(client, server):
    """Issue #167: every check-in mode with each step open, Balances, the decisions log, the Quarter and Position tabs and Chart
    appearance, 360 px wide, light and dark: no console errors, no sideways scroll, and the markup checks hold for what scripts draw."""
    from conftest import SAMPLE
    from pipeline import import_exports
    _reset(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    runs = {   # June 2026 ends a quarter with the year starting in January, the year from July, and is a plain month from February
        1: [{"path": "/checkin/2026-06"}, {"path": "/checkin/2026-05"}, {"path": "/", "tab": "quarter"}, {"path": "/", "tab": "position"},
            {"path": "/settings#appearance"}, {"path": "/upload"}],
        7: [{"path": "/checkin/2026-06"}, {"path": "/", "tab": "quarter"}],
        2: [{"path": "/checkin/2026-06"}],
    }
    bad = []
    for start, todo in runs.items():
        if start != 1:
            _set_year_start(client, start)
        p = subprocess.run(["node", str(ROOT / "tests" / "js" / "a11y_harness.js"), server, json.dumps(todo)], capture_output=True, text=True, timeout=300)
        assert p.returncode == 0, p.stderr
        for r in json.loads(p.stdout):
            where = f"{r['path']}{' ' + r['tab'] if r['tab'] else ''} ({r['theme']}, year from month {start})"
            bad += [f"{where}: {e}" for e in r["errors"]] + [f"{where}: {x}" for x in r["problems"]]
            if r["sideways"] or r["wide"]:
                bad.append(f"{where}: scrolls sideways {r['wide']}")
    assert bad == [], "\n".join(bad)
