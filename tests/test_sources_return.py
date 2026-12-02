"""Sources returns to the profile you saved (UX re-check 207-48, DS-FLASH-1).

Every result of a save on /settings/sources used to redirect to the bare page, so a person landed at the top, above the intro, the
built-in profile and each profile's long JSON, and an error under a field was never focused. Each section is now keyed by its
profile's id, not its place in the list, so the server can name it: a save, or a save that changed nothing, returns to that
profile; a refused edit returns to the profile being edited; a refused import returns to the import form; and the error there is
focused, so it is read out and in view."""
from __future__ import annotations
import json

from conftest import SAMPLE

PAGE = "/settings/sources"


def _profile(name: str) -> dict:
    from test_back_catalogue import TALLY
    spec = json.loads(json.dumps(TALLY)); spec["name"] = name
    return spec


def _post(client, form: str, body: str):
    r = client.post(PAGE, data={"form": form, "body": body}, follow_redirects=False)
    assert r.status_code == 303
    return r.headers["location"]


def _section(page: str, pid: int) -> str:
    start = page.index(f'<section class="panel mt-4" id="src-p{pid}">')
    return page[start:page.index("</section>", start)]


def test_sections_are_keyed_by_profile_id_not_place(client, reset_db):
    from test_back_catalogue import save_tally
    reset_db(SAMPLE)
    tally = save_tally()
    abacus = save_tally(_profile("Abacus"))   # listed first (by name), but saved second: its id is not its place
    page = client.get(PAGE).text
    assert page.index(f'id="src-p{abacus}"') < page.index(f'id="src-p{tally}"')
    panel = _section(page, abacus)
    assert "<h2>Abacus</h2>" in panel and f'<label for="src-p{abacus}-body">' in panel and f'id="src-p{abacus}-delete"' in panel
    assert 'id="src-1"' not in page and 'id="src-2"' not in page
    assert "e.focus()" not in page   # no error, nothing to focus


def test_a_save_returns_to_the_profile_it_saved(client, reset_db):
    from test_back_catalogue import TALLY, save_tally
    from app import db
    reset_db(SAMPLE)
    save_tally(_profile("Abacus"))
    loc = _post(client, "import", json.dumps(TALLY))   # a new profile, from the import form
    with db.pool.connection() as conn:
        pid = conn.execute("SELECT id FROM source_profiles WHERE name='Tally'").fetchone()["id"]
    assert loc == f"{PAGE}#src-p{pid}"
    page = client.get(PAGE).text
    assert "Saved the profile “Tally”." in page and f'id="src-p{pid}"' in page
    assert _post(client, "Tally", json.dumps(TALLY)) == f"{PAGE}#src-p{pid}"   # unchanged: still returns to it
    assert "No change to the profile “Tally”" in client.get(PAGE).text
    edited = _profile("Tally"); edited["transactions"]["columns"]["note"] = None
    assert _post(client, "Tally", json.dumps(edited)) == f"{PAGE}#src-p{pid}"   # changed


def test_a_refused_edit_returns_to_that_profile_with_its_error_focused(client, reset_db):
    from test_back_catalogue import save_tally
    reset_db(SAMPLE)
    save_tally()
    pid = save_tally(_profile("Abacus"))
    assert _post(client, "Abacus", "{not json") == f"{PAGE}#src-p{pid}"
    page = client.get(PAGE).text
    panel = _section(page, pid)
    assert f'aria-describedby="src-p{pid}-err"' in panel and f'<p class="err" id="src-p{pid}-err" role="alert" tabindex="-1">Not valid JSON' in panel
    assert "const e = document.querySelector('#main .err[role=\"alert\"]'); if (e) e.focus();" in page
    broken = _profile("Abacus"); broken["transactions"]["date_format"] = "nonsense"
    assert _post(client, "Abacus", json.dumps(broken)) == f"{PAGE}#src-p{pid}"   # refused by validation, not by the parser
    assert f'id="src-p{pid}-err"' in _section(client.get(PAGE).text, pid)


def test_a_refused_import_returns_to_the_import_form(client, reset_db):
    reset_db(SAMPLE)
    assert _post(client, "import", "{not json") == f"{PAGE}#src-import"
    page = client.get(PAGE).text
    form = page[page.index('id="src-import"'):]
    assert '<p class="err" id="src-import-err" role="alert" tabindex="-1">Not valid JSON' in form and "e.focus()" in form
    assert _post(client, "import", json.dumps({"name": "Half"})) == f"{PAGE}#src-import"
    # a profile deleted since the page was loaded: its form name matches nothing, so the body and error go to the import form
    assert _post(client, "No such profile", "{not json, kept") == f"{PAGE}#src-import"
    page = client.get(PAGE).text
    form = page[page.index('id="src-import"'):]
    assert '<p class="err" id="src-import-err" role="alert" tabindex="-1">Not valid JSON' in form and "{not json, kept</textarea>" in form
    gone = _profile("No such profile"); gone["transactions"]["date_format"] = "nonsense"   # refused by validation, not by the parser
    assert _post(client, "No such profile", json.dumps(gone)) == f"{PAGE}#src-import"
    page = client.get(PAGE).text
    form = page[page.index('id="src-import"'):]
    assert 'id="src-import-err"' in form and "nonsense" in form


def test_a_refused_delete_returns_to_the_profile_and_a_delete_to_the_top(client, reset_db):
    from app import db
    from test_back_catalogue import save_tally
    from test_sources import BUD, TXN, bree_profile, form_for, pending_of, upload_pair
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    client.post(f"/upload/map/{batch}", data=form_for(bree_profile(), pending_of(batch)))
    with db.pool.connection() as conn:
        used = conn.execute("SELECT id FROM source_profiles").fetchone()["id"]
    r = client.post(f"{PAGE}/{used}/delete", follow_redirects=False)
    assert r.headers["location"] == f"{PAGE}#src-p{used}"   # still in use: back to it, with the reason in the flash
    page = client.get(PAGE).text
    assert "still reads 2 stored files" in page
    # no Delete button while it is in use, but a line that says why and links to where months are deleted (DS-BTN-3)
    panel = _section(page, used)
    assert f'id="src-p{used}-delete"' not in panel
    assert (f'<p class="mt-2 muted" id="src-p{used}-nodelete">' "Can't be deleted while it reads 2 stored files. "
            '<a href="/upload#loaded-months">Delete those months first</a>.</p>') in panel
    spare = save_tally()
    r = client.post(f"{PAGE}/{spare}/delete", follow_redirects=False)
    assert r.headers["location"] == PAGE   # its section is gone: the top, where the flash says so
