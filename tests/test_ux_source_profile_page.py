"""Set up a source profile, from the 1.0.0 UX re-check (207-40, 207-81, 207-83).

The page leads with the task in short sentences and folds the why away (DS-WORD-4); its row counts are formatted and singular when
one (DS-WORD-6); and a wrong file kind or budget month is marked under its own field, as the column errors already are (DS-FORM-1)."""
from __future__ import annotations
import re

from test_sources import BUD, TXN, bree_profile, form_for, pending_of, upload_pair


def _intro(page: str) -> str:
    return page[page.index('<h1 class="page-title">Set up a source profile</h1>'):page.index('<details class="keyhelp measure" id="map-why">')]


def test_the_page_leads_with_the_task_and_folds_the_why_away(client, reset_db):
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    page = client.get(f"/upload/map/{batch}").text
    intro = " ".join(re.sub(r"<[^>]+>", " ", _intro(page)).split()[5:])   # after the heading's five words
    assert intro.startswith("Tell the ledger once how to read these files."), intro
    sentences = re.split(r"(?<=\.) ", intro)
    assert all(len(s.split()) <= 20 for s in sentences), sentences
    assert "(" not in intro and "EveryDollar" not in intro
    why = page[page.index('id="map-why"'):page.index("</details>", page.index('id="map-why"'))]
    assert "<summary>Why this page</summary>" in why and "EveryDollar" in why and "re-applied without uploading again" in why
    assert '<details class="keyhelp measure" id="map-why" open' not in page
    assert '<button class="btn primary" type="submit" id="map-confirm">Save profile and rebuild</button>' in page


def test_row_counts_are_formatted_and_singular_when_one(client, reset_db):
    reset_db()
    lines = TXN.read_bytes().decode().splitlines()
    batch = upload_pair(client, ("\n".join(lines[:2]) + "\n").encode(), BUD.read_bytes())
    page = client.get(f"/upload/map/{batch}").text
    assert '<p class="muted">1 row:</p>' in page
    assert re.search(r'<p class="muted">\d+ rows\. The first 5:</p>', page), page
    tpl = (__import__("conftest").ROOT / "app/web/templates/upload_map.html").read_text(encoding="utf-8")
    assert "{{ f.rows|number }}" in tpl and "{{ f.sample|length|number }}" in tpl


def test_a_wrong_kind_is_marked_under_each_files_kind(client, reset_db):
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    pend = pending_of(batch)
    f = form_for(bree_profile(), pend)
    for p in pend:
        f[f"kind_{p['id']}"] = "transactions"
    page = client.post(f"/upload/map/{batch}", data=f).text
    first = f"kind_{pend[0]['id']}"
    for p in pend:
        kid = f"kind_{p['id']}"
        assert f'<fieldset class="bare-fieldset" aria-describedby="{kid}-err">' in page, kid
        assert f'<p class="err" id="{kid}-err">Choose one: one file is the transactions file, the other the budget file.</p>' in page
        assert len(re.findall(rf'<input type="radio"[^>]*name="{kid}"[^>]*aria-invalid="true">', page)) == 2
    assert page.count('aria-invalid="true"') == 4
    assert f'<a href="#{first}">Go to the field to fix</a> (2 fields are marked).' in page
    assert f'<input type="radio" id="{first}" name="{first}"' in page   # the link lands on a control


def test_a_bad_month_is_marked_under_the_month_field_with_any_profile_errors(client, reset_db):
    from app import db
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    f = form_for(bree_profile(), pending_of(batch), month="2025-13")
    page = client.post(f"/upload/map/{batch}", data=f).text
    assert '<input id="month" name="month" type="month" required pattern="\\d{4}-(0[1-9]|1[0-2])" placeholder="2026-11" value="2025-13" aria-invalid="true" aria-describedby="month-err">' in page
    assert '<p class="err" id="month-err">Choose a budget month, written like 2026-11.</p>' in page
    assert "Not saved: choose the budget month these files are for." in page and '<a href="#month">Go to the field to fix</a>.' in page
    f = form_for(bree_profile(), pending_of(batch), month=""); f["b_col_spent"] = ""
    page = client.post(f"/upload/map/{batch}", data=f).text
    assert 'aria-describedby="month-err"' in page and 'aria-describedby="b_col_spent-err"' in page
    assert '<a href="#month">Go to the field to fix</a> (2 fields are marked).' in page
    with db.pool.connection() as conn:
        assert conn.execute("SELECT count(*) AS n FROM source_files").fetchone()["n"] == 0   # nothing stored
        assert conn.execute("SELECT count(*) AS n FROM source_profiles").fetchone()["n"] == 0


def test_an_unreadable_file_is_reported_without_a_link_to_a_field_it_has_not(client, reset_db):
    reset_db()
    batch = upload_pair(client, b"Date,Date\n2025-01-02,x\n", TXN.read_bytes(), tname="first.csv", bname="second.csv")
    pend = pending_of(batch)
    f = form_for(bree_profile(), pend)
    f[f"kind_{pend[1]['id']}"] = "transactions"
    page = client.post(f"/upload/map/{batch}", data=f).text
    assert "Not saved: first.csv could not be read: discard these files and upload them again." in page
    for href in re.findall(r'<a href="#([^"]+)">Go to the field to fix</a>', page):
        assert f'id="{href}"' in page, href   # any banner link lands on something drawn
    assert "Go to the field to fix" not in page and "fields are marked" not in page
    assert f'id="kind_{pend[0]["id"]}"' not in page and 'aria-invalid="true"' not in page


def test_an_unreadable_file_offers_only_discard_under_its_message(client, reset_db):
    """A file that cannot be read leaves nothing to save: no month, columns, kinds or Save button, and the one action that works,
    Discard, sits under the message that names the cause and the remedy (DS-WORD-4, DS-FORM-2)."""
    reset_db()
    batch = upload_pair(client, b"Date,Date\n2025-01-02,x\n", TXN.read_bytes(), tname="first.csv", bname="second.csv")
    pend = pending_of(batch)
    page = client.get(f"/upload/map/{batch}").text
    msg = (f'<p class="flash bad" id="unread-{pend[0]["id"]}">Not read: the header row repeats a column name. '
           "Discard these files, then upload them again with this one fixed.</p>")
    assert msg in page
    after = page[page.index(msg) + len(msg):].lstrip()
    assert after.startswith(f'<form method="post" action="/upload/map/{batch}/discard"'), after[:200]
    assert page.count(">Discard these files</button>") == 1
    assert "could not be read, so there is nothing to save yet." in page and "check them, then save" not in page
    for gone in ('id="map-confirm"', "Save profile and rebuild", 'id="month"', 'id="profile_name"', "Transactions columns", "Budget columns",
                 'type="radio"', f'action="/upload/map/{batch}">'):
        assert gone not in page, gone
    assert 'aria-label="First rows of second.csv"' in page   # the readable file is still shown
