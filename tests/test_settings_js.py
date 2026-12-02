"""settings.js: a row save that comes back 401/403/500 must say so (run in node against a fake DOM)."""
from __future__ import annotations
import json, shutil, subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def run(status: int, body: str) -> dict:
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "settings_harness.js"), str(ROOT / "app/web/static/settings.js"), str(status), body],
                       capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_401_sends_the_browser_to_sign_in():
    r = run(401, json.dumps({"detail": "sign in required"}))
    assert r["href"] == "/login?next=%2Fsettings" and r["rowstatus"] == "Row not saved: you are signed out; sending you to sign in." and "bad" in r["cls"]


def test_403_and_500_show_the_servers_message():
    assert run(403, json.dumps({"detail": "editor role required"}))["rowstatus"] == "Row not saved: editor role required"
    assert run(500, "HTML")["rowstatus"] == "Row not saved: server error 500"


def test_field_errors_still_use_the_field_message():
    assert run(200, json.dumps({"ok": False, "errors": {"label": "required"}}))["rowstatus"] == "Row not saved: fix the highlighted field."


def test_a_row_level_cause_is_not_replaced_by_the_generic_field_line():
    r = run(200, json.dumps({"ok": False, "errors": {"_": "that row already exists", "label": "required"}}))
    assert r["rowstatus"] == "Row not saved: that row already exists; also fix the highlighted field." and "bad" in r["cls"]
    assert run(200, json.dumps({"ok": False, "errors": {"_": "that row already exists"}}))["rowstatus"] == "Row not saved: that row already exists"


def test_every_save_or_delete_message_leads_with_its_verdict():
    """DS-FLASH-2: #rowstatus has no stamp and its colour is not a verdict (DS-COLOR-4), so each message a row save or delete
    writes there names the verdict in its first words."""
    import re
    src = (ROOT / "app/web/static/settings.js").read_text(encoding="utf-8")
    calls = re.findall(r"\bstatus\((.+?), (?:true|false|res\.warning \? \"warn\" : false)\)", src)
    assert len(calls) >= 6
    for c in calls:
        assert re.match(r'"(Saved|Row not saved: |Row not deleted: |Row deleted)', c), c
    assert '"Saved" + (res.warning ? ", but check: "' in src and 'res.warning ? "warn" : false' in src   # a caveat is warn, not ok
