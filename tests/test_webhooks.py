"""Outbound hooks (#35). Delivery goes through a stub httpx transport; nothing here touches the network."""
from __future__ import annotations
import hashlib, hmac, json, re, time

import httpx
import pytest

from conftest import GOLDEN, upload_files
from test_oidc import sql  # noqa: F401
from app import hooks, review

URL = "https://ntfy.bagend.lan/ledger?topic=second-breakfast"
SECRET = "elevenses-0123456789"


class Stub:
    """Records every request the hooks send; `reply` is the status (or an exception) to answer with."""
    def __init__(self):
        self.reqs, self.reply = [], 200

    def __call__(self, request: httpx.Request):
        self.reqs.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        return httpx.Response(self.reply, headers={"Location": "http://169.254.169.254/"} if 300 <= self.reply < 400 else {})


@pytest.fixture
def stub(monkeypatch):
    s = Stub()
    monkeypatch.setattr(hooks, "TRANSPORT", httpx.MockTransport(s))
    return s


def configure(client, url=URL, secret=SECRET, enabled="1"):
    return client.post("/webhooks", data={"url": url, "secret": secret, "enabled": enabled})


def deliveries():
    return sql("SELECT * FROM webhook_deliveries ORDER BY id")


def body(req) -> dict:
    return json.loads(req.content)


def test_page_is_for_editors_and_never_shows_the_secret(client, reset_db, raw_client):
    r = client.get("/webhooks")
    assert r.status_code == 200 and 'name="csrf_token"' in r.text and 'action="/webhooks/test"' in r.text
    assert 'href="/webhooks"' in client.get("/settings").text
    assert configure(client).status_code == 303
    page = client.get("/webhooks").text
    assert SECRET not in page and URL in page.replace("&amp;", "&") and "A secret is stored" in page and 'checked' in page
    assert raw_client.post("/webhooks", data={"url": URL, "secret": SECRET}).status_code == 403   # CSRF applies


def test_save_validates_and_blank_secret_keeps_the_stored_one(client, reset_db):
    for bad in ("ftp://x.lan/hook", "file:///etc/passwd", "https://frodo:ring@x.lan/h", "http://169.254.169.254/latest", "not a url"):
        configure(client, url=bad)
        assert "Not saved" in client.get("/webhooks").text, bad
        assert not sql("SELECT 1 FROM settings WHERE key='webhook'")
    configure(client, secret="")   # enabling needs a secret
    assert not sql("SELECT 1 FROM settings WHERE key='webhook'")
    page = client.get("/webhooks").text   # DS-FORM-1: the typed URL is kept and the error sits under Shared secret, not only in a flash
    assert "Not saved: see the shared secret below." in page and URL in page.replace("&amp;", "&")
    assert 'id="hooksecret" ' in page and 'aria-invalid="true" aria-describedby="hooksecret-err hooksecret-h"' in page
    assert '<span class="err" id="hooksecret-err" role="alert">Sending events needs a shared secret. Type one, or untick Send events' in page
    assert 'id="hookurl-err"' not in page and 'name="enabled" value="1" checked' in page
    configure(client, url="", secret=SECRET)   # enabling with no URL marks the URL field
    page = client.get("/webhooks").text
    assert "Not saved: see the URL below." in page and 'aria-invalid="true" aria-describedby="hookurl-err"' in page
    assert "Sending events needs a URL." in page and 'id="hooksecret-err"' not in page
    assert not sql("SELECT 1 FROM settings WHERE key='webhook'")
    configure(client)
    configure(client, url="http://homeassistant.lan:8123/api/webhook/x", secret="", enabled="")
    cfg = sql("SELECT value FROM settings WHERE key='webhook'")[0]["value"]
    assert cfg == {"url": "http://homeassistant.lan:8123/api/webhook/x", "secret": SECRET, "enabled": False}
    configure(client, url="", secret="", enabled="")   # clearing the URL removes the hook and the secret
    assert sql("SELECT value FROM settings WHERE key='webhook'")[0]["value"] == {"url": "", "secret": "", "enabled": False}


