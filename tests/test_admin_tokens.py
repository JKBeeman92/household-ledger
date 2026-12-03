"""python -m app.admin new-token / list-tokens / revoke-token (#248): an API token for a headless install, made by the function the
Settings → API tokens page calls, printed once on stdout and never logged."""
from __future__ import annotations
import dataclasses, hashlib, logging

import pytest

from app import admin, auth
from app.routes import tokens
from test_admin import run
from test_api_tokens import bearer, make_token, sql
from test_mcp import SECTIONS, call, loaded  # noqa: F401  (fixture)


def new(capsys, caplog, *argv) -> tuple[int, str, str, str]:
    """(exit code, stdout, stderr, every log message) of one `new-token`."""
    caplog.clear()
    with caplog.at_level(logging.INFO):
        code, out, err = run(capsys, "new-token", *argv)
    return code, out, err, "\n".join(r.getMessage() for r in caplog.records)


def test_scope_names_in_help_are_the_apps():
    assert admin.SCOPE_NAMES == tuple(auth.SCOPES)


def test_new_token_prints_only_the_token_and_logs_without_it(client, reset_db, capsys, caplog, tmp_path):
    code, out, err, logs = new(capsys, caplog, "  Bag End   cron ", "--owner", "dev@localhost", "--scope", "read+review")
    assert code == 0 and out.endswith("\n") and out.count("\n") == 1
    tok = out[:-1]
    assert tok.startswith(auth.TOKEN_PREFIX) and len(tok) >= 40 and tok.strip() == tok
    rows = sql("SELECT * FROM api_tokens")
    assert len(rows) == 1 and rows[0]["token_hash"] == hashlib.sha256(tok.encode()).hexdigest()
    assert (rows[0]["name"], rows[0]["scope"], rows[0]["owner_email"]) == ("Bag End cron", "read+review", "dev@localhost")   # named as the page names it
    assert "Created Bag End cron (read+review) for dev@localhost" in err
    assert "new-token by " in logs and "(cli): Bag End cron (read+review) for dev@localhost" in logs
    for text in (err, logs):
        assert tok not in text and tok[3:13] not in text
    assert "Bag End cron" in client.get("/settings/tokens").text                      # listed on the owner's own page
    assert tok not in client.get("/settings/tokens").text


def test_the_token_has_exactly_the_scope_asked_for(client, loaded, capsys, caplog):
    m = call(make_token(), "list_months")[1][0]["month"]
    read = new(capsys, caplog, "Gaffer's agent", "--owner", "dev@localhost")[1].strip()   # --scope defaults to read, as the page does
    both = new(capsys, caplog, "Bilbo's agent", "--owner", "DEV@localhost", "--scope", "read+review")[1].strip()
    assert sql("SELECT DISTINCT owner_email FROM api_tokens") == [{"owner_email": "dev@localhost"}]   # stored as sign-in spells it
    for tok in (read, both):
        assert client.get("/api/status", headers=bearer(tok)).status_code == 200
        err, months = call(tok, "list_months")
        assert not err and months[0]["month"] == m
    err, text = call(read, "save_review", {"m": m, "sections": SECTIONS})
    assert err and "scope (read) does not include review" in text
    err, _ = call(both, "save_review", {"m": m, "sections": SECTIONS})
    assert not err and sql("SELECT count(*) n FROM reviews")[0]["n"] == 1
    agent = new(capsys, caplog, "Rosie's agent", "--owner", "dev@localhost", "--scope", "mcp")[1].strip()   # #300: the agent scope, as on the page
    assert sql("SELECT scope FROM api_tokens WHERE name='Rosie''s agent'")[0]["scope"] == "mcp"
    assert client.get("/api/status", headers=bearer(agent)).status_code == 403 and not call(agent, "list_months")[0]
    assert client.get("/api/dataset/monthly", headers=bearer(agent)).status_code == 200 and client.get("/api/dataset/balances", headers=bearer(agent)).status_code == 404


@pytest.mark.parametrize("argv, why", [
    (("x", "--scope", "admin"), tokens.NOT_CREATED),
    (("x", "--scope", "read+write"), tokens.NOT_CREATED),
    (("   ", "--scope", "read"), tokens.NOT_CREATED),
])
def test_bad_name_or_scope_is_refused_with_the_pages_message(client, reset_db, capsys, caplog, argv, why):
    code, out, err, logs = new(capsys, caplog, *argv, "--owner", "dev@localhost")
    assert code == 1 and out == "" and why in err and "new-token by" not in logs
    assert sql("SELECT count(*) n FROM api_tokens")[0]["n"] == 0
    r = client.post("/settings/tokens/new", data={"name": argv[0], "scope": argv[2]}, follow_redirects=True)
    assert why in r.text                                                               # the page says the same


