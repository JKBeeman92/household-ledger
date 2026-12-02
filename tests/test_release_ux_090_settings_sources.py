"""The 0.9.0 release-wide UX review (run wf_cfde9d5b-1a1), the Settings, Sources and Close a month half.

Each test pins one finding by what a household reads or can do: the place where another tool's columns are set up has one name,
Sources, in its link, title, heading and every reference (DS-WORD-3); its first view is two sentences (DS-FIRST-1); a half-filled
employer row is refused under its field, not dropped (DS-WORD-4, DS-FORM-1); a goal's figure leads its row at phone width; and a
profile error on Set up a source profile sits under the field at fault (DS-FORM-1)."""
from __future__ import annotations
import re

from conftest import ROOT, SAMPLE

TEMPLATES = ROOT / "app" / "web" / "templates"


def _text(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------- one name for the place: Sources (DS-WORD-3)
def test_the_sources_page_has_one_name_in_its_link_title_heading_and_references(client, reset_db):
    reset_db(SAMPLE)
    settings = client.get("/settings").text
    assert '<a href="/settings/sources">Sources</a>' in settings and "Other budget tools" not in settings
    page = client.get("/settings/sources").text
    assert "<title>Sources ·" in page and '<h1 class="page-title">Sources</h1>' in page
    for p in sorted(TEMPLATES.rglob("*.html")):   # "Settings → Sources" read as a tab that is not there: the page is linked from Settings
        assert "Settings → Sources" not in p.read_text(encoding="utf-8"), p.name
    assert 'kept on <a href="/settings/sources">Sources</a>, linked from Settings' in _text("upload.html")
    assert '<a href="/settings/sources">Sources</a> (linked from Settings)' in _text("upload_map.html")
    for doc in ("README.md", "docs/DESIGN.md", "examples/source-profiles/README.md"):
        assert "Settings → Sources" not in (ROOT / doc).read_text(encoding="utf-8"), doc
    assert "**Sources**, linked from Settings" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_close_a_month_puts_the_file_picker_first_and_names_one_route_for_another_tool():
    """Across finding 3 (DS-FIRST-1): the picker and the button come before the cases, which sit in a closed details; another tool's
    first month and its later ones are one bullet, not a "later months" route of their own."""
    up = _text("upload.html")
    form = up[up.index('action="/upload" enctype'):up.index("</form>", up.index('action="/upload" enctype'))]
    assert form.index('id="files"') < form.index('id="upload-btn"') < form.index('<details class="keyhelp" id="upload-which">')
    assert "<details class=\"keyhelp\" id=\"upload-which\" open" not in form and "later months" not in up and "first month:" not in up
    assert '<ul class="checks">' not in form   # the cases are not drawn as ticks, which read as done


# ---------------------------------------------------------------- Sources: first view, empty state, delete (DS-FIRST-1, DS-EMPTY-1)
def test_the_sources_intro_is_two_sentences_and_the_month_rule_is_folded_away(client, reset_db):
    reset_db(SAMPLE)
    page = client.get("/settings/sources").text
    intro = page[page.index('<h1 class="page-title">Sources</h1>'):page.index('<a class="back" href="/settings">')]
    words = re.sub(r"<[^>]+>", " ", intro).split()
    assert len(words) < 60 and "month_from" not in intro and "(?P" not in intro, " ".join(words)
    how = page[page.index('<details class="keyhelp measure" id="src-how">'):page.index("</details>", page.index('id="src-how"'))]
    assert "month_from" in how and "re-reads every month stored with it" in how
    empty = page[page.index('id="src-empty"'):]
    empty = empty[:empty.index("</section>")]
    assert "One is created the first time you upload another budget tool's files." in empty and "so far everything" not in empty
    assert "export it to start your own" not in page and "Copy a profile from another install" in page   # one route to a first profile


def test_deleting_a_profile_asks_first_sits_apart_from_save_and_names_it(client, reset_db):
    from test_back_catalogue import save_tally
    reset_db(SAMPLE)
    pid = save_tally()
    page = client.get("/settings/sources").text
    panel = page[page.index(f'<section class="panel mt-4" id="src-p{pid}">'):page.index("</section>", page.index(f'id="src-p{pid}"'))]
    save_form = panel[:panel.index("</form>")]
    assert "/delete" not in save_form   # Delete is no longer a formaction beside Save
    m = re.search(rf'<form method="post" action="(/settings/sources/{pid}/delete)" id="src-p{pid}-delete" data-confirm="Delete the profile “Tally”\?', panel)
    assert m, panel
    assert '<button class="btn" type="submit">Delete Tally</button>' in panel   # the visible text is the name (WCAG 2.5.3, DS-A11Y-2)
    r = client.post(m.group(1), follow_redirects=True)
    assert "Deleted the profile “Tally”." in r.text


# ---------------------------------------------------------------- Set up a source profile: the error under its field (DS-FORM-1)
def test_a_profile_error_is_marked_on_its_field_and_the_banner_links_to_it(client, reset_db):
    from test_sources import BUD, TXN, bree_profile, form_for, pending_of, upload_pair
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    f = form_for(bree_profile(), pending_of(batch)); f["b_col_spent"] = ""
    page = client.post(f"/upload/map/{batch}", data=f).text
    assert re.search(r'<select id="b_col_spent" name="b_col_spent" aria-invalid="true" aria-describedby="b_col_spent-err">', page), page[:2000]
    assert '<p class="err" id="b_col_spent-err">Choose a column.</p>' in page
    # the banner takes focus, so the next Tab is its link to the field (a focused field below the fold is not seen)
    assert ('<p class="flash bad" role="alert" id="map-error" tabindex="-1" autofocus>Not saved: choose the Spent / actual column of the budget file.'
            ' <a href="#b_col_spent">Go to the field to fix</a>.') in page
    assert "autofocus" not in page[page.index("</p>", page.index('id="map-error"')):]
    assert page.count('aria-invalid="true"') == 1
    f = form_for(bree_profile(), pending_of(batch)); f["t_col_date"] = "No Such Column"
    page = client.post(f"/upload/map/{batch}", data=f).text
    assert 'aria-describedby="t_col_date-err"' in page and "“No Such Column” is not a column of this file." in page


def test_every_problem_in_both_sections_is_marked_at_once(client, reset_db):
    from test_sources import BUD, TXN, bree_profile, form_for, pending_of, upload_pair
    reset_db()
    batch = upload_pair(client, TXN.read_bytes(), BUD.read_bytes())
    f = form_for(bree_profile(), pending_of(batch))
    f.update(t_col_date="", t_col_group="", t_amount_mode="split", t_col_debit="", t_col_credit="", t_col_amount="", b_col_planned="")
    page = client.post(f"/upload/map/{batch}", data=f).text
    for fid in ("t_col_date", "t_col_group", "t_col_debit", "t_col_credit", "b_col_planned"):
        assert f'aria-describedby="{fid}-err"' in page, fid
    assert page.count('aria-invalid="true"') == 5
    assert ("Not saved: choose the Date and Group (budget category) columns of the transactions file; choose a Debit / money out "
            "or Credit / money in column (or both) of the transactions file; choose the Planned column of the budget file.") in page
    assert "(5 fields are marked)" in page and '<a href="#t_col_date">' in page


def test_profile_errors_name_their_fields():
    from pipeline import sources as src
    try:
        src.validate_profile({"name": "x", "transactions": {"columns": {"group": "G", "item": "I"}}, "budget": {"columns": {}}})
    except src.ProfileError as e:
        assert e.fields["transactions.date"] == "Choose a column." and {"budget.spent", "transactions.amount"} <= set(e.fields)   # all at once
    try:
        src.validate_profile({"name": " "})
    except src.ProfileError as e:
        assert e.fields["name"] == "Give the source a name." and str(e).startswith("give the source a name; ")


def test_discarding_staged_files_asks_first_and_the_batch_method_is_folded():
    assert 'data-confirm="Discard these {{ plan.files|length }} file' in _text("upload_map.html")
    batch = _text("upload_batch.html")
    assert 'data-confirm="Discard these {{ plan|length }} file' in batch
    method = batch.index('<details class="keyhelp" id="batch-method"><summary>How the files and months are found</summary>')
    assert method < batch.index('id="batch-table"')


# ---------------------------------------------------------------- Settings → Pipeline rules: a half-filled employer row
def test_a_half_filled_employer_row_is_refused_under_its_field_and_what_was_typed_comes_back(client, reset_db):
    from app import db
    reset_db(SAMPLE)
    with db.pool.connection() as conn:
        before = (db.get_setting(conn, "rules", {}) or {}).get("employers")
    r = client.post("/settings/rules/people", data={"people": "Rosie, Sam", "emp_match": ["hobbiton mill", "bree", ""], "emp_name": ["Hobbiton Mill", "", ""]},
                    follow_redirects=True)
    assert "Not saved: row 2 needs an employer name. Fill in both fields of a row, or clear both to remove it." in r.text
    assert re.search(r'name="emp_match" value="bree"[^>]*>', r.text)   # what was typed comes back
    assert 'aria-label="Employer name, employer 2" placeholder="add an employer" aria-invalid="true" aria-describedby="emp-2-err">' in r.text
    assert '<span class="err" id="emp-2-err">Row 2 needs an employer name.</span>' in r.text
    with db.pool.connection() as conn:
        assert (db.get_setting(conn, "rules", {}) or {}).get("employers") == before   # nothing saved
    r = client.post("/settings/rules/people", data={"people": "Rosie", "emp_match": ["", ""], "emp_name": ["Shire Post", ""]}, follow_redirects=True)
    assert "row 1 needs the words in the paycheck description" in r.text and 'id="emp-1-err"' in r.text
    r = client.post("/settings/rules/people", data={"people": "Rosie, Sam", "emp_match": ["Hobbiton Mill", ""], "emp_name": ["Hobbiton Mill", ""]}, follow_redirects=True)
    assert "Saved 2 people and 1 employer rule(s)." in r.text   # a full row and the blank one still save


# ---------------------------------------------------------------- Settings tables at phone width
def test_goals_lead_with_the_label_and_value_and_the_key_comes_last(client, reset_db):
    reset_db(SAMPLE)
    page = client.get("/settings").text
    assert 'data-kind="goals" data-fields="label,value,unit,note,key"' in page
    assert re.search(r'aria-label="Edit Debt-to-income cap"', page)   # a goal's buttons name it by its label
    js = (ROOT / "app" / "web" / "static" / "settings.js").read_text(encoding="utf-8")
    assert 'kind === "goals" ? ["key"]' in js   # the row is still found by its key


def test_wide_settings_tables_stack_their_actions_and_name_the_columns_out_of_sight():
    css = (ROOT / "app" / "web" / "static" / "app.css").read_text(encoding="utf-8")
    assert ":is(#sp-mapping, #sp-goals, #sp-events, #sp-accounts) table.edit td.acts .btn { display: block; width: 100%; }" in css
    js = (ROOT / "app" / "web" / "static" / "settings.js").read_text(encoding="utf-8")
    assert '"Scroll the table sideways for more columns "' in js and '"class": "muted scrollcue", "aria-hidden": "true"' in js


# ---------------------------------------------------------------- smaller findings
def test_the_draft_offer_ends_with_its_button_and_names_the_count(client, reset_db):
    t = _text("settings.html")
    offer = t[t.index('id="draft-offer"'):t.index("</p>", t.index('id="draft-offer"'))]
    assert offer.rstrip().endswith("</a>") and "Draft rows for the {{ unmapped }} unmapped item" in offer and "budget groups" not in offer
    draft = _text("mapping_draft.html")
    assert 'id="draft-err" role="alert" tabindex="-1"' in draft and "btn.disabled = n === 0" in draft


def test_small_settings_wording_fixes(client, reset_db):
    reset_db(SAMPLE)
    page = client.get("/settings").text
    assert "What the On the chart and New normal columns do" in page
    assert 'placeholder="add a phrase"' in page and "add: words in the paycheck" not in page
    assert "name,<wbr>kind,<wbr>type," in page   # the CSV header breaks after a comma, not inside a field name
    assert "on the chart\"> Hide</label>" in _text("settings.html") and "> hide</label>" not in _text("settings.html")   # as the column says
    roles = page[page.index('action="/settings/rules/roles"'):]
    assert "<span class=\"muted\">(none" not in roles[:roles.index("</form>")]   # the hint is help text, not part of a field's name
