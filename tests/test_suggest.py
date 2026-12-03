"""Suggest a feature (#256): the issue form, the page, who may open it, FEEDBACK_REPO, and the link suggest.js builds (run in node)."""
from __future__ import annotations
from app.web_helpers import static_url
import dataclasses, json, re, shutil, subprocess
from urllib.parse import parse_qsl, urlsplit

import pytest
import yaml

from app import feedback
from app.config import Settings
from app.settings_export import app_version
from conftest import ROOT

FORM = yaml.safe_load((ROOT / ".github" / "ISSUE_TEMPLATE" / "feature_request.yml").read_text())
FORM_IDS = [b["id"] for b in FORM["body"] if b.get("id")]
needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
REPO, VERSION = "JKBeeman92/household-ledger", "1.0.0"


def build(*cases: dict) -> list[dict]:
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "suggest_harness.js"), str(ROOT / "app" / "web" / "static" / "suggest.js")],
                       input=json.dumps(list(cases)), capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def query(url: str) -> list[tuple[str, str]]:
    return parse_qsl(urlsplit(url).query, keep_blank_values=True)


def main_of(html: str) -> str:
    return html.split('<main id="main"')[1].split("</main>")[0]


@pytest.fixture
def no_repo(monkeypatch):
    monkeypatch.setattr(feedback, "settings", dataclasses.replace(feedback.settings, feedback_repo=""))


# ---- the issue form ----
def test_the_form_labels_its_issues_for_triage_and_has_only_prefillable_fields():
    assert FORM["labels"] == ["enhancement", "needs: triage"] and FORM["title"] == "feat: "
    assert FORM_IDS == ["question", "today", "where", "household", "version"]
    assert {b["type"] for b in FORM["body"] if b.get("id")} <= {"input", "textarea"}, "GitHub prefills only inputs and textareas"
    assert any(b["type"] == "markdown" and "monthly check-in, not a full financial tracker" in b["attributes"]["value"] for b in FORM["body"])
    assert not (ROOT / ".github" / "ISSUE_TEMPLATE" / "feature_request.md").exists()


def test_the_page_fields_are_the_form_fields():
    assert [f[0] for f in feedback.FIELDS] + ["version"] == FORM_IDS


# ---- the page ----
def test_page_has_the_warning_the_fields_and_a_link_that_works_without_script(client, reset_db):
    r = client.get("/suggest")
    assert r.status_code == 200
    html = r.text
    assert "This opens a public GitHub issue." in html and "Don't include amounts, names or anything from your books." in html
    fields = re.findall(r'data-field="(\w+)"', html)
    assert fields == ["title"] + FORM_IDS[:-1]
    for f in fields:   # every field has a visible label (DS-FORM-1)
        assert re.search(rf'<label for="f-{f}">[^<]+</label>', html) and f'id="f-{f}"' in html
    a = re.search(r'<a class="btn primary" id="suggest-open" href="([^"]+)" target="_blank" rel="noopener noreferrer"', html)
    assert a, "the link opens a new tab and sends no referrer or opener"
    href = a.group(1).replace("&amp;", "&")
    assert href.startswith(f"https://github.com/{REPO}/issues/new?")
    assert query(href) == [("template", "feature_request.yml"), ("title", "feat: "), ("version", app_version())]
    assert "<noscript>" in html and f'<script src="{static_url("suggest.js")}"></script>' in html
    assert f'data-repo="{REPO}" data-version="{app_version()}"' in html
    assert "<form" not in main_of(html), "Enter in a form would GET this page with the words in the URL, and so in the access log"
    assert client.get("/static/suggest.js").status_code == 200


def test_page_is_linked_from_the_footer_and_settings(client, reset_db):
    assert '<a href="/suggest">Suggest a feature</a>' in client.get("/").text.rsplit('class="foot"', 1)[1]
    assert '<a href="/suggest">Suggest a feature</a>' in client.get("/settings").text.split('class="linkrow muted"')[1].split("</p>")[0]


def test_empty_feedback_repo_hides_the_links_and_the_page(client, reset_db, no_repo):
    assert "/suggest" not in client.get("/").text and "/suggest" not in client.get("/settings").text
    r = client.get("/suggest", headers={"accept": "text/html"})
    assert r.status_code == 404 and "FEEDBACK_REPO is empty" in r.text


def test_page_is_get_only(client, reset_db):
    assert client.post("/suggest").status_code == 405


def test_feedback_repo_is_validated():
    ok = dict(auth_disabled=True, base_url="http://localhost")
    assert Settings(feedback_repo=REPO, **ok).validate() == []
    assert Settings(feedback_repo="", **ok).validate() == []
    for bad in ("household-ledger", "https://github.com/a/b", "a/b/c", "a b/c", "a/b?labels=x"):
        assert any("FEEDBACK_REPO" in p for p in Settings(feedback_repo=bad, **ok).validate()), bad


def test_empty_url_is_the_form_with_only_the_version():
    assert feedback.empty_url("o/r", "1.2.3") == "https://github.com/o/r/issues/new?template=feature_request.yml&title=feat%3A%20&version=1.2.3"


