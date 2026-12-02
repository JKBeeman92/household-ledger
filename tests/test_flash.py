"""Flash messages survive when another one is still waiting to be shown, and each says its verdict in a word (DS-FLASH-2)."""
from __future__ import annotations
import re
from pathlib import Path

from app import db
from app.web_helpers import FLASH_WORDS

ROUTES = Path(__file__).resolve().parent.parent / "app" / "routes"


def test_a_second_flash_is_kept_while_the_first_is_unread(client, reset_db):
    client.get("/settings")   # drain anything an earlier test left pending in this shared client's session
    bad = {"body": "Item,CanonicalItem,Category,Flow,Note\nPipeweed,Pipeweed,Fun,nonsense,\n"}
    client.post("/settings/mapping", data=bad)          # first flash, not yet rendered
    client.post("/settings/household", data={"body": "[]"})   # second flash, added to the pending list
    page = client.get("/settings").text
    assert page.count('class="flash bad"') == 2


def test_every_flash_opens_with_its_verdict_in_a_word(client, reset_db):
    """DS-COLOR-4: the colour of a flash is never its only verdict; base.html stamps Done or Not done before the sentence."""
    client.get("/settings")
    client.post("/settings/mapping", data={"body": "Item,CanonicalItem,Category,Flow,Note\nPipeweed,Pipeweed,Fun,nonsense,\n"})
    assert '<div class="flash bad" role="alert"><span class="status-chip bad">Not done</span> ' in client.get("/settings").text
    r = client.post("/reviews/prompt/reset")
    page = client.get(r.headers["location"]).text
    assert '<div class="flash ok" role="status"><span class="status-chip ok">Done</span> Reset to the built-in instructions.' in page


def test_every_kind_a_route_flashes_has_a_word():
    assert FLASH_WORDS == {"ok": "Done", "warn": "Check", "bad": "Not done"}
    import ast
    kinds = set()
    for p in ROUTES.glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "flash" and len(node.args) > 2:
                k = node.args[2]   # a literal, or `"ok" if … else "bad"`
                kinds |= {c.value for c in ((k.body, k.orelse) if isinstance(k, ast.IfExp) else (k,))}
    assert kinds and kinds <= set(FLASH_WORDS), kinds


def test_a_save_that_waits_for_a_running_rebuild_is_check_not_a_failure(client, reset_db, monkeypatch):
    """The goal was saved; only the refresh waits. That is warn (Check), not bad (Not done)."""
    from app.routes import checklist
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM goals")
        conn.execute("INSERT INTO goals (key,value,unit,label,note) VALUES ('investing',NULL,'usd','Investing per paycheck','')")
    monkeypatch.setattr(checklist, "build_running", lambda conn: True)
    client.get("/upload")
    r = client.post("/goals/investing/confirm", data={"value": "150"})
    page = client.get(r.headers["location"]).text
    assert '<div class="flash warn" role="status"><span class="status-chip warn">Check</span> Investing per paycheck: updated to 150.' in page


def test_stored_then_waiting_for_a_running_rebuild_is_warn_in_every_route():
    """Deleting a month, storing an upload or adding mapping rows while a rebuild runs did happen: Check, not Not done."""
    for name in ("checklist.py", "months.py", "upload.py", "findings.py"):
        lines = [ln.strip() for ln in (ROUTES / name).read_text(encoding="utf-8").splitlines()
                 if "already running" in ln and re.search(r"updated to|Deleted|Stored|Added", ln)]
        assert lines and all(ln.endswith('"warn")') for ln in lines), (name, lines)


def test_an_import_rebuild_failure_says_not_rebuilt():
    assert 'flash(request, f"Not rebuilt: {e}", "bad")' in (ROUTES / "export.py").read_text(encoding="utf-8")
    assert "flash(request, str(e)" not in (ROUTES / "export.py").read_text(encoding="utf-8")


def test_a_cpi_fetch_that_rebuilt_but_does_not_reconcile_is_check(client, reset_db, monkeypatch):
    """The months were stored and the rebuild ran; a reconciliation that wants a look is warn (Check), not bad (Not done)."""
    from app import cpi_fetch
    from app.routes import cpi
    monkeypatch.setattr(cpi_fetch, "fetch_latest", lambda conn: {"added": ["2099-01", "2099-02"], "replaced": []})
    monkeypatch.setattr(cpi, "rebuild", lambda conn: {"summary": "1 envelope-month(s) do not reconcile (listed below)",
                                                     "reconciliation": {"clean": False, "problems": [{}]}})
    client.get("/cpi")
    r = client.post("/cpi/fetch")
    page = client.get(r.headers["location"]).text
    # /cpi has no reconciliation list, so the flash says where it is rather than "listed below" (DS-WORD-4, DS-FLASH-2)
    assert ('<div class="flash warn" role="status"><span class="status-chip warn">Check</span> Added 2 month(s), replaced 0 '
            'estimated month(s). Rebuilt, but 1 envelope-month(s) do not reconcile: see Reconciliation on Close a month.') in page
    assert "listed below" not in page


def test_a_scan_whose_rebuild_waits_for_a_running_one_is_check(client, reset_db, monkeypatch, tmp_path):
    """The files were stored; only the rebuild waits. warn (Check), not the default ok (Done) (DS-FLASH-2)."""
    from app.routes import export
    from pipeline.run_pipeline import BuildBusy
    def busy(*a, **k):
        raise BuildBusy()
    monkeypatch.setattr(export, "import_dir", busy)
    import dataclasses
    monkeypatch.setattr(export, "settings", dataclasses.replace(export.settings, import_dir=str(tmp_path)))
    client.get("/upload")
    r = client.post("/import/scan")
    page = client.get(r.headers["location"]).text
    assert ('<div class="flash warn" role="status"><span class="status-chip warn">Check</span> New files were stored; another '
            'rebuild is running') in page


def test_a_flash_a_template_writes_leads_with_its_verdict():
    """No stamp on these, so their first words give the verdict (DS-FLASH-2)."""
    tpl = ROUTES.parent / "web" / "templates"
    assert '<p class="flash bad" role="alert">Not signed in: {{ error }}</p>' in (tpl / "login.html").read_text(encoding="utf-8")
    assert '<main id="main" class="card">' in (tpl / "login.html").read_text(encoding="utf-8")   # the sign-in card is the page's landmark (DS-A11Y-4)
    assert '<p class="flash bad" id="unread-{{ f.id }}">Not read: {{ f.error }}.' in (tpl / "upload_map.html").read_text(encoding="utf-8")
