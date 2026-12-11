"""MCP server (#33): token-only, derived datasets only, one separately guarded write tool."""
from __future__ import annotations
import asyncio, dataclasses, json
from contextlib import asynccontextmanager

import httpx2   # mcp 2.x takes an httpx2 client (#88); a plain httpx one is not what its transport is written for
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from starlette.applications import Starlette
from starlette.routing import Route

from app import mcp_endpoint
from conftest import GOLDEN
from test_api_tokens import bearer, make_token, sql

URL = "http://testserver/mcp"
READ_TOOLS = {"list_months", "get_dataset", "month_summary", "category_trend", "goals", "review", "review_instructions"}
SECTIONS = [{"order": 1, "heading": "The month in one line", "text": "A quiet month in Hobbiton."}, {"heading": "Next month", "text": "Keep the garden envelope as it is."}]


@pytest.fixture
def loaded(client, reset_db):
    """The golden household, loaded and rebuilt synchronously (an upload rebuilds in the background, which would race the test)."""
    from app import db
    from pipeline.run_pipeline import import_dir
    with db.pool.connection() as conn:
        import_dir(conn, GOLDEN / "exports")


@pytest.fixture
def auth_on(monkeypatch):
    from app import auth
    monkeypatch.setattr(auth, "settings", dataclasses.replace(auth.settings, auth_disabled=False))


def mcp_session(token: str | None, fn):
    """Run fn(session) in an in-process MCP client session against a fresh endpoint (its own session manager, this event loop)."""
    async def go():
        ep = mcp_endpoint.McpEndpoint()
        async with ep.run():
            http = httpx2.AsyncClient(transport=httpx2.ASGITransport(app=Starlette(routes=[Route("/mcp", ep)])), headers=bearer(token) if token else {})
            async with http, streamable_http_client(URL, http_client=http) as (r, w), ClientSession(r, w) as s:
                await s.initialize()
                return await fn(s)
    return asyncio.run(go())


def call(token, name, args=None):
    async def fn(s):
        res = await s.call_tool(name, args or {})
        if res.is_error:   # 2.x names the result fields in snake_case; the wire is still camelCase (isError below)
            return True, res.content[0].text
        sc = res.structured_content
        if sc is None:
            try:
                return False, json.loads(res.content[0].text)
            except ValueError:
                return False, res.content[0].text
        return False, sc["result"] if set(sc) == {"result"} else sc
    return mcp_session(token, fn)


def test_lists_the_tools_with_a_read_token(loaded):
    async def fn(s):
        return {t.name for t in (await s.list_tools()).tools}
    assert mcp_session(make_token(), fn) == READ_TOOLS | {"save_review"}


def test_every_read_tool_answers(loaded):
    tok = make_token()
    err, months = call(tok, "list_months")
    assert not err and months and set(months[0]) == {"month", "income", "spend", "debt", "net", "has_review"}
    m = months[0]["month"]
    err, ds = call(tok, "get_dataset", {"name": "monthly"})
    assert not err and any(r["m"] == m for r in ds)
    err, summ = call(tok, "month_summary", {"m": m})
    assert not err and summ["month"] == m and summ["totals"]["m"] == m and summ["categories"] and summ["envelopes"] and summ["has_review"] is False
    cat = summ["categories"][0]["category"]
    err, trend = call(tok, "category_trend", {"category": cat.lower(), "months": 3})
    assert not err and 1 <= len(trend) <= 3 and all(r["category"] == cat for r in trend) and [r["month"] for r in trend] == sorted(r["month"] for r in trend)
    err, g = call(tok, "goals")
    assert not err and g and "key" in g[0]
    err, text = call(tok, "review_instructions")
    assert not err and "month-close review" in text
    err, text = call(tok, "review", {"m": m})
    assert err and "no review is stored" in text


def test_bad_arguments_are_tool_errors(loaded):
    tok = make_token()
    for name, args, why in [("get_dataset", {"name": "ledger"}, "unknown dataset"), ("month_summary", {"m": "2999-01"}, "not a built month"),
                            ("month_summary", {"m": "March"}, "YYYY-MM"), ("category_trend", {"category": "Nope"}, "unknown category"),
                            ("category_trend", {"category": "Food", "months": 0}, "1 to 120")]:
        err, text = call(tok, name, args)
        assert err and why in text, (name, text)


