"""Review cost guard, audit list and hand-editing. The provider is stubbed; nothing touches the network."""
from __future__ import annotations
import json, re
from markupsafe import escape

import pytest

from conftest import SAMPLE
from app import db, review, review_providers as rp
from app.web_helpers import month_text
from test_review_providers import Resp, SECTIONS, cfg, http  # noqa: F401  (fixtures)


@pytest.fixture
def month(client, reset_db, cfg, http):  # noqa: F811
    reset_db(SAMPLE)
    client.post("/upload", files=[("files", (p.name, p.read_bytes(), "text/csv")) for p in sorted(p for p in SAMPLE.glob("*.csv") if __import__("pipeline.filenames", fromlist=["x"]).is_export(p.name))])
    cfg(anthropic_api_key="k")
    http[1]["v"] = Resp({"content": [{"type": "text", "text": json.dumps(SECTIONS)}]})
    with db.pool.connection() as conn:
        return conn.execute("SELECT max(budget_month) m FROM source_files").fetchone()["m"]


def test_generate_form_goes_to_confirmation_and_post_needs_confirm(client, month, http):
    assert 'action="/reviews/confirm"' in client.get("/upload").text
    r = client.post("/review/generate", data={"month": month})
    assert r.status_code == 303 and r.headers["location"] == f"/reviews/confirm?month={month}"
    assert http[0] == []   # no provider call without confirmation


def test_confirmation_shows_month_and_token_estimate_then_generates(client, month, http):
    page = client.get(f"/reviews/confirm?month={month}").text
    with db.pool.connection() as conn:
        tokens = review.estimate_tokens(conn, month)
    assert month in page and f"{tokens:,}" in page and tokens > 100 and "Anthropic (" in page and http[0] == []
    assert client.post("/review/generate", data={"month": month, "confirm": "yes"}).status_code == 303
    assert len(http[0]) == 1
    assert "already exists" in client.get(f"/reviews/confirm?month={month}").text


def test_confirmation_unconfigured_and_bad_month(client, month, cfg):
    cfg(anthropic_api_key="")
    page = client.get(f"/reviews/confirm?month={month}").text
    # release ux-critique (DS-FORM-4): a page that cannot be answered states so, with the cause and the remedy, and the remedy is the
    # one primary button; no dead Write review, no cost bullets, no "This sends..."
    assert f'<h1 class="page-title">The {month_text(month)} review cannot be written yet</h1>' in page and "review?</h1>" not in page
    assert '<span class="status-chip">Not set up</span>Reviews are optional and not set up yet: no API key is added yet. Ask whoever runs the server to add the key and restart it.' in page and "ANTHROPIC_API_KEY" not in page
    assert page.count('class="btn primary"') == 1 and '<a class="btn primary" href="/reviews/provider">See the review provider</a>' in page
    assert " disabled>" not in page and 'id="gen-btn"' not in page and "This sends" not in page and "input tokens" not in page and "Not configured" not in page
    assert client.get("/reviews/confirm?month=nope").status_code == 303
    assert "January 1999 is not built yet" in client.get("/reviews/confirm?month=1999-01").text


def test_history_lists_prompt_and_model(client, month):
    client.post("/review/generate", data={"month": month, "confirm": "yes"})
    page = client.get("/reviews/history").text
    assert month in page and "Anthropic (" in page and "anthropic:" not in page and "ledger_totals" in page and "Calm." in page


def test_edit_marks_hand_edited_and_refreshes_dataset(client, month):
    client.post("/review/generate", data={"month": month, "confirm": "yes"})
    assert ">Hand-edited<" not in client.get("/reviews/history").text
    assert "Calm." in client.get(f"/reviews/edit/{month}").text
    r = client.post(f"/reviews/edit/{month}", data={"heading": ["The month", "Plan", ""], "text": ["Rather calm, actually.", "Trim.", ""]})
    assert r.status_code == 303
    with db.pool.connection() as conn:
        row = conn.execute("SELECT sections, hand_edited_at, prompt FROM reviews WHERE month=%s", (month,)).fetchone()
        ds = conn.execute("SELECT rows FROM datasets WHERE name='review'").fetchone()["rows"]
    assert row["hand_edited_at"] and row["prompt"] and [s["order"] for s in row["sections"]] == [1, 2]
    assert [d["text"] for d in ds if d["m"] == month] == ["Rather calm, actually.", "Trim."]
    assert "<span class=\"status-chip\">Hand-edited</span>" in client.get("/reviews/history").text
    assert "discards your edits" in client.get(f"/reviews/confirm?month={month}").text
    client.post("/review/generate", data={"month": month, "confirm": "yes"})   # regenerating clears the mark
    with db.pool.connection() as conn:
        assert conn.execute("SELECT hand_edited_at FROM reviews WHERE month=%s", (month,)).fetchone()["hand_edited_at"] is None


