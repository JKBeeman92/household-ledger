"""Close a month while a rebuild runs, and the lines that report on it (UX re-check items 207-76, 207-82, 207-87, 255-96, 255-97).

A locked control says why beside it, in words a phone and a screen reader get, not in a title (DS-BTN-3); the status line does not
repeat its stamp (DS-WORD-4); each uploaded file's verdict is a stamp (DS-STATUS-1); the flash after adding Item mapping rows names
them, never "1 item(s)" (DS-WORD-4); and the page's eyebrow names the latest budget month instead of repeating the heading (DS-WORD-2)."""
from __future__ import annotations
import re

from conftest import GOLDEN, ROOT
from test_background_rebuild import hold_lock, loaded, other_session  # noqa: F401  fixtures, used by name

NOTE = "A rebuild is running; "


def _unmap(item):
    from app import db
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM item_mapping WHERE item=%s", (item,)); conn.commit()


def _running(conn):
    """A build that has started and not finished, with the lock held by another session: the page reads "running"."""
    from app import db
    with db.pool.connection() as c:
        c.execute("INSERT INTO build_log DEFAULT VALUES"); c.commit()
    hold_lock(conn)


def _locked(page: str) -> dict:
    """Each disabled button's label, with the text of the element its aria-describedby names."""
    out = {}
    for m in re.finditer(r"<button([^>]*)>([^<]+)</button>", page):
        attrs, label = m.group(1), m.group(2).strip()
        if " disabled" not in attrs:
            continue
        ref = re.search(r'aria-describedby="([^"]+)"', attrs)
        note = ref and re.search(rf'<p class="muted busy-note" id="{ref.group(1)}">([^<]+)</p>', page)
        out[label] = note.group(1) if note else None
    return out


def test_every_control_locked_by_a_rebuild_says_why_beside_it(loaded, other_session):
    _unmap("Electric")
    loaded.post("/rebuild")   # fails on the unmapped item, so the Unmapped items form and its button are on the page
    _running(other_session)
    page = loaded.get("/upload").text
    locked = _locked(page)
    assert {"Upload and rebuild", "Rebuild without uploading", "Add to Item mapping and rebuild"} <= set(locked), locked
    assert any(k.startswith("Delete ") for k in locked), locked
    assert all(v and v.startswith(NOTE) and v.endswith("when it finishes.") for v in locked.values()), locked
    assert 'title="A rebuild is running"' not in page   # a title is not read on touch: the visible note replaces it
    # the Delete buttons sit in a <details> that is closed past 8 files, so their note is inside it, above the table
    loaded_months = re.search(r'<details[^>]*><summary class="muted">Show the \d+ files?.*?</summary>(.*?)</details>', page, re.S).group(1)
    assert re.match(r'\s*(\{#.*?#\})?\s*<p class="muted busy-note" id="delete-busy">', loaded_months), loaded_months[:300]
    assert all('aria-describedby="delete-busy"' in b for b in re.findall(r"<button[^>]*>Delete [^<]+</button>", page))


def test_nothing_is_locked_and_no_note_shows_when_no_rebuild_runs(loaded):
    page = loaded.get("/upload").text
    assert _locked(page) == {} and "busy-note" not in page and NOTE not in page


def test_the_status_line_does_not_say_its_stamp_twice(loaded, other_session):
    _running(other_session)
    line = re.search(r'<p id="build-line"[^>]*>(.*?)</p>', loaded.get("/upload").text, re.S).group(1)
    assert '<span class="status-chip info">Rebuilding</span>' in line and "This page updates when it finishes." in line
    assert line.count("Rebuilding") == 1 and "<strong>" not in line


def test_before_the_first_build_the_status_line_says_what_to_do(client, reset_db):
    reset_db()
    line = re.search(r'<p id="build-line"[^>]*>(.*?)</p>', client.get("/upload").text, re.S).group(1)
    assert '<span class="status-chip info">No build yet</span>' in line and "Upload a month's files below to build the ledger." in line
    assert line.count("No build yet") == 1
    page = client.get("/upload").text
    assert '<p class="eyebrow">No months loaded yet</p>' in page


def test_each_uploaded_file_carries_a_stamp(client, reset_db):
    reset_db()
    files = [("files", (p.name, p.read_bytes(), "text/csv")) for p in sorted((GOLDEN / "exports").glob("*.csv"))]
    files.append(("files", ("readme.txt", b"hi", "text/plain")))   # not an export, nor a CSV: rejected
    client.post("/upload", files=files)
    results = re.search(r'<ul class="upload-results"[^>]*>(.*?)</ul>', client.get("/upload").text, re.S).group(1)
    items = re.findall(r"<li>(.*?)</li>", results, re.S)
    assert items and all(re.match(r'<span class="status-chip (ok|bad)">(Stored|Rejected)</span>', i) for i in items), items
    assert '<span class="status-chip ok">Stored</span>' in results and '<span class="status-chip bad">Rejected</span>' in results
    assert "<strong>" not in results
    css =(ROOT / "app" / "web" / "static" / "app.css").read_text(encoding="utf-8")
    rule = re.search(r"\.upload-results li \{([^}]*)\}", css).group(1)
    assert "border-left" not in rule and ".upload-results li.bad" not in css   # the stamp carries the verdict, not a coloured edge
    ul = re.search(r"\.upload-results \{([^}]*)\}", css).group(1)
    assert "padding-left: 0" in ul   # no bullets, so no leftover bullet indent before the stamp


def test_the_eyebrow_names_the_latest_budget_month_not_the_heading(loaded):
    page = loaded.get("/upload").text
    eyebrow = re.search(r'<p class="eyebrow">([^<]+)</p>', page).group(1)
    latest = max(re.findall(r'action="/months/(\d{4}-\d{2})/delete"', page))
    from app import formatting
    assert eyebrow == f"Latest budget month: {formatting.month(latest)}" and '<h1 class="page-title loose">Close a month</h1>' in page


def test_the_flash_after_adding_item_mapping_rows_names_them(loaded):
    from app.routes.findings import added_what
    assert added_what(["Electric"]) == "Electric"
    assert added_what(["Electric", "Water"]) == "Electric and Water"
    assert added_what(["Electric", "Water", "Gas"]) == "Electric, Water and Gas"
    assert added_what(["A", "B", "C", "D"]) == "4 items"
    _unmap("Electric")
    loaded.post("/rebuild")
    r = loaded.post("/upload/map", data={"item": ["Electric"], "canonical": ["Electric"], "category": ["Utilities"], "flow": ["expense"]})
    page = loaded.get(r.headers["location"]).text
    assert "Added Electric to Item mapping. Rebuilding in the background" in page and "item(s)" not in page