def test_transactions_merchants_and_notes_are_never_served(loaded):
    tok = make_token()
    async def fn(s):
        return {t.name for t in (await s.list_tools()).tools}
    assert not any("transaction" in n for n in mcp_session(tok, fn))
    assert "verify" not in mcp_endpoint.DATASETS and "ledger" not in mcp_endpoint.DATASETS and "transactions" not in mcp_endpoint.DATASETS
    assert "balances" not in mcp_endpoint.DATASETS   # names accounts (#143); balance_totals is the same by type
    err, text = call(tok, "get_dataset", {"name": "balances"})
    assert err and "unknown dataset" in text
    err, rows = call(tok, "get_dataset", {"name": "balance_totals"})
    assert not err and rows and not any("account" in r for r in rows)
    err, text = call(tok, "get_dataset", {"name": "verify"})
    assert err and "unknown dataset" in text
    assert "payoff" not in mcp_endpoint.DATASETS   # names accounts (#144); coming_up is served with its public labels
    err, text = call(tok, "get_dataset", {"name": "payoff"})
    assert err and "unknown dataset" in text
    accounts = {r["name"] for r in sql("SELECT name FROM accounts")}
    err, rows = call(tok, "get_dataset", {"name": "coming_up"})
    assert not err and all(set(r) == {"m", "kind", "label", "amount", "source"} for r in rows)
    assert not any(a in json.dumps(rows) for a in accounts)
    assert "by_person" in mcp_endpoint.DATASETS   # #156: each person's earned and own-envelope figures; their accounts stay on the page
    err, rows = call(tok, "get_dataset", {"name": "by_person"})
    assert not err and {r["who"] for r in rows} == {"Rosie", "Sam", "Household"} and not any(a in json.dumps(rows) for a in accounts)
    assert all(set(r) == {"m", "who", "earned", "earned_share", "earned_change", "spent", "spent_change"} for r in rows)
    names = {r["name"] for r in sql("SELECT name FROM datasets")}
    for n in names & set(mcp_endpoint.DATASETS):
        err, rows = call(tok, "get_dataset", {"name": n})
        assert not err and "merchant" not in json.dumps(rows).lower()


def test_before_after_is_served_with_the_event_label_and_derived_figures_only(loaded):
    """#159: the owner decided before_after is served; a row is an event's own label and a month's averages either side of it."""
    assert "before_after" in mcp_endpoint.DATASETS and "before_after" not in mcp_endpoint.PUBLIC
    err, rows = call(make_token(), "get_dataset", {"name": "before_after"})
    assert not err and rows and {r["label"] for r in rows} == {"Third paycheck"} and {r["n"] for r in rows} == {3, 6, 12}
    assert set(rows[0]) == {"m", "label", "kind", "person", "new_normal", "n", "short", "before", "after", "change", "movers", "new_categories"}
    assert "merchant" not in json.dumps(rows).lower() and "account" not in json.dumps(rows).lower()


def test_no_account_name_leaves_through_mcp_the_review_or_a_webhook(client, reset_db):
    """#167, the privacy line (AGENTS.md, #163): balances by type leave, account names do not. The sample household has six accounts, a
    goal saved for in one (Green Hills Savings) and a decision on a debt (Lembas Student Loan), which the goals and decisions datasets
    and the review's decisions carried by name until 1.0.0."""
    from app import db, hooks, review
    from conftest import SAMPLE
    from pipeline import import_exports
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    accounts = {r["name"] for r in sql("SELECT name FROM accounts")}
    assert len(accounts) == 6
    leaks = lambda o: sorted(a for a in accounts if a in json.dumps(o))
    tok = make_token()
    for n in mcp_endpoint.DATASETS:
        err, rows = call(tok, "get_dataset", {"name": n})
        assert not err and not leaks(rows), n
    err, rows = call(tok, "goals")
    assert not err and not leaks(rows) and any(r.get("funded_kind") == "account" and r["funded_by"] is None for r in rows)
    err, rows = call(tok, "get_dataset", {"name": "decisions"})
    assert {r["target"]["debt"] for r in rows if (r["target"] or {}).get("debt")} == {"Student loan"}   # named by its type, as coming_up does
    for m in [r["month"] for r in call(tok, "list_months")[1]]:
        err, summ = call(tok, "month_summary", {"m": m})
        assert not err and not leaks(summ), m
    with db.pool.connection() as conn:
        for m in sorted(r["m"] for r in mcp_endpoint._rows(conn, "monthly")):
            assert not leaks(review.build_context(conn, m)), m
        assert any((d["target"] or {}).get("debt") == "Student loan" for d in review.build_context(conn, "2026-06")["continuity"]["decisions"])
        for event in ("build.completed", "review.stored", "test"):
            assert not leaks(hooks.build_payload(conn, event)), event