def test_test_event_is_signed_with_a_timestamp_and_logged(client, reset_db, stub):
    assert "Save a URL" in (client.post("/webhooks/test"), client.get("/webhooks").text)[1]
    configure(client, enabled="")   # a test goes out even while events are switched off
    assert client.post("/webhooks/test").status_code == 303
    (req,) = stub.reqs
    ts = req.headers["x-ledger-timestamp"]
    assert abs(time.time() - int(ts)) < 30 and req.headers["x-ledger-event"] == "test" and req.headers["content-type"] == "application/json"
    want = "sha256=" + hmac.new(SECRET.encode(), ts.encode() + b"." + req.content, hashlib.sha256).hexdigest()
    assert req.headers["x-ledger-signature"] == want and hooks.sign(SECRET, ts, req.content) == want
    assert hooks.sign(SECRET, str(int(ts) + 1), req.content) != want   # the timestamp is covered by the signature
    p = body(req)
    assert p["event"] == "test" and p["dashboard_url"] == "http://testserver/" and p["id"] == req.headers["x-ledger-delivery"]
    (row,) = deliveries()
    assert row["ok"] and row["http_status"] == 200 and row["event"] == "test" and row["target"] == "https://ntfy.bagend.lan" and "second-breakfast" not in json.dumps(row, default=str)
    page = client.get("/webhooks").text
    assert "Delivered" in page and "ntfy.bagend.lan" in page
    assert '<th class="num">Took</th>' in page and '<td class="num mono">' in page   # durations right-aligned and tabular (DS-TABLE-1)
    row_html = page.split('<tbody>')[1].split('</tr>')[0]
    assert '<td>—</td>' in row_html and "<td></td>" not in row_html   # a test event has no month: an em dash, never a blank (DS-WORD-6)


def test_build_completed_after_a_successful_rebuild(client, reset_db, stub):
    configure(client)
    upload_files(client, GOLDEN / "exports")
    evs = [body(r) for r in stub.reqs]
    assert [e["event"] for e in evs] == ["build.completed"]
    e = evs[0]
    assert e["month"] and set(e["figures"]) == {"income", "spend", "debt", "net"} and e["reconciliation"] == {"status": "clean", "problems": 0}
    assert e["dashboard_url"] == "http://testserver/" and e["currency"] == "USD"
    assert "transactions" not in e and "payee" not in json.dumps(e).lower()   # derived figures only
    assert stub.reqs[0].url == httpx.URL(URL) and sql("SELECT ok, event, month FROM webhook_deliveries")[0]["event"] == "build.completed"


def test_nothing_is_sent_when_disabled_or_unconfigured(client, reset_db, stub):
    upload_files(client, GOLDEN / "exports")
    configure(client, enabled="")
    client.post("/rebuild")
    assert stub.reqs == [] and deliveries() == []


@pytest.mark.parametrize("reply", [500, 302, httpx.ConnectTimeout("slow"), httpx.ConnectError("refused")])
def test_a_failing_receiver_is_logged_and_never_breaks_the_build(client, reset_db, stub, reply):
    configure(client)
    stub.reply = reply
    r = upload_files(client, GOLDEN / "exports")
    assert r.status_code in (200, 303)
    (row,) = deliveries()
    assert not row["ok"] and row["error"]
    assert sql("SELECT ok FROM build_log ORDER BY id DESC LIMIT 1")[0]["ok"] is True   # the build itself stayed green
    assert len(stub.reqs) == 1   # no retry, and a redirect is not followed
    assert "Failed" in client.get("/webhooks").text


def test_short_timeout_and_no_redirects_are_configured(client, reset_db, stub):
    configure(client)
    seen = {}
    orig = stub.__call__
    stub_reqs = stub.reqs

    def spy(request):
        seen["timeout"] = request.extensions["timeout"]
        return orig(request)
    hooks.TRANSPORT = httpx.MockTransport(spy)
    client.post("/webhooks/test")
    assert 0 < seen["timeout"]["read"] <= 10 and 0 < seen["timeout"]["connect"] <= 10 and hooks.TIMEOUT <= 10
    stub.reply = 307
    client.post("/webhooks/test")
    assert len(stub_reqs) == 2 and not deliveries()[-1]["ok"] and deliveries()[-1]["error"] == "redirect not followed"


def test_review_stored_event(client, reset_db, stub):
    upload_files(client, GOLDEN / "exports")
    configure(client)
    month = sql("SELECT max(budget_month) m FROM source_files")[0]["m"]
    from app import db
    with db.pool.connection() as conn:
        review.save_agent(conn, month, [{"order": 1, "heading": "Second breakfast", "text": "Fine."}], "agent via MCP (test)")
        for th in __import__("threading").enumerate():
            if th.name == "webhook":
                th.join(10)
    (req,) = stub.reqs
    e = body(req)
    assert e["event"] == "review.stored" and e["month"] == month and e["sections"] == 1 and e["reconciliation"]["status"] == "clean"
    assert "Second breakfast" not in req.content.decode()   # no review prose, only that one was stored


def test_months_missing_fires_once_per_missing_month(client, reset_db, stub):
    configure(client)
    assert hooks.notify_missing_months([]) is None
    assert hooks.notify_missing_months(["2026-09"])["ok"]
    assert hooks.notify_missing_months(["2026-09"]) is None                      # same month: not again
    assert hooks.notify_missing_months(["2026-09", "2026-10"])["ok"]             # only the new one is announced
    assert [body(r)["months"] for r in stub.reqs] == [["2026-09"], ["2026-10"]]
    assert body(stub.reqs[0])["event"] == "months.missing"
    assert hooks.notify_missing_months([]) is None                               # loaded since: forgotten ...
    assert hooks.notify_missing_months(["2026-10"])["ok"] and len(stub.reqs) == 3   # ... so losing it again is news again


