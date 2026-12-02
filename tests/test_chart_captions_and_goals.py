"""The dashboard's chart findings and goal waypoints, run in node against the page's own code (UX re-check 255-98 and 207-05).

A finding that names a series its chart leaves out says so (DS-CHART-6), and a goal waypoint is named on a phone as well as at desktop
width, by a number and a list under the plot, never in the colour of a series beside it (DS-CHART-3). Skipped where node is not
installed; the GitHub runners have it."""
from __future__ import annotations
import json, re, shutil, subprocess

import pytest

from conftest import ROOT

PAGE = ROOT / "app" / "web" / "templates" / "dashboard.html"


def _node(prog: str):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return json.loads(subprocess.run([node, "-e", prog], check=True, capture_output=True, text=True).stdout)


def _cut(src: str, start: str, end: str) -> str:
    i = src.index(start); j = src.index(end, i)
    return src[i:j + len(end)]


# A small stand-in for d3 selections and the DOM: enough for waypoint()/waypoints() to draw into, and to read back what they drew.
FAKE_DOM = r"""
const mk = (tag) => ({ tag, attrs: {}, kids: [], txt: '', className: '',
  attr(k, v) { this.attrs[k] = v; return this; }, text(t) { this.txt = t; return this; }, raise() { return this; },
  append(...xs) { for (const x of xs) { if (typeof x === 'string' && xs.length === 1 && this.tag !== 'li') { const n = mk(x); this.kids.push(n); return n; }
    if (typeof x === 'string') { const n = mk('#text'); n.txt = x; this.kids.push(n); } else this.kids.push(x); } return this; },
  setAttribute(k, v) { this.attrs[k] = v; },
  set textContent(t) { this.txt = t; }, get textContent() { return this.txt + this.kids.map((k) => k.textContent).join(''); } });
const document = { createElement: mk };
const all = (n, tag) => [...(n.tag === tag ? [n] : []), ...n.kids.flatMap((k) => all(k, tag))];
"""


def _waypoints(width, items):
    src = PAGE.read_text()
    code = _cut(src, "  const WP_ROOM = 18;", "    el.append(ul); };")
    prog = FAKE_DOM + code + f"""
const svg = mk('svg'), el = mk('div');
waypoints(svg, 40, 40 + {width}, {json.dumps(items)}, el);
const groups = svg.kids.filter((g) => g.attrs.class === 'waypoint');
process.stdout.write(JSON.stringify({{
  dots: groups.map((g) => ({{ title: all(g, 'title')[0].txt, text: all(g, 'text').map((t) => t.txt), leader: all(g, 'line').some((l) => l.attrs.class === 'wp-leader'),
                             fill: all(g, 'circle')[0].attrs.fill }})),
  list: all(el, 'ul').map((u) => ({{ cls: u.className, items: u.kids.map((li) => li.textContent) }})) }}));"""
    return _node(prog)


GOALS = [{"y": 249, "label": "giving target 7%"}, {"y": 231, "label": "giving floor 5%"}, {"y": 243, "label": "planned savings target 4%"}, {"y": 120, "label": "housing cap 30%"}]


def test_goal_waypoints_on_a_phone_are_numbered_and_named_under_the_plot():
    """207-05 at 390 px (a 330 px plot): every goal is named with its amount, not only in an SVG <title> a finger cannot reach."""
    out = _waypoints(330, GOALS)
    assert [d["title"] for d in out["dots"]] == ["housing cap 30%", "giving floor 5%", "planned savings target 4%", "giving target 7%"]
    assert [d["text"] for d in out["dots"]] == [["1"], ["2"], ["3"], ["4"]]   # each dot carries its number, highest first
    assert out["list"] == [{"cls": "key row wp-list", "items": ["1 housing cap 30%", "2 giving floor 5%", "3 planned savings target 4%", "4 giving target 7%"]}]
    assert all(d["fill"] == "var(--accent-2)" for d in out["dots"])
    assert [d["leader"] for d in out["dots"]] == [False, False, True, True]   # the clustered ones are pushed down, and point back to their dots