def test_the_look_aheads_coming_up_is_served_with_public_labels():
    """A payoff inside a look-ahead horizon carries its account in `label`; MCP serves the type-only public label (#167)."""
    row = {"m": "2026-06", "h": 36, "freed_by": [{"account": "Lembas Student Loan", "type": "student", "freed": 550.0}],
           "coming_up": [{"m": "2027-02", "kind": "payoff", "label": "Lembas Student Loan paid off (est.)", "public_label": "Student loan paid off (est.)", "amount": None}]}
    out = mcp_endpoint.PUBLIC["look_ahead"](row)
    assert "Lembas" not in json.dumps(out) and out["coming_up"][0]["label"] == "Student loan paid off (est.)" and out["freed_by"][0]["type"] == "student"


def test_save_review_needs_the_review_scope_and_stores_like_any_review(loaded):
    m = call(make_token(), "list_months")[1][0]["month"]
    err, text = call(make_token("read"), "save_review", {"m": m, "sections": SECTIONS})
    assert err and "scope (read) does not include review" in text
    assert sql("SELECT count(*) n FROM reviews")[0]["n"] == 0
    tok = make_token("read+review", name="Bilbo's agent")
    err, res = call(tok, "save_review", {"m": m, "sections": SECTIONS})
    assert not err and res == {"month": m, "sections": 2, "saved": True}
    row = sql("SELECT model, sections, hand_edited_at FROM reviews WHERE month=%s", m)[0]
    assert row["model"] == "agent via MCP (Bilbo's agent)" and row["hand_edited_at"] is None
    assert [s["heading"] for s in row["sections"]] == ["The month in one line", "Next month"] and [s["order"] for s in row["sections"]] == [1, 2]
    ds = sql("SELECT rows FROM datasets WHERE name='review'")[0]["rows"]
    assert {r["m"] for r in ds} == {m} and len(ds) == 2
    err, rev = call(tok, "review", {"m": m})
    assert not err and rev["written_by"] == "agent via MCP (Bilbo's agent)" and len(rev["sections"]) == 2
    assert call(tok, "list_months")[1][0]["has_review"] is True


@pytest.mark.parametrize("sections, why", [
    ([], "1 to 12"),
    ("text", "valid list"),
    ([{"heading": "x"}], "missing its heading or text"),
    ([{"heading": " ", "text": "y"}], "every section needs a heading"),
    ([{"heading": "h", "text": "t" * 5001}], "every section needs a heading"),
    ([{"heading": "h", "text": "t"}] * 13, "1 to 12"),
])
def test_save_review_rejects_malformed_sections(loaded, sections, why):
    m = call(make_token(), "list_months")[1][0]["month"]
    err, text = call(make_token("read+review"), "save_review", {"m": m, "sections": sections})
    # the agent is told what was wrong: a refusal is a ToolError, not a crash whose text 2.x keeps in the server log (#88)
    assert err and text.startswith("Error executing tool save_review: ") and why in text
    assert sql("SELECT count(*) n FROM reviews")[0]["n"] == 0


def test_save_review_refuses_an_unbuilt_month(loaded):
    err, text = call(make_token("read+review"), "save_review", {"m": "2999-01", "sections": SECTIONS})
    assert err and "not a built month" in text and sql("SELECT count(*) n FROM reviews")[0]["n"] == 0