def test_edit_rejects_incomplete_and_unknown(client, month):
    client.post("/review/generate", data={"month": month, "confirm": "yes"})
    for data in ({"heading": ["Only heading"], "text": [""]}, {"heading": [""], "text": [""]}):
        assert "Not saved" in client.get(client.post(f"/reviews/edit/{month}", data=data).headers["location"]).text
    with db.pool.connection() as conn:
        assert conn.execute("SELECT hand_edited_at FROM reviews WHERE month=%s", (month,)).fetchone()["hand_edited_at"] is None
    assert client.get("/reviews/edit/1999-01").status_code == 404
    assert client.post("/reviews/edit/..%2Fx", data={"heading": ["a"], "text": ["b"]}).status_code == 404


def test_audit_routes_need_editor(client, reset_db, monkeypatch):
    from app.config import settings
    import dataclasses, app.auth as auth
    monkeypatch.setattr(auth, "settings", dataclasses.replace(settings, auth_disabled=False))
    for path in ("/reviews/history", "/reviews/confirm?month=2026-01", "/reviews/edit/2026-01"):
        assert client.get(path).status_code == 307


def test_instructions_default_edit_reset_and_used_by_provider(client, month, http):
    with db.pool.connection() as conn:
        assert review.instructions(conn) == review.SYSTEM
    assert review.SYSTEM[:40] in client.get("/reviews/prompt").text.replace("&#34;", '"')
    assert client.post("/reviews/prompt", data={"instructions": "Emphasise debt payoff.\r\n"}).status_code == 303
    with db.pool.connection() as conn:
        assert review.instructions(conn) == "Emphasise debt payoff."
    assert "(customised)" in client.get("/reviews/prompt").text
    client.post("/review/generate", data={"month": month, "confirm": "yes"})
    assert "Emphasise debt payoff." in json.dumps(http[0][0], default=str)
    client.post("/reviews/prompt/reset")
    with db.pool.connection() as conn:
        assert review.instructions(conn) == review.SYSTEM and db.get_setting(conn, review.SETTING) is None


def test_blank_or_builtin_text_clears_override_and_long_is_rejected(client, month):
    client.post("/reviews/prompt", data={"instructions": "x"})
    client.post("/reviews/prompt", data={"instructions": "  "})
    with db.pool.connection() as conn:
        assert db.get_setting(conn, review.SETTING) is None
    assert "Not saved" in client.get(client.post("/reviews/prompt", data={"instructions": "x" * 20001}).headers["location"]).text


def test_prompt_preview_is_exact_context_without_provider_call(client, month, http):
    with db.pool.connection() as conn:
        exact = review.prompt_for(conn, month)
    page = client.get(f"/reviews/prompt?month={month}").text
    assert str(escape(exact)) in page and http[0] == []
    assert "January 1999 is not built yet. Upload its files on Close a month" in client.get("/reviews/prompt?month=1999-01").text
    bad = client.get("/reviews/prompt?month=bad").text
    assert "Pick a budget month" in bad and '<h2 id="preview-h">This month cannot be previewed</h2>' in bad and ">No preview<" not in bad