def test_goal_waypoints_at_desktop_width_keep_their_words_and_point_to_their_dots():
    out = _waypoints(1200, GOALS)
    assert [d["text"] for d in out["dots"]] == [["housing cap 30%"], ["giving floor 5%"], ["planned savings target 4%"], ["giving target 7%"]]
    assert out["list"] == []   # the words are beside the dots; no list
    assert [d["leader"] for d in out["dots"]] == [False, False, True, True]
    assert _waypoints(1200, [{"y": 100, "label": "target 6.0 months"}])["dots"][0]["leader"] is False   # a label on its own level needs none


def test_every_chart_with_waypoints_names_them_on_a_phone_and_passes_over_series_2():
    """The list goes into the chart (el), and no line on a chart with waypoints is drawn in --series-2, the slot the shipped kit
    shares with --accent-2 (DS-CHART-3)."""
    page = PAGE.read_text()
    assert "HL.waypoint(" not in page   # every chart goes through waypoints(), which knows the phone case
    bodies = {}
    for chart in ("goal-lines", "ef-lines", "dti-lines"):
        start = page.index(f"dash.draw('{chart}'"); bodies[chart] = body = page[start:page.index("\ndash.draw(", start + 10)]
        assert re.search(r"HL\.waypoints\(svg, ml, W - 8, .*?, el\);", body, re.S), chart
    assert "c = [P[0], P[4], P[2]]" in bodies["goal-lines"] and "P[1]" not in bodies["goal-lines"]
    assert "col = [c[0], c[2]]" in bodies["dti-lines"] and "c[3]" in bodies["ef-lines"]
    for chart, body in bodies.items():
        if chart != "goal-lines":
            assert "c[1]" not in body, chart
    tail = page[page.index('data-draw="dt-goal-lines"'):]
    legend = tail[tail.index('<div class="legend">'):tail.index("</div>", tail.index('<div class="legend">'))]
    assert 'data-c="1"' not in legend and '<span data-c="4">Planned savings / gross</span>' in legend, legend


# The findings of the charts coloured by a name, run with the page's own helpers; HL.shown says which names the chart leaves out.
def _findings(hidden, revealed=(), people=None, debts=None):
    src = PAGE.read_text()
    helpers = _cut(src, "const M = (m) => HL.fmtM", "\n")
    start = src.index("const finding = (name, fn) =>")
    block = src[start:src.index("\n})();", start)]
    data = {
        "employer": [{"m": "2025-01", "employer": "Acme", "amount": 3000}, {"m": "2025-02", "employer": "Acme", "amount": 3000}, {"m": "2025-02", "employer": "Globex", "amount": 1000}],
        "cat_year": [{"y": 2025, "category": "Housing", "amount": 900}, {"y": 2025, "category": "Dining", "amount": 500}, {"y": 2025, "category": "Fun", "amount": 100}],
        "people": people or [{"y": 2025, "role": "earner", "who": "Alex", "amount": 6000}, {"y": 2025, "role": "earner", "who": "Sam", "amount": 4000},
                             {"y": 2025, "role": "payer", "who": "Alex", "amount": 300}, {"y": 2025, "role": "payer", "who": "Sam", "amount": 200}, {"y": 2025, "role": "payer", "who": "Household", "amount": 500}],
        "slush": [{"y": 2025, "item": "Misc", "amount": 400}, {"y": 2025, "item": "Buffer", "amount": 100}],
        "debts": debts or [{"item": "Car loan", "debt_type": "auto", "paid_off": False, "total": 9000}, {"item": "Card", "debt_type": "card", "paid_off": False, "total": 700}],
    }
    prog = """
const DATA = %s, HIDDEN = %s, REVEALED = %s, out = {};
const sum = (xs, f) => xs.reduce((a, x) => a + (f ? f(x) : x), 0);
const d3 = { sum, rollup: (rows, red, key) => { const m = new Map(); for (const r of rows) { const k = key(r); if (!m.has(k)) m.set(k, []); m.get(k).push(r); }
  return new Map([...m].map(([k, v]) => [k, red(v)])); } };
const dash = { draw: (name, fn) => { const el = {}; fn(el); out[name] = el.textContent; }, data: () => ({ status: 'none' }),
  fmt: { pct: (d) => (v) => (v * 100).toFixed(d) + '%%', dec: (d) => (v) => v.toFixed(d) } };
const HL = { rd: (k) => DATA[k] ? { status: 'ok', data: DATA[k] } : { status: 'none' }, fmtM: (d) => d, parseM: (m) => m, usd0: (v) => '$' + Math.round(v),
  signed: (v) => String(v), fld: (k) => k, basis: () => 'nominal', yearLabel: (y) => String(y),
  debtsTyped: () => DATA.debts.some((r) => r.debt_type),
  shown: (chart, dim, name) => !dim || REVEALED.includes(chart) || !HIDDEN.includes(dim + ':' + name) };
%s
%s
process.stdout.write(JSON.stringify(out));""" % (json.dumps(data), json.dumps(hidden), json.dumps(list(revealed)), helpers, block)
    return _node(prog)