# ---- the link suggest.js builds ----
@needs_node
def test_link_carries_the_form_fields_in_order_and_nothing_else():
    r, = build({"repo": REPO, "version": VERSION, "fields": {"title": "  Show the quarter's savings rate ", "question": "How much did we save?\nAs a share.",
                                                             "today": "Only monthly", "where": "Quarter tab", "household": "Any household", "extra": "x"}})
    assert r["url"].startswith(f"https://github.com/{REPO}/issues/new?") and r["trimmed"] == []
    q = query(r["url"])
    assert [k for k, _ in q] == ["template", "title"] + FORM_IDS, "only the form's ids: labels= and the like can make GitHub answer 404"
    assert dict(q) == {"template": "feature_request.yml", "title": "feat: Show the quarter's savings rate", "question": "How much did we save?\nAs a share.",
                       "today": "Only monthly", "where": "Quarter tab", "household": "Any household", "version": VERSION}
    assert "%0A" in r["url"] and " " not in r["url"] and "+" not in r["url"]
    assert r["room"] == 2000 - len(r["url"])
    assert r["near"] is False, "the room left is shown only near the limit"


@needs_node
def test_link_encodes_reserved_characters_and_leaves_out_empty_fields():
    r, = build({"repo": REPO, "version": VERSION, "fields": {"title": "feat: a&b=c #1", "question": "50% of it? é 🧭 + more"}})
    assert dict(query(r["url"])) == {"template": "feature_request.yml", "title": "feat: a&b=c #1", "question": "50% of it? é 🧭 + more", "version": VERSION}
    assert "#" not in r["url"], "a # would end the query"
    empty, = build({"repo": REPO, "version": VERSION, "fields": {"title": "", "question": "   "}})
    assert empty["url"] == feedback.empty_url(REPO, VERSION), "with nothing typed, the same link the page offers without script"


@needs_node
def test_link_is_capped_and_says_what_was_cut():
    long = "word " * 600
    r, = build({"repo": REPO, "version": VERSION, "fields": {"title": "Short", "question": long, "today": "Fine", "household": "🧭" * 300}})
    assert len(r["url"]) <= 2000 and r["room"] >= 0
    cut = {t["id"]: t["cut"] for t in r["trimmed"]}
    assert set(cut) <= {"question", "household"} and cut["question"] > 0
    q = dict(query(r["url"]))
    assert q["version"] == VERSION and q["title"] == "feat: Short" and q["today"] == "Fine", "the version and the short fields survive"
    assert long.strip().startswith(q["question"]) and len(q["question"]) == len(long.strip()) - cut["question"]
    assert set(q.get("household", "")) <= {"🧭"}, "a cut never splits a character"
    assert len(q.get("household", "")) == 300 - cut.get("household", 0)
    # a smaller cap is honoured the same way, and about as much as fits is kept
    small, = build({"repo": REPO, "version": VERSION, "fields": {"question": "x" * 500}, "limit": 300})
    assert 290 <= len(small["url"]) <= 300 and [t["id"] for t in small["trimmed"]] == ["question"]


# ---- who may open it ----
from test_oidc import browser, idp, roles, sign_in  # noqa: E402,F401  (fixtures: a viewer and an editor signed in through the fake IdP)


def test_a_viewer_may_open_the_page_and_sees_its_footer_link(roles, browser):
    assert browser.get("/suggest").status_code == 307, "anonymous goes to sign-in"
    sign_in(browser, roles, "rosie", "/suggest")
    r = browser.get("/suggest")
    assert r.status_code == 200 and "This opens a public GitHub issue." in r.text
    assert '<a href="/suggest">Suggest a feature</a>' in browser.get("/").text.rsplit('class="foot"', 1)[1]


@needs_node
def test_room_left_is_flagged_only_within_15_percent_of_the_limit():
    """The count is of the encoded link, not of what was typed, so it is noise until the link nears the cap (ux-critique, #256)."""
    empty, roomy, close = build({"repo": REPO, "version": VERSION, "fields": {}},
                                {"repo": REPO, "version": VERSION, "fields": {"question": "x" * 1500}},
                                {"repo": REPO, "version": VERSION, "fields": {"question": "x" * 1750}})
    assert not empty["near"] and roomy["room"] >= 300 and not roomy["near"]
    assert 0 <= close["room"] < 300 and close["near"] and close["trimmed"] == []
    js = (ROOT / "app" / "web" / "static" / "suggest.js").read_text()
    assert "r.near && !r.trimmed.length" in js and "'Nearly full: the link has room for about '" in js


def test_page_calls_it_a_feature_request_and_says_the_title_is_needed(client, reset_db):
    """One name for one thing (DS-WORD-3): "feature request", with "GitHub issue" only in the public warning; no "feat:" jargon
    asked of the reader beyond saying it is added for them."""
    html = main_of(client.get("/suggest").text)
    assert ">Open the feature request on GitHub</a>" in html and "<h2>Your feature request</h2>" in html
    assert "the request" not in html and "Your request" not in html
    assert html.replace("/issues/new", "").count("issue") == 1 and "This opens a public GitHub issue." in html
    assert 'id="f-title-hint">Needed. A few words; we add "feat:" in front for you.</span>' in html