def test_context_carries_prior_review_life_events_and_goal_confirmations(client, month):
    prev = review._month_before(month)
    secret = {"transactions", "merchant", "memo"}
    with db.pool.connection() as conn:
        base = review.build_context(conn, month)["continuity"]
        assert base["prior_review"] is None and base["life_events"] == {prev: [], month: []}
        conn.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES (%s,'m',%s,'p')", (prev, json.dumps([{"order": 1, "heading": "Plan", "text": "Cut dining out by $50. " + "x" * 3000}])))
        conn.execute("INSERT INTO life_events (month, label) VALUES (%s,'Moved to Bywater'),(%s,'New job at the mill'),('1999-01','Old news')", (prev, month))
        conn.execute("INSERT INTO goals (key, value, unit, label, confirmed_at) VALUES ('giving_floor', 10, '%', 'Giving floor', '2026-03-04T10:00:00Z') ON CONFLICT (key) DO UPDATE SET value=10, unit='%', label='Giving floor', confirmed_at='2026-03-04T10:00:00Z'")
        conn.execute("INSERT INTO goals (key, value, unit, label) VALUES ('unasked', 1, '', 'Never confirmed') ON CONFLICT (key) DO NOTHING")
        conn.commit()
        ctx = review.build_context(conn, month)
        sent = review.prompt_for(conn, month)
    c = ctx["continuity"]
    assert c["prior_review"][0]["heading"] == "Plan" and c["prior_review"][0]["text"].startswith("Cut dining out") and len(c["prior_review"][0]["text"]) == review.SECTION_CHARS
    assert c["life_events"] == {prev: [{"label": "Moved to Bywater"}], month: [{"label": "New job at the mill"}]}
    assert [g["key"] for g in c["goal_confirmations"]] == ["giving_floor"]
    assert c["goal_confirmations"][0] == {"key": "giving_floor", "label": "Giving floor", "value": 10.0, "unit": "%", "confirmed": "2026-03-04"}
    assert "Old news" not in sent and not any(k in ctx for k in secret)
    assert "decisions" in review.SYSTEM and "the household's decisions" in c["note"] and "suggested change" not in c["note"]   # #155: its own decisions


def test_customised_prompt_is_kept_and_preview_shows_continuity(client, month):
    client.post("/reviews/prompt", data={"instructions": "Emphasise debt payoff."})
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO life_events (month, label) VALUES (%s,'Second breakfast habit')", (month,)); conn.commit()
        assert review.instructions(conn) == "Emphasise debt payoff."
    page = client.get(f"/reviews/prompt?month={month}").text
    assert "Second breakfast habit" in page and "prior_review" in page and "input tokens" in page


def test_confirm_page_shows_waiting_state_and_guards_a_second_send(client, month, http):
    """The POST waits for the whole reply: the page must say it is waiting, and a second click must not send (and pay for) it again."""
    t = client.get(f"/reviews/confirm?month={month}").text
    assert 'id="gen-form"' in t and 'id="gen-btn"' in t
    # DS-A11Y-6 (release ux-critique): the live region holds the one sentence; the ticking elapsed time is a sibling outside it
    assert '<p class="muted" id="gen-wait" hidden><span id="gen-status" role="status" aria-live="polite" data-label="' in t
    assert '</span> <span id="gen-elapsed" class="mono"></span></p>' in t
    script = t[t.index("const form = document.getElementById('gen-form')"):]
    assert "elapsed.textContent = `${Math.floor(s / 60)}" in script and "status.textContent = `Starting the review with ${status.dataset.label}…`" in script
    assert not re.search(r"status\.textContent = `[^`]*\$\{(mm|ss|s)\b", script)   # no time in the sentence the region announces
    assert "waits for the whole reply" not in t   # the route queues the job and redirects at once
    assert "form.dataset.sent" in t and "e.preventDefault()" in t and "nonce=" in t.split("form.dataset.sent")[0].rsplit("<script", 1)[1]


def test_one_name_for_writing_a_review_and_cancel_returns_where_it_came_from(client, reset_db):
    """#192: "Write review" and "Review provider" everywhere; Cancel and Save land where the person pressed the link."""
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"
    text = "\n".join(p.read_text() for p in root.rglob("*.html"))
    for old in ("Generate review", "Send and generate", "Write one", ">Write again<", "Provider settings", "Generate the "):
        assert old not in text, old
    from app import db
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES ('2025-01', 'm', '[{\"order\":1,\"heading\":\"H\",\"text\":\"T\"}]'::jsonb, 'p')"); conn.commit()
    page = client.get("/reviews/edit/2025-01?back=/reviews").text
    assert 'name="back" value="/reviews"' in page and 'class="btn ml-2" href="/reviews"' in page
    r = client.post("/reviews/edit/2025-01", data={"heading": ["H2"], "text": ["T2"], "back": "/reviews"})
    assert r.headers["location"] == "/reviews"
    assert 'href="/checkin/2025-01#step-review"' in client.get("/reviews/confirm?month=2025-01&back=/checkin/2025-01%23step-review").text
    assert client.post("/reviews/edit/2025-01", data={"heading": ["H"], "text": ["T"], "back": "//evil.example"}).headers["location"] == "/"
    hist = client.get("/reviews/history").text
    assert 'href="/reviews/provider">Review provider' in hist and 'aria-label="Edit sections of the January 2025 review"' in hist


