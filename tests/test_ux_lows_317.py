"""The five UX lows left after 1.0.0 (#317): focus after the last row of a Settings grid goes (DS-A11Y-5), the quarter and year changes say
Better or Worse in words, ahead of the figure so a narrow table never hides it (DS-COLOR-4), and a missing period says "no months
loaded", the app's word for it (DS-WORD-3), and README's "Debt payments" (DS-WORD-3).
Row errors on the source-profile page are in test_sources.py; the hovered-row contrast in test_brand_check.py."""
from __future__ import annotations
import json
import re
import shutil
import subprocess

import pytest

from conftest import ROOT

PAGE = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text(encoding="utf-8")
SETTINGS_JS = (ROOT / "app" / "web" / "static" / "settings.js").read_text(encoding="utf-8")
SETTINGS_HTML = (ROOT / "app" / "web" / "templates" / "settings.html").read_text(encoding="utf-8")


def test_focus_falls_back_to_the_grids_own_add_button():
    # the Add button is rendered with data-add="{{ kind }}", so a lookup of [data-act=add] found nothing and focus fell to the body
    assert 'data-add="{{ kind }}"' in SETTINGS_HTML and "data-act=add" not in SETTINGS_JS
    assert SETTINGS_JS.count("document.querySelector('[data-add=\"' + kind + '\"]')") == 3   # Cancel on a new row, Delete of the last row, Add


def _verdict(v, up=True):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    m = re.search(r"^HL\.verdict = .*?;$", PAGE, re.M)
    assert m, "HL.verdict is missing from the dashboard"
    prog = "const HL = {};\n" + m.group(0) + f"\nprocess.stdout.write(JSON.stringify(HL.verdict({json.dumps(v)}, {json.dumps(up)})));"
    return json.loads(subprocess.run([node, "-e", prog], check=True, capture_output=True, text=True).stdout)


def test_a_change_says_whether_it_is_better_or_worse():
    assert _verdict(120) == "Better: " and _verdict(-120) == "Worse: "
    assert _verdict(120, False) == "Worse: " and _verdict(-120, False) == "Better: "   # living spend: down is better
    assert _verdict(0) == "" and _verdict(None) == ""
    assert "HL.verdict(v, k !== 'spend') + sg(v)" in PAGE and "HL.verdict(ch[f].per_month, f !== 'spend') + ySigned(" in PAGE   # quarter and year, word first
    assert PAGE.count("<li>a change says Better or Worse: more is better for income, debt payments, net kept and the savings rate, less for living spend</li>") == 2


def test_a_period_with_no_months_says_no_months_loaded():
    assert "'not loaded'" not in PAGE and "is not loaded.'" not in PAGE and "added" not in PAGE[PAGE.index("const qr = "):PAGE.index("dash.draw('y-facts'")]
    assert PAGE.count("'no months loaded'") == 5 and "'No months loaded for that quarter yet.'" in PAGE and "'No months loaded for the year before yet.'" in PAGE


def test_readme_names_debt_payments():
    assert "Debt paid" not in (ROOT / "README.md").read_text(encoding="utf-8")