def test_findings_say_when_the_series_they_name_is_hidden_on_the_chart():
    """255-98: the line over a chart names its biggest series even when the household hid it (hiding is display only), and says so,
    so a reader does not look for it on the plot (DS-CHART-6)."""
    plain = _findings([])
    assert "hidden" not in json.dumps(plain)
    assert "the most Acme with $6000" in plain["fd-employer"] and "the most Misc with $400" in plain["fd-slush"]
    out = _findings(["employer:Acme", "category:Dining", "person:Sam", "item:Misc"])
    assert "the most Acme (hidden on the chart) with $6000" in out["fd-employer"]
    assert "the pay came from Acme (hidden on the chart) and Globex" in out["fd-employer"]
    assert "Housing and Dining (hidden on the chart) took" in out["fd-cat"]
    assert "Alex earned 60% of the $10000 income, Sam (hidden on the chart) 40%" in out["fd-earner"]
    assert "Alex $300, Sam (hidden on the chart) $200" in out["fd-payer"]
    assert "the most Misc (hidden on the chart) with $400" in out["fd-slush"]
    # a viewer who pressed "show" on a chart sees the name there, so its finding says nothing more
    shown = _findings(["employer:Acme", "item:Misc"], revealed=["slush"])
    assert "Acme (hidden on the chart)" in shown["fd-employer"] and "hidden" not in shown["fd-slush"]
    assert plain["fd-debts"] == "2 debts on the timeline; the most paid is Car loan, $9000 in all."
    assert "the most paid is Car loan (hidden on the chart), $9000" in _findings(["debt:Car loan"])["fd-debts"]
    # a paid-off debt is drawn on the Paid off chart, so "show" there is what puts it back on the plot
    paid = [{"item": "Car loan", "debt_type": "auto", "paid_off": True, "total": 9000}, {"item": "Card", "debt_type": "card", "paid_off": False, "total": 700}]
    assert "Car loan (hidden on the chart)" in _findings(["debt:Car loan"], revealed=["debts"], debts=paid)["fd-debts"]
    assert "hidden" not in _findings(["debt:Car loan"], revealed=["debts-paid"], debts=paid)["fd-debts"]
    assert "hidden" not in _findings(["debt:Car loan"], revealed=["debts"])["fd-debts"]
    solo = _findings(["person:Alex"], people=[{"y": 2025, "role": "earner", "who": "Alex", "amount": 6000}])
    assert solo["fd-earner"] == "2025: Alex (hidden on the chart) earned all the $6000 income."