def test_write_review_again_and_back_to_the_check_in(client, reset_db, cfg, http):  # noqa: F811
    """#192: a stored review makes the act "Write review again"; a send started from the check-in returns to its Review step."""
    from conftest import GOLDEN, upload_files
    from app import db
    cfg(anthropic_api_key="k")   # the page asks only when a provider is ready (DS-FORM-4)
    upload_files(client, GOLDEN / "exports")
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES ('2025-01', 'm', '[{\"order\":1,\"heading\":\"H\",\"text\":\"T\"}]'::jsonb, 'p')"); conn.commit()
    page = client.get("/reviews/confirm?month=2025-01&back=/checkin/2025-01%23step-review").text
    assert "review again?</h1>" in page and 'data-label="Write review again"' in page and 'name="back" value="/checkin/2025-01#step-review"' in page
    r = client.post("/review/generate", data={"month": "2025-01", "confirm": "yes", "back": "/checkin/2025-01#step-review"})
    assert r.headers["location"] in ("/checkin/2025-01#step-review", "/upload#review-job")   # no provider here: the flash says why, on Close a month or the step
    r = client.post("/review/generate", data={"month": "2025-01", "confirm": "yes", "back": "//evil.example"})
    assert r.headers["location"] == "/"


# ---------------------------------------------------------------- 1.0.0 UX re-check: review errors in plain words, the spare section, h3 size
def test_an_unbuilt_month_is_named_in_words_and_the_page_states_it(client, month):
    """207-65 (DS-WORD-4, DS-WORD-6, DS-FORM-4): the month is written for people, the heading is a statement rather than a question
    the page cannot answer, and the remedy is the one primary button."""
    page = client.get("/reviews/confirm?month=1999-01").text
    assert '<h1 class="page-title">The January 1999 review cannot be written yet</h1>' in page and "review?</h1>" not in page
    assert "January 1999 is not built yet. Upload its files on Close a month and rebuild first." in page
    assert "1999-01 is" not in page and "not a built month" not in page
    assert page.count('class="btn primary"') == 1 and '<a class="btn primary" href="/upload">Close a month</a>' in page
    prompt = client.get("/reviews/prompt?month=1999-01").text
    assert "January 1999 is not built yet" in prompt and "1999-01 is" not in prompt and "first.." not in prompt
    with db.pool.connection() as conn, pytest.raises(review.MonthNotBuilt) as e:
        review.build_context(conn, "1999-01")
    assert isinstance(e.value, ValueError) and e.value.month == "1999-01"   # callers that catch ValueError still do


def test_edit_form_names_each_section_and_marks_the_spare_one(client, month):
    """207-68 (DS-FORM-3): each section is a fieldset named by its legend; the blank one at the end says it is optional."""
    client.post("/review/generate", data={"month": month, "confirm": "yes"})
    page = client.get(f"/reviews/edit/{month}").text
    n = len(SECTIONS["sections"])
    assert page.count('<fieldset class="panel mt-3 review-section">') == n + 1
    assert all(f"<legend>Section {i}</legend>" in page for i in range(1, n + 1)) and f"<legend>Section {n + 1}</legend>" not in page
    assert page.count("<legend>Add a section (optional)</legend>") == 1 and 'id="spare-hint"' in page
    assert f'<label for="h{n + 1}">Heading</label>' in page and ">Heading 1<" not in page
    assert page.index("Add a section (optional)") > page.index(f"<legend>Section {n}</legend>")
    # a refused save brings back what was typed; a blank last section is still the optional one, and is not marked as an error
    r = client.post(f"/reviews/edit/{month}", data={"heading": ["Only heading", ""], "text": ["", ""]})
    again = client.get(r.headers["location"]).text
    assert "<legend>Section 1</legend>" in again and "<legend>Add a section (optional)</legend>" in again
    assert 'value="Only heading"' in again and 'aria-invalid="true" aria-describedby="e1"' in again and 'id="e2"' not in again
    # a section cleared in the middle comes back saying it will be removed, not as one left unfilled; the spare stays optional
    r = client.post(f"/reviews/edit/{month}", data={"heading": ["Kept", "", "Half", ""], "text": ["Body", "", "", ""]})
    mid = client.get(r.headers["location"]).text
    assert "<legend>Section 2 (will be removed)</legend>" in mid and 'id="gone2"' in mid and 'aria-describedby="gone2"' in mid
    assert "<legend>Section 3</legend>" in mid and "<legend>Add a section (optional)</legend>" in mid and 'id="gone4"' not in mid