# ---- through the real app: auth in front of the endpoint ----
def rpc(client, headers=None, method="tools/list", **kw):
    h = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json", **(headers or {})}
    return client.post("/mcp", headers=h, content=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": {}}), **kw)


def test_no_token_is_401_even_with_auth_disabled(client, reset_db):
    for h in ({}, bearer("hl_" + "A" * 43), {"Authorization": "Bearer "}):
        r = rpc(client, h)
        assert r.status_code == 401 and r.headers["www-authenticate"].startswith("Bearer realm="), h
    assert client.get("/mcp").status_code == 401 and client.delete("/mcp").status_code == 401


def test_cookie_session_never_opens_it(client, reset_db, auth_on):
    client.get("/upload")   # the test client now holds a session cookie
    assert rpc(client).status_code == 401


def test_revoked_token_is_refused(client, reset_db):
    tok = make_token()
    assert rpc(client, bearer(tok), "initialize").status_code in (200, 400)   # authenticated: the SDK, not the 401, answers
    sql("UPDATE api_tokens SET revoked_at = now()")
    assert rpc(client, bearer(tok)).status_code == 401


def test_bearer_post_is_not_stopped_by_csrf_and_works_on_the_real_app(client, raw_client, loaded):
    tok = make_token()
    r = rpc(raw_client, bearer(tok))   # no CSRF token, no cookie
    assert r.status_code == 200 and {t["name"] for t in r.json()["result"]["tools"]} == READ_TOOLS | {"save_review"}
    r = raw_client.post("/mcp", headers={"Accept": "application/json, text/event-stream", "Content-Type": "application/json", **bearer(tok)},
                        content=json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "list_months", "arguments": {}}}))
    assert r.status_code == 200 and r.json()["result"]["isError"] is False


def test_token_cannot_use_the_editor_routes_it_never_could(client, reset_db):
    assert client.post("/api/build", headers=bearer(make_token("read+review"))).status_code in (403, 404, 405)


@pytest.mark.parametrize("scope", ["mcp", "mcp+review"])
def test_an_mcp_token_reads_at_api_exactly_what_get_dataset_serves(client, loaded, scope):
    """#300 (eng-backend-1): the agent scope opens /mcp, and /api/datasets and /api/dataset/{name} serve it the allow-list through the
    same public transforms (mcp_endpoint.public_rows): no account name, no merchant, nothing off the list. A read token is unchanged."""
    tok = make_token(scope, name=f"agent {scope}")
    async def fn(s):
        return {t.name for t in (await s.list_tools()).tools}
    assert mcp_session(tok, fn) == READ_TOOLS | {"save_review"}
    every = client.get("/api/datasets", headers=bearer(make_token(name="script"))).json()
    assert {"balances", "payoff", "verify"} <= set(every)   # a read token still reads every dataset, account names included
    served = client.get("/api/datasets", headers=bearer(tok))
    assert served.status_code == 200 and served.headers["etag"] != client.get("/api/datasets", headers=bearer(make_token(name="s2"))).headers["etag"]
    body = served.json()
    assert set(body) == set(every) & set(mcp_endpoint.DATASETS) and list(body) == sorted(body)
    accounts = {r["name"] for r in sql("SELECT name FROM accounts")}
    assert accounts and not any(a in served.text for a in accounts) and "merchant" not in served.text.lower()
    for name in body:
        err, rows = call(tok, "get_dataset", {"name": name})
        assert not err and json.loads(json.dumps(rows)) == body[name], name
        assert client.get(f"/api/dataset/{name}", headers=bearer(tok)).json() == body[name], name
    for name in set(every) - set(mcp_endpoint.DATASETS):
        assert client.get(f"/api/dataset/{name}", headers=bearer(tok)).status_code == 404, name
    err, text = call(tok, "save_review", {"m": call(tok, "list_months")[1][0]["month"], "sections": SECTIONS})
    assert err == (scope == "mcp") and (not err or "create a read+review or mcp+review token" in text)


def test_item_trend_is_served_with_budget_lines_and_derived_figures_only(loaded):
    """#318: each budget item against its own average; item names are the household's budget lines, as budget_items serves them."""
    assert "item_trend" in mcp_endpoint.DATASETS and "item_trend" not in mcp_endpoint.PUBLIC
    err, rows = call(make_token(), "get_dataset", {"name": "item_trend"})
    assert not err and rows and "merchant" not in json.dumps(rows).lower() and "account" not in json.dumps(rows).lower()
    assert {"item", "category", "planned", "spent", "avg", "vs_avg", "suggest", "flag"} <= set(rows[0])