def test_months_missing_waits_for_a_configured_hook(client, reset_db, stub):
    assert hooks.notify_missing_months(["2026-09"]) is None and stub.reqs == []
    configure(client)
    assert hooks.notify_missing_months(["2026-09"])["ok"]   # not marked as announced while nobody was listening


def test_stale_check_announces_missing_months_from_the_loaded_files(client, reset_db, stub):
    import datetime
    from app import stale
    upload_files(client, GOLDEN / "exports")
    latest = sql("SELECT max(budget_month) m FROM source_files")[0]["m"]
    y, mo = int(latest[:4]), int(latest[5:7])
    two_later = datetime.date(y + (mo + 3 > 12), (mo + 2) % 12 + 1, 15)   # the 15th, three calendar months after the latest loaded one
    configure(client)
    stub.reqs.clear()
    assert stale.announce(two_later)["ok"]
    e = body(stub.reqs[-1])
    assert e["event"] == "months.missing" and len(e["months"]) == 2 and min(e["months"]) > latest
    assert stale.announce(two_later) is None   # each month is announced once


def test_events_lists_exactly_the_events_the_code_sends():
    """hooks.EVENTS (what the Webhooks page lists) is the set of events sent where the code sends one, found as the interface test
    finds them; docs/WEBHOOKS.md's table names each one too."""
    from test_interface import ROOT, webhook_events
    assert set(hooks.EVENTS) == set(webhook_events())
    table = set(re.findall(r"^\| `([a-z.]+)` \|", (ROOT / "docs" / "WEBHOOKS.md").read_text(), re.M)) - {"event"}   # less the header
    assert table == set(hooks.EVENTS)


def test_the_page_names_every_event(client, reset_db):
    page = client.get("/webhooks").text
    for name in hooks.EVENTS:
        assert f"<code>{name}</code>" in page, name
    assert "check-in is marked Done" in page

def test_flashes_and_empty_log_say_it_in_words(client, reset_db, stub):
    """#207 re-check (207-47, 207-50, 207-52): DS-EMPTY-1, DS-WORD-4, DS-FLASH-1, DS-BACK-1."""
    page = client.get("/webhooks").text
    assert "Nothing sent yet. Each attempt is listed here, newest first. Save a URL and a shared secret" in page
    assert '<a class="btn" href="#hookurl">Set the destination</a>' in page and 'id="hookurl"' in page
    assert '<p><a class="back" href="/settings">Back to Settings</a></p>' in page
    configure(client, enabled="")
    page = client.get("/webhooks").text
    assert "Saved the webhook to ntfy.bagend.lan." in page and "second-breakfast" not in page.split("</h1>")[0]
    assert "leave blank to keep it" not in page and "leave this blank to keep it" in page   # the hint says it once, no placeholder
    log = page.split('id="dl-h"')[1]
    assert "Send a test event to see the first one." in log and 'action="/webhooks/test"' in log   # the action, inside the empty state
    stub.reply = httpx.ConnectError("[Errno 111] Connection refused")
    client.post("/webhooks/test")
    page = client.get("/webhooks").text
    flash_part = page.split('id="dl-h"')[0]
    assert "Test not delivered to ntfy.bagend.lan. The server could not connect to it. Check the URL" in flash_part
    assert "ConnectError" not in flash_part and "ConnectError" in page.split('id="dl-h"')[1]   # the raw text only in the log
    configure(client, url="", secret="", enabled="")
    assert "Webhook removed." in client.get("/webhooks").text


@pytest.mark.parametrize("error, says", [
    ("ConnectTimeout: slow", "did not answer within 5 seconds"),
    ("ReadTimeout", "did not answer within 5 seconds"),
    ("ConnectError: [Errno -2] Name or service not known", "could not connect to it"),
    ("ConnectError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate (_ssl.c:1006)",
     "Its HTTPS certificate is not trusted by this server."),
    ("redirect not followed", "redirects are not followed"),
    ("receiver answered HTTP 500", "It answered HTTP 500, not a success. Check the receiver's own log."),
    ("ValueError: the URL must start with http:// or https://", "The URL must start with http:// or https://. Save a valid URL."),
    ("RuntimeError: odd", "The request failed."),
])
def test_plain_failure_names_the_cause_and_the_remedy(error, says):
    msg = hooks.plain_failure(error)
    assert says in msg and msg.endswith(".") and "Error" not in msg and "Timeout" not in msg