def test_an_h3_in_a_panel_is_on_the_type_scale():
    """207-23 (DS-TYPE-1): an h3 inside a sheet (Reset on the instructions page, Recent reviews, a stored review's sections) took the
    browser's 1.17em, which is not on the scale."""
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "app" / "web" / "static" / "app.css").read_text()
    rule = re.search(r"^\.panel h3 \{([^}]*)\}", css, re.M)
    assert rule and "font-size: var(--text-body)" in rule.group(1) and "font-weight: var(--weight-strong)" in rule.group(1)
    legend = re.search(r"^fieldset\.panel > legend \{([^}]*)\}", css, re.M)
    assert legend and "font-size: var(--text-heading)" in legend.group(1)


def test_one_empty_state_on_the_list_and_history(client, reset_db, cfg):
    """207-66, 207-69: /reviews and /reviews/history share one empty state (DS-EMPTY-1). It says what a review is and where it
    shows, and its one button is the first step: set up a provider, write the newest month's review, or close a month."""
    cfg(anthropic_api_key="")
    for path in ("/reviews", "/reviews/history"):
        page = client.get(path).text
        assert "No reviews yet. A review is a few short paragraphs" in page and "Last month tab" in page, path
        assert "once its files are loaded" not in page and 'href="/upload#review"' not in page, path
        assert '<span class="status-chip">Not set up</span>Reviews are optional and not set up yet: no API key is added yet. Ask whoever runs the server to add the key and restart it.' in page and "ANTHROPIC_API_KEY" not in page, path
        assert 'class="btn primary" href="/reviews/provider">See the review provider<' in page and "Reviews are written by" not in page, path
    cfg(anthropic_api_key="k")
    for path in ("/reviews", "/reviews/history"):
        page = client.get(path).text
        assert "Not ready" not in page and 'class="btn primary" href="/upload">Close a month<' in page, path
    from conftest import GOLDEN, upload_files
    upload_files(client, GOLDEN / "exports")
    with db.pool.connection() as conn:
        latest = conn.execute("SELECT max(budget_month) m FROM source_files").fetchone()["m"]
    for path in ("/reviews", "/reviews/history"):
        page = client.get(path).text
        assert f'class="btn primary" href="/reviews/confirm?month={latest}&amp;back={path}">Write the ' in page, path


def test_list_leads_with_reviews_and_names_the_provider_for_people(client, reset_db, cfg):
    """207-67: /reviews opens with the reviews; who writes them is a muted line after them, in people's words, with no raw
    `name:model` id, here or in a stored review's meta line (DS-FIRST-1, DS-WORD-3)."""
    from conftest import GOLDEN, upload_files
    upload_files(client, GOLDEN / "exports")   # the confirm page shows the stored review only for a month that is loaded
    cfg(anthropic_api_key="", review_model="model-x")
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES ('2025-01', 'anthropic:model-x', '[{\"order\":1,\"heading\":\"H\",\"text\":\"T\"}]'::jsonb, 'p')"); conn.commit()
    page = client.get("/reviews").text
    assert "anthropic:model-x" not in page and "(not configured" not in page
    assert "Reviews are written by" not in page   # no provider can write them: the page does not say who does
    assert "· Anthropic (model-x) ·" in page and '<span class="status-chip">Not set up</span>Reviews are optional and not set up yet: no API key is added yet.' in page
    cfg(anthropic_api_key="k", review_model="model-x")
    page = client.get("/reviews").text
    assert page.index('class="review-list"') < page.index("Reviews are written by Anthropic (model-x).") < page.index('href="/reviews/provider"')
    for path in ("/reviews/history", "/reviews/provider", "/reviews/confirm?month=2025-01"):
        assert "anthropic:model-x" not in client.get(path).text and "Anthropic (model-x)" in client.get(path).text, path
    assert rp.display_of("ollama:llama-x") == "Ollama (local) (llama-x)" and rp.display_of("m") == "m" and rp.display_of("") == ""
    with db.pool.connection() as conn:   # a job in flight names its writer the same way, on the list and on Close a month
        conn.execute("INSERT INTO review_jobs (month, state, requested_by, provider) VALUES ('2025-01', 'running', 'x', 'anthropic:model-x')"); conn.commit()
    for path in ("/reviews", "/upload"):
        page = client.get(path).text
        assert "anthropic:model-x" not in page and "being written by Anthropic (model-x)" in page, path


