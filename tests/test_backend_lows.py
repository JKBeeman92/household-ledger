"""Small backend faults from the pre-1.0.0 review (#300): outbound URL checks, merchant rules, build.completed, review staleness."""
from __future__ import annotations
import dataclasses, importlib.util, urllib.request
from pathlib import Path

import pytest

from conftest import GOLDEN, upload_files
from test_oidc import sql  # noqa: F401
from app import cpi_fetch, db, hooks, netguard, review, review_providers as rp

ROOT = Path(__file__).resolve().parent.parent
BAD = ["http://169.254.169.254/", "http://2852039166/", "http://0xa9.0xfe.0xa9.0xfe/", "http://0251.0376.0251.0376/", "http://169.254.43518/",
       "http://[::ffff:169.254.169.254]/", "http://169.254.169.254./", "http://[64:ff9b::a9fe:a9fe]/", "http://[2002:a9fe:a9fe::]/",
       "http://[::169.254.169.254]/", "http://[fe80::1]/", "http://0.0.0.0/", "http://[fd00:ec2::254]/", "http://224.0.0.1/", "http://100.100.100.200/"]
OK = ["http://127.0.0.1:8123/hook", "http://192.168.1.20/ntfy", "https://ntfy.sh/topic", "http://[::1]:8000/", "http://2130706433:8765/"]   # LAN and localhost stay allowed


@pytest.mark.parametrize("url", BAD)
def test_every_spelling_of_a_metadata_or_link_local_host_is_refused(url):
    assert hooks.check_url(url) and netguard.bad_url(url)
    with pytest.raises(cpi_fetch.CpiFetchError):
        cpi_fetch.check_url(url)


@pytest.mark.parametrize("url", OK)
def test_lan_and_localhost_receivers_are_still_allowed(url):
    assert hooks.check_url(url) is None


def test_a_name_that_resolves_to_a_refused_address_is_refused(monkeypatch):
    import socket
    def fake(host, port, **kw):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254" if host == "meta.example" else "10.0.0.5", port))]
    monkeypatch.setattr(netguard.socket, "getaddrinfo", fake)
    assert hooks.check_url("http://meta.example/x") and hooks.check_url("http://lan.example/x") is None


def test_delivery_checks_again_at_send_time(client, reset_db, monkeypatch):
    sent = []
    monkeypatch.setattr(hooks.httpx, "Client", lambda **kw: sent.append(kw))
    with db.pool.connection() as conn:
        r = hooks.deliver(conn, {"url": "http://2852039166/", "secret": "s"}, {"event": "test", "id": "1"})
    assert not r["ok"] and "not a valid destination" in r["error"] and not sent


def test_cpi_fetch_never_follows_a_redirect_and_does_not_echo_fetched_content(monkeypatch):
    seen = {}
    class Opener:
        def open(self, req, timeout=None):
            seen["req"] = req
            raise urllib.error.HTTPError(req.full_url, 302, "Found", {"Location": "http://169.254.169.254/"}, None)
    handlers = []
    monkeypatch.setattr(cpi_fetch, "build_opener", lambda *h: (handlers.extend(h), Opener())[1])
    with pytest.raises(urllib.error.HTTPError):
        cpi_fetch._http_get("https://fred.example/x.csv")
    assert handlers and handlers[0] is cpi_fetch._NoRedirect
    assert cpi_fetch._NoRedirect().redirect_request(None, None, 302, "Found", {}, "http://169.254.169.254/") is None
    for text in ("date,v\n2025-01-01,SECRET-TOKEN\n", "date,v\nSECRET-TOKEN,1\n", "date,v\n2025-01-01,-5\n"):
        with pytest.raises(cpi_fetch.CpiFetchError) as e:
            cpi_fetch.parse(text)
        assert "SECRET-TOKEN" not in str(e.value) and "'" not in str(e.value)


def test_review_base_url_is_validated_and_documented(client, reset_db):
    r = client.post("/reviews", data={"provider": "openai", "model": "m", "base_url": "http://169.254.169.254/v1"})
    assert r.status_code == 303 and not sql("SELECT 1 FROM settings WHERE key='review'")
    assert "API key is sent to this address" in client.get("/reviews/provider").text
    client.post("/reviews", data={"provider": "openai", "model": "m", "base_url": "http://ollama.lan:11434/v1"})
    assert sql("SELECT 1 FROM settings WHERE key='review'")
    with pytest.raises(RuntimeError, match="not acceptable"):
        rp._post(rp.Provider("openai", "m", "http://2852039166", "KEY", 100), "http://2852039166/chat/completions", {}, {})
    assert "API key" in (ROOT / "README.md").read_text() and "is sent to" in (ROOT / "README.md").read_text()


def _rules():
    spec = importlib.util.spec_from_file_location("bl_lows", ROOT / "pipeline" / "build_ledger.py")
    return spec


