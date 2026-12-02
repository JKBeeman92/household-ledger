"""Suggest a feature (#256): the fields of the page and the GitHub issue form they prefill.

The page never sends what is typed to this server. `app/web/static/suggest.js` builds the link to GitHub's new-issue form in the
browser, so the household's words reach neither a request nor the access log; nothing leaves the browser until the person
submits the form on github.com, under their own account. The server supplies only the repository and the app's version, which is
the one thing attached without being typed. Without script the page offers the form with only the version filled in
(`empty_url`). Each field's id is the `id` of a field in `.github/ISSUE_TEMPLATE/feature_request.yml`; a test keeps them equal.
"""
from __future__ import annotations
from urllib.parse import quote

from .config import settings

TEMPLATE = "feature_request.yml"
TITLE_PREFIX = "feat: "
URL_LIMIT = 2000   # characters in the whole link; GitHub answers a longer one with 414 somewhere above this, and documents no number

# (id, label, hint, rows): the form's four questions, in its order. `version` is the form's fifth field, filled by the app.
FIELDS = (
    ("question", "The question you're trying to answer about your money", "", 4),
    ("today", "What the app shows today, and what's missing", "", 4),
    ("where", "Where it belongs", "Which tab, page or setting, if you have a view.", 2),
    ("household", "Anything household-specific?", "Would other households want this too, or does it need a setting?", 3),
)


def repo() -> str:
    """FEEDBACK_REPO (owner/name); empty when the install takes no requests, which hides the page and its links."""
    return settings.feedback_repo


def new_issue_url(repo_name: str) -> str:
    return f"https://github.com/{repo_name}/issues/new"


def empty_url(repo_name: str, version: str) -> str:
    """The form with nothing typed: the title's prefix and the version. The link the page offers without script."""
    q = {"template": TEMPLATE, "title": TITLE_PREFIX, "version": version}
    return new_issue_url(repo_name) + "?" + "&".join(f"{k}={quote(v, safe='')}" for k, v in q.items())