def test_provider_status_and_hand_edit_are_stamps(client, reset_db, cfg):
    """207-71: the provider's status and a hand edit are stamps (DS-STATUS-1), each followed by plain text, on every review page."""
    cfg(anthropic_api_key="")
    page = client.get("/reviews/provider").text
    assert '<span class="status-chip">Not set up</span>Reviews are optional. ANTHROPIC_API_KEY is not set.' in page and "Not configured:" not in page
    cfg(anthropic_api_key="k")
    page = client.get("/reviews/provider").text
    assert '<span class="status-chip ok">Ready</span><strong>Anthropic (' in page and "Ready:" not in page
    from conftest import GOLDEN, upload_files
    upload_files(client, GOLDEN / "exports")
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO reviews (month, model, sections, prompt, hand_edited_at) VALUES ('2025-01', 'anthropic:m', '[{\"order\":1,\"heading\":\"H\",\"text\":\"T\"}]'::jsonb, 'p', now())"); conn.commit()
    for path in ("/reviews", "/reviews/history", "/reviews/confirm?month=2025-01"):
        page = client.get(path).text
        assert '<span class="status-chip">Hand-edited</span>' in page and "· hand-edited" not in page and "<strong>hand-edited</strong>" not in page, path


def test_list_and_history_name_the_month_in_each_disclosure(client, reset_db, cfg):
    """ux-critique on this branch (DS-A11Y-2): a repeated disclosure says which review it opens, without its neighbours. The
    history counts sections in the singular for one, in stored order, as the list does."""
    cfg(anthropic_api_key="k")
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES ('2025-01', 'anthropic:m', "
                     "'[{\"order\":2,\"heading\":\"Second\",\"text\":\"B\"},{\"order\":1,\"heading\":\"First\",\"text\":\"A\"}]'::jsonb, 'p'), "
                     "('2025-02', 'anthropic:m', '[{\"order\":1,\"heading\":\"Only\",\"text\":\"T\"}]'::jsonb, 'p')"); conn.commit()
    page = client.get("/reviews").text
    assert "Read all of it<" not in page and "<summary>Read all of the January 2025 review</summary>" in page and "Read all of the February 2025 review" in page
    assert '<a href="/reviews/prompt">Review instructions</a>' in page
    hist = client.get("/reviews/history").text
    assert 'aria-label="Show sections of the January 2025 review">Show sections<' in hist and 'aria-label="Show prompt for the February 2025 review">Show prompt<' in hist
    assert "· 1 section ·" in hist and "· 2 sections ·" in hist and "1 sections" not in hist
    assert hist.index("<h3>First</h3>") < hist.index("<h3>Second</h3>")


@pytest.mark.parametrize("env, says", [
    ({"anthropic_api_key": ""}, "ANTHROPIC_API_KEY is not set. Add the key to the server&#39;s .env and restart the container."),
    ({"review_provider": "ollama", "review_base_url": "", "review_model_explicit": "m"}, "REVIEW_BASE_URL is not set. Enter a Base URL under Provider and model, then save."),
    ({"review_provider": "ollama", "review_base_url": "http://o:11434", "review_model_explicit": ""}, "REVIEW_MODEL is not set. Enter a Model under Provider and model, then save."),
])
def test_not_ready_says_the_remedy_for_its_cause(client, reset_db, cfg, env, says):
    """ux-critique (DS-WORD-4): only a missing key sends the household to .env; a model or base URL is fixed in the form beside it."""
    cfg(**env)
    assert '<span class="status-chip">Not set up</span>Reviews are optional. ' + says in client.get("/reviews/provider").text


