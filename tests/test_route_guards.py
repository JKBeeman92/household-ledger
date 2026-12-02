"""Every state-changing route needs an editor and the session's CSRF token, and no API token reaches it (#167, the 1.0.0 security pass).

The routes are enumerated from the app object itself, not from a list kept here, so a route added later is checked the day it is
added. A POST/PUT/PATCH/DELETE route passes only if `require_editor` or `require_editor_api` is in its dependency tree; the few that
legitimately differ are in ALLOWED below, each with the reason. Then each guarded route is called three ways: as a signed-in viewer
(with a valid CSRF token), as the editor without a token, and with an API token of the widest scope. All three are refused and
nothing in the database changes."""
from __future__ import annotations
import re

import pytest
from fastapi import Depends
from fastapi.routing import APIRoute, iter_route_contexts
from starlette.routing import Mount

from app import auth
from app.main import app
from conftest import TABLES, make_client
from test_api_tokens import make_token
from test_oidc import browser, idp, roles, sign_in, sql  # noqa: F401  (fixtures)

UNSAFE = frozenset({"POST", "PUT", "PATCH", "DELETE"})
GUARDS = {auth.require_editor, auth.require_editor_api}
# Routes that change state without the editor guard, on purpose. Keyed by (kind, path); a stale entry fails the test below.
ALLOWED = {
    # The MCP server (app/mcp_endpoint.py): a bare ASGI route that accepts any method. Its only credential is an API token, checked in
    # the endpoint (`read` scope for every tool, `read+review` for save_review, the one write); there is no session, so nothing to forge.
    ("route", "/mcp"),
    # Sign out: every signed-in user may end their own session, viewers too. It still needs the session's CSRF token (the app-level
    # check), so another site cannot sign anyone out (tests/test_oidc.py).
    ("api", "/logout"),
}
# Not listed because it is a GET route, outside this check, but it does change the session: /auth/callback finishes an OIDC sign-in
# (the state parameter is its CSRF defence, checked by authlib).
VIEWER_REFUSED = auth.Forbidden().detail
CSRF_REFUSED = "Your form expired or could not be verified. Reload the page and try again."
SAMPLE = {"month": "2026-09"}   # a value for each path parameter; anything else gets "1"


def _calls(dep):
    for d in dep.dependencies:
        yield d.call
        yield from _calls(d)


def unsafe_routes():
    """(kind, path, methods, route) for every route that accepts a state-changing method, from the app as it is mounted."""
    for rc in iter_route_contexts(app.router.routes):
        r = rc.original_route
        if isinstance(r, Mount):
            assert rc.path == "/static", f"a new mount at {rc.path}: check what it accepts and list it here"
            continue
        methods = set(rc.methods) if rc.methods is not None else set(UNSAFE)   # a bare Route without methods takes them all
        if methods & UNSAFE:
            yield ("api" if isinstance(r, APIRoute) else "route"), rc.path, methods & UNSAFE, r


def unguarded():
    return {(kind, path) for kind, path, _, r in unsafe_routes() if not (kind == "api" and GUARDS & set(_calls(r.dependant)))}


def guarded():
    for kind, path, methods, _ in unsafe_routes():
        if (kind, path) not in ALLOWED:
            url = re.sub(r"\{([^}:]+)(:[^}]*)?\}", lambda m: SAMPLE.get(m.group(1), "1"), path)
            for m in sorted(methods):
                yield m, url


def snapshot():
    """Every table's content, except the two that record use (a session's re-check time, a token's last use)."""
    out = {}
    for t in (t.strip() for t in TABLES.split(",")):
        if t not in ("auth_sessions", "api_tokens"):
            out[t] = sql(f"SELECT md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) h, count(*) n FROM {t} x")[0]
    return out


def test_every_state_changing_route_needs_an_editor():
    assert unguarded() == ALLOWED, "a state-changing route without require_editor / require_editor_api (or a stale ALLOWED entry)"
    assert len(list(guarded())) >= 60   # the enumeration sees the included routers, not just the app's own routes


def test_the_check_catches_a_new_unguarded_route():
    n = len(app.router.routes)
    app.add_api_route("/_guard_probe", lambda: {"ok": True}, methods=["POST"])
    app.add_api_route("/_guard_probe_ok", lambda: {"ok": True}, methods=["DELETE"], dependencies=[Depends(auth.require_editor)])
    try:
        found = unguarded()
        assert ("api", "/_guard_probe") in found and ("api", "/_guard_probe_ok") not in found
    finally:
        del app.router.routes[n:]
    assert ("api", "/_guard_probe") not in unguarded()


def test_a_viewer_is_refused_on_every_state_changing_route(roles, browser):
    assert sign_in(browser, roles, "rosie", "/").headers["location"] == "/"
    assert browser.get("/").status_code == 200   # signed in, as a viewer
    before = snapshot()
    for method, url in guarded():
        r = browser.request(method, url, headers={"Accept": "application/json"})   # with the session's CSRF token (make_client)
        assert r.status_code == 403 and r.json()["detail"] == VIEWER_REFUSED, (method, url, r.status_code, r.text[:200])
    assert snapshot() == before


def test_a_request_without_the_csrf_token_is_refused_on_every_state_changing_route(raw_client, reset_db):
    raw_client.get("/upload")   # a session (the dev user, an editor) with a token minted, which the requests below do not send
    before = snapshot()
    for method, url in guarded():
        for headers in ({"Accept": "application/json"}, {"Accept": "application/json", "X-CSRF-Token": "forged"}):
            r = raw_client.request(method, url, headers=headers)
            assert r.status_code == 403 and r.json()["detail"] == CSRF_REFUSED, (method, url, headers, r.status_code)
    assert snapshot() == before


@pytest.mark.parametrize("scope", sorted(auth.SCOPES))
def test_no_api_token_reaches_a_state_changing_route(client, reset_db, scope):
    """With the dev user's session cookie present too: a Bearer request is judged by its token alone, and no scope passes the guard."""
    tok = make_token(scope)
    before = snapshot()
    for method, url in guarded():
        r = client.request(method, url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"})
        refused = r.status_code == 403 or (r.status_code == 303 and r.headers["location"].startswith("/login"))
        assert refused and "set-cookie" not in r.headers, (method, url, r.status_code)
    assert snapshot() == before
