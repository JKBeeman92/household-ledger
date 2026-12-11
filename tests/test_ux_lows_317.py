"""The five UX lows left after 1.0.0 (#317): focus after the last row of a Settings grid goes (DS-A11Y-5), the quarter and year changes say
better or worse in words and a missing period is not "not loaded" (judgement, DS-COLOR-4), and README's "Debt payments" (DS-WORD-3).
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
    assert _verdict(120) == ", better" and _verdict(-120) == ", worse"
    assert _verdict(120, False) == ", worse" and _verdict(-120, False) == ", better"   # living spend: down is better
    assert _verdict(0) == "" and _verdict(None) == ""
    assert "HL.verdict(v, k !== 'spend')" in PAGE and "HL.verdict(ch[f].per_month, f !== 'spend')" in PAGE   # quarter and year alike
    assert PAGE.count("Each change says whether it is better or worse") == 2   # both How to read notes say how


def test_a_period_with_no_months_is_not_called_not_loaded():
    assert "'not loaded'" not in PAGE and "is not loaded.'" not in PAGE
    assert "HL.NONE_ADDED = 'no months added'" in PAGE and PAGE.count("HL.NONE_ADDED") >= 5


def test_readme_names_debt_payments():
    assert "Debt paid" not in (ROOT / "README.md").read_text(encoding="utf-8")