def test_a_refused_provider_save_keeps_what_was_typed_under_its_field(client, reset_db, cfg):
    """ux-critique (DS-FORM-1): a bad base URL is kept as typed, its error sits under the field, and the field is aria-invalid.
    Nothing is saved; the next visit shows the saved values again."""
    r = client.post("/reviews", data={"provider": "ollama", "model": "llama-x", "base_url": "ftp://x"})
    assert r.status_code == 303
    page = client.get(r.headers["location"]).text
    assert "Not saved: see the field below." in page and 'value="ftp://x"' in page and 'value="llama-x"' in page
    assert 'aria-invalid="true" aria-describedby="base_url-err base-url-h"' in page
    assert '<span class="err" id="base_url-err">The base URL must start with http:// or https://.</span>' in page
    assert '<option value="ollama" selected>' in page
    with db.pool.connection() as conn:
        assert db.get_setting(conn, rp.SETTING, None) is None
    page = client.get("/reviews/provider").text
    assert 'value="ftp://x"' not in page and "aria-invalid" not in page
    page = client.get(client.post("/reviews", data={"provider": "nope"}).headers["location"]).text
    assert 'id="provider" name="provider" aria-invalid="true" aria-describedby="provider-err"' in page and 'id="provider-err">Unknown provider nope' in page


def test_writing_timer_is_outside_the_live_region_and_a_failure_says_what_to_do(client, reset_db, cfg):
    """ux-critique (DS-A11Y-6, WCAG 4.1.3): the elapsed count ticks outside role=status. A failed review gives its cause and a
    remedy on Close a month and on the list, and the stored causes no longer say "generate" or "write it again" (DS-WORD-3, -4)."""
    cfg(anthropic_api_key="k")
    from conftest import GOLDEN, upload_files
    upload_files(client, GOLDEN / "exports")
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO review_jobs (month, state, requested_by, provider) VALUES ('2025-01', 'running', 'x', 'anthropic:m')"); conn.commit()
    page = client.get("/upload").text
    job = page[page.index('id="review-job"'):]
    job = job[:job.index("</div>")]
    status = job[job.index('role="status"'):]
    status = status[:status.index("</p>")]
    assert "being written by Anthropic (m)" in status and "data-elapsed" not in status and "data-elapsed" in job
    assert "aria-live" not in job
    with db.pool.connection() as conn:
        conn.execute("UPDATE review_jobs SET state='failed', error='could not reach the provider'"); conn.commit()
    for path in ("/upload", "/reviews"):
        page = client.get(path).text
        assert "review failed: could not reach the provider." in page, path
        assert "to try again; if it fails the same way, check the <a href=\"/reviews/provider\">Review provider</a>." in page, path
    assert ">Write it again<" not in client.get("/reviews").text and "Press Write review again to try again" in client.get("/reviews").text
    import inspect
    assert "generate again" not in inspect.getsource(rp) and "write it again" not in inspect.getsource(review)


def test_unset_provider_is_neutral_and_names_no_variable_to_an_editor(client, reset_db, cfg):
    """ux-marketing-7/8: an optional feature that is off is "Not set up" (no red chip), with one line on turning it on, and the list pages
    do not show an environment variable; the admin's provider page still names it."""
    cfg(anthropic_api_key="")
    for path in ("/reviews", "/reviews/history"):
        page = client.get(path).text
        assert "Not ready" not in page and "ANTHROPIC_API_KEY" not in page and "Ask whoever runs the server to add the key" in page and "Turn them on under" not in page and "Reviews are written by" not in page, path
    assert "ANTHROPIC_API_KEY is not set" in client.get("/reviews/provider").text


def test_setup_line_remedy_fits_the_cause():
    """A missing key is fixed on the server, not in the Review provider form (DS-WORD-4): the line and its button say so."""
    assert "Ask whoever runs the server" in rp.setup_line("ANTHROPIC_API_KEY is not set") and "under Review provider" not in rp.setup_line("ANTHROPIC_API_KEY is not set")
    assert rp.setup_action("ANTHROPIC_API_KEY is not set") == "See the review provider"
    assert rp.setup_line("REVIEW_MODEL is not set").endswith("Enter a Model under Review provider.")
    assert rp.setup_line("REVIEW_BASE_URL is not set").endswith("Enter a Base URL under Review provider.")
    assert rp.setup_action("REVIEW_MODEL is not set") == "Set up a review provider" and rp.setup_line(None) is None