def test_unknown_owner_is_refused(client, reset_db, capsys, caplog, monkeypatch):
    code, out, err, _ = new(capsys, caplog, "x", "--owner", "lobelia@shire.test")
    assert code == 1 and out == "" and "Not created — lobelia@shire.test is not an editor this install knows" in err
    from app.config import settings
    monkeypatch.setattr("app.config.settings", dataclasses.replace(settings, auth_disabled=False))
    code, out, err, _ = new(capsys, caplog, "x", "--owner", "dev@localhost")           # the dev user counts only with AUTH_DISABLED
    assert code == 1 and out == "" and "dev@localhost is not an editor" in err
    assert sql("SELECT count(*) n FROM api_tokens")[0]["n"] == 0


def test_known_owners(client, reset_db, monkeypatch):
    from app import db
    from app.config import settings
    monkeypatch.setattr("app.config.settings", dataclasses.replace(settings, auth_disabled=False, editor_groups=("editors",)))
    monkeypatch.setattr(auth, "settings", dataclasses.replace(settings, auth_disabled=False, editor_groups=("editors",)))
    sql("INSERT INTO auth_sessions (id_hash, sub, email, groups, expires_at) VALUES "
        "('a', 's1', 'Frodo@Shire.test', '{editors}', now() + interval '1 hour'), ('b', 's2', 'rosie@shire.test', '{family}', now() + interval '1 hour'), "
        "('c', 's3', 'sam@shire.test', '{editors}', now() - interval '1 minute')")
    make_token(owner="merry@shire.test"); make_token(owner="pippin@shire.test"); sql("UPDATE api_tokens SET revoked_at=now() WHERE owner_email='pippin@shire.test'")
    with db.pool.connection() as conn:
        got = {e: admin.known_owner(conn, e) for e in ("frodo@shire.test", "rosie@shire.test", "sam@shire.test", "merry@shire.test", "pippin@shire.test", "dev@localhost")}
    assert got == {"frodo@shire.test": "Frodo@Shire.test",   # an editor's sign-in, spelled as it was recorded
                   "rosie@shire.test": None,                  # signed in, but a viewer
                   "sam@shire.test": None,                    # an expired sign-in
                   "merry@shire.test": "merry@shire.test",    # owns a live token
                   "pippin@shire.test": None,                 # only revoked ones
                   "dev@localhost": None}                     # auth is on


def test_list_and_revoke_tokens(client, reset_db, capsys, caplog):
    tok = new(capsys, caplog, "Hobbiton script", "--owner", "dev@localhost")[1].strip()
    theirs = make_token(owner="lobelia@shire.test", name="Sackville")
    code, out, _ = run(capsys, "list-tokens")
    assert code == 0 and out.splitlines()[0] == "id\tname\tscope\towner\tcreated\tlast used"
    assert {line.split("\t")[1] for line in out.splitlines()[1:]} == {"Hobbiton script", "Sackville"} and tok not in out and "never" in out
    code, out, _ = run(capsys, "list-tokens", "--owner", "lobelia@shire.test")
    assert code == 0 and len(out.splitlines()) == 2 and "Sackville" in out
    code, out, err = run(capsys, "revoke-token", "Sackville", "--owner", "dev@localhost")   # not dev's: no such token
    assert code == 1 and out == "" and "No such token" in err
    with caplog.at_level(logging.INFO, logger="ledger.admin"):
        code, out, _ = run(capsys, "revoke-token", "Hobbiton script")
    assert code == 0 and out == "Revoked Hobbiton script. Requests with it now get 401.\n"
    assert any(r.getMessage().startswith("revoke-token by ") for r in caplog.records)
    assert client.get("/api/status", headers=bearer(tok)).status_code == 401 and client.get("/api/status", headers=bearer(theirs)).status_code == 200
    assert run(capsys, "revoke-token", "Hobbiton script")[0] == 1                         # already revoked
    make_token(name="Twin"); make_token(name="Twin")
    code, _, err = run(capsys, "revoke-token", "Twin")
    assert code == 1 and "2 live tokens are named Twin: give one with --id" in err
    tid = sql("SELECT id FROM api_tokens WHERE name='Twin' ORDER BY id LIMIT 1")[0]["id"]
    assert run(capsys, "revoke-token", "--id", str(tid))[0] == 0
    assert sql("SELECT count(*) n FROM api_tokens WHERE name='Twin' AND revoked_at IS NULL")[0]["n"] == 1
    long = "Rivendell " * 7                                                               # 70 characters: stored cut to 60
    new(capsys, caplog, long, "--owner", "dev@localhost")
    assert run(capsys, "revoke-token", long)[0] == 0                                     # so revoked by the same name as given
