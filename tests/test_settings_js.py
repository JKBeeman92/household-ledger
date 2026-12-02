"""settings.js: a row save that comes back 401/403/500 must say so (run in node against a fake DOM)."""
from __future__ import annotations
import json, shutil, subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def run(status: int, body: str, *extra: str) -> dict:
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "settings_harness.js"), str(ROOT / "app/web/static/settings.js"), str(status), body, *extra],
                       capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_401_sends_the_browser_to_sign_in():
    r = run(401, json.dumps({"detail": "sign in required"}))
    assert r["href"] == "/login?next=%2Fsettings" and "sign in" in r["rowstatus"] and "bad" in r["cls"]


def test_403_and_500_show_the_servers_message():
    assert run(403, json.dumps({"detail": "editor role required"}))["rowstatus"] == "editor role required"
    assert run(500, "HTML")["rowstatus"] == "server error 500"


def test_field_errors_still_use_the_field_message():
    assert run(200, json.dumps({"ok": False, "errors": {"label": "required"}}))["rowstatus"] == "Row not saved: fix the highlighted field."


def test_a_saved_row_is_answered_beside_its_grid_with_rebuild_now():
    """DS-FLASH-2: a row saved far down a grid says so in the grid's own line, which carries Rebuild now; the page-top line stays quiet."""
    r = run(200, json.dumps({"ok": True, "row": {"key": "k", "label": "Second breakfast"}, "errors": {}, "rebuild_needed": True}), "grid")
    assert r["grid"] == {"text": "Saved. The dashboard shows it after a rebuild.", "cls": "rowstatus ok", "box": "gridsay on", "rebuild": True}
    assert r["rowstatus"] == ""


def test_a_rejected_row_is_answered_beside_its_grid_without_rebuild_now():
    r = run(200, json.dumps({"ok": False, "errors": {"label": "required"}, "rebuild_needed": False}), "grid")
    assert r["grid"] == {"text": "Row not saved: fix the highlighted field.", "cls": "rowstatus bad", "box": "gridsay on", "rebuild": False}
    r = run(500, "HTML", "grid")
    assert r["grid"]["text"] == "server error 500" and r["grid"]["rebuild"] is False and r["rowstatus"] == ""