@pytest.mark.parametrize("merchant, want", [("FIRST WATCH 0123 TAMPA FL", "First Watch Tampa"), ("Thirsty Lion Gastropub", "Thirsty Lion Gastropub"),
                                            ("Shellys Bakery", "Shellys Bakery"), ("Targeted Fitness", "Targeted Fitness"), ("Shulum Farm", "Shulum Farm"),
                                            ("IRS TREAS 310", "IRS"), ("US TREAS TAX REF", "IRS"), ("Shell Oil 1234", "Shell"), ("TARGET 00123", "Target"),
                                            ("Hulu 877-8", "Hulu"), ("ZELLE PAYMENT", "Zelle")])
def test_builtin_merchant_rules_match_whole_words(tmp_path, monkeypatch, merchant, want):
    from test_rules_defaults import build
    monkeypatch.chdir(build(tmp_path, {}))
    m = importlib.util.module_from_spec(s := _rules()); s.loader.exec_module(m)
    assert m.merchant_norm(merchant) == want


def test_build_completed_is_sent_for_a_scan_and_a_cpi_fetch(client, reset_db, tmp_path, monkeypatch):
    import httpx, json
    reqs = []
    monkeypatch.setattr(hooks, "TRANSPORT", httpx.MockTransport(lambda r: (reqs.append(json.loads(r.content)), httpx.Response(204))[1]))
    client.post("/webhooks", data={"url": "https://ntfy.bagend.lan/x", "secret": "elevenses-0123456789", "enabled": "1"})
    imp = tmp_path / "in"; imp.mkdir()
    for f in (GOLDEN / "exports").iterdir():
        (imp / f.name).write_bytes(f.read_bytes())
    monkeypatch.setattr("app.routes.export.settings", dataclasses.replace(__import__("app.routes.export", fromlist=["settings"]).settings, import_dir=str(imp)))
    client.post("/import/scan")
    import time; time.sleep(1.5)   # the scan's event is sent on a daemon thread
    assert [e["event"] for e in reqs] == ["build.completed"]
    n = len(reqs)
    monkeypatch.setattr(cpi_fetch, "TRANSPORT", lambda url: "observation_date,CPIAUCSL\n2031-03-01,999.000\n")
    client.post("/cpi/fetch"); time.sleep(1.5)
    assert [e["event"] for e in reqs][n:] == ["build.completed"]
    assert "from the `rebuild` command line" in (ROOT / "docs" / "WEBHOOKS.md").read_text()


def test_build_completed_is_sent_after_the_sample_load(client, reset_db, monkeypatch):
    import httpx, json
    from conftest import SAMPLE
    from app.routes import upload
    reset_db(SAMPLE)
    reqs = []
    monkeypatch.setattr(hooks, "TRANSPORT", httpx.MockTransport(lambda r: (reqs.append(json.loads(r.content)), httpx.Response(204))[1]))
    client.post("/webhooks", data={"url": "https://ntfy.bagend.lan/x", "secret": "elevenses-0123456789", "enabled": "1"})
    monkeypatch.setattr(upload, "SAMPLE_DIR", SAMPLE)
    upload._load_sample()   # the background task Try the sample starts; it sends synchronously, after its connection is released
    assert [e["event"] for e in reqs] == ["build.completed"]


def test_a_review_job_waiting_on_a_large_token_limit_is_not_marked_interrupted(client, reset_db, monkeypatch):
    monkeypatch.setattr(rp, "settings", dataclasses.replace(rp.settings, review_max_tokens=128_000))   # a 3,200 s wait
    assert review.stale_minutes() >= 3200 / 60 + 10
    with db.pool.connection() as conn:
        assert review.start_job(conn, "2026-05", "frodo@shire.test")
        conn.execute("UPDATE review_jobs SET state='running', created_at = now() - interval '45 minutes'"); conn.commit()
        assert review.latest_job(conn)["state"] == "running"   # past the old 30 minutes, inside the provider's wait
        conn.execute("UPDATE review_jobs SET created_at = now() - interval '3 hours'"); conn.commit()
        assert review.latest_job(conn)["state"] == "failed"
    monkeypatch.setattr(rp, "settings", dataclasses.replace(rp.settings, review_max_tokens=16_000))
    assert review.stale_minutes() == 30


def test_healthcheck_follows_the_configured_port_and_the_restart_comment_is_gone():
    d = (ROOT / "Dockerfile").read_text()
    assert "8010/healthz" not in d and "os.environ['PORT']" in d
    assert "restarts on non-200" not in (ROOT / "app" / "routes" / "api.py").read_text()


def test_the_samples_documented_transfer_pair_is_found(client, reset_db):
    """README: the sample has a transfer pair (Date Night -> Holiday, four months). Before, none was matched and Fun was overstated."""
    from conftest import SAMPLE
    from pipeline import import_exports
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    ex = client.get("/api/datasets").json()["exclusions"]
    by = {r["kind"]: r["value"] for r in ex}
    assert by["transfers_tagged"] == 8 and by["transfers_paired"] == 8   # four months, two rows each (0 and 0 before)
