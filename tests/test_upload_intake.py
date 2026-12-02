"""Upload intake before 1.0.0 (#300): a refused export says what is wrong, on which row and in which column, never a database or
codec message; uploads run off the event loop, and two uploads of one month at once both end cleanly; a refused form's state never
overflows the session cookie."""
from __future__ import annotations
import inspect, logging, threading

import pytest

from pipeline.run_pipeline import export_amount, file_problem, parse_export

HEAD = "Group,Item,Type,Date,Merchant,Account,Amount,Note\n"
NAME = "2029-04-transactions.csv"


def refused(body, name=NAME) -> str:
    with pytest.raises(ValueError) as e:
        parse_export(name, body if isinstance(body, bytes) else body.encode())
    return str(e.value)


@pytest.mark.parametrize("raw, plain", [("$1,234.00", "1234.00"), ("-$1,234.00", "-1234.00"), ("$-12", "-12"), ("−12.34", "-12.34"),
                                         ("1234", "1234"), ("12.5", "12.5"), ("€5.00", "5.00"), ("5.00 ", "5.00"), ("-0.99", "-0.99"),
                                         (".50", "0.50"), ("-.5", "-0.5"), ("12.", "12")])   # as the database read them before
def test_amounts_that_cannot_mean_anything_else_are_read(raw, plain):
    assert export_amount(raw) == plain


@pytest.mark.parametrize("raw, why", [("1,23", "is not an amount"), ("1.234,56", "is not an amount"), ("(12.00)", "is not an amount"),
                                      ("12 CR", "is not an amount"), ("12.345", "more than two decimal places"), ("", "every row needs an amount"),
                                      ("99999999999", "too large"), (".", "is not an amount"), ("-", "is not an amount")])
def test_amounts_that_could_be_misread_are_refused_in_words(raw, why):
    with pytest.raises(ValueError, match=why):
        export_amount(raw)


def test_a_currency_formatted_amount_is_stored_as_its_number():
    _, _, rows = parse_export(NAME, (HEAD + 'Food,Groceries,Expense,2029-04-02,Shop,Card,"$1,234.00",\n').encode())
    assert rows[0]["Amount"] == "1234.00"


def test_a_bad_amount_names_the_row_and_the_column():
    msg = refused(HEAD + "Food,Groceries,Expense,2029-04-02,Shop,Card,-1.00,\nFood,Groceries,Expense,2029-04-03,Shop,Card,12 CR,\n")
    assert msg.startswith(f"{NAME}: row 3, Amount: \"12 CR\" is not an amount; write it like 1234.56")
    budget = "Group,Item,Planned,Spent,Remaining\nFood,Groceries,100.00,abc,0\n"
    assert "row 2, Spent: \"abc\" is not an amount" in refused(budget, "2029-04-budget.csv")


def test_a_bad_date_and_a_short_row_name_the_row():
    assert "row 2, Date: '2029-04-31' is not a date (no such day)" in refused(HEAD + "a,b,Expense,2029-04-31,m,c,1.00,\n")
    assert "row 2 has 4 values but the header has 8 columns" in refused(HEAD + "Food,Groceries,Expense,2029-04-02\n")
    assert "row 2 has more values than the header has columns" in refused(HEAD + "a,b,Expense,2029-04-02,m,c,1.00,,extra\n")


def test_trailing_blank_spreadsheet_lines_are_ignored():
    _, _, rows = parse_export(NAME, (HEAD + "a,b,Expense,2029-04-02,m,c,1.00,\n,,,,,,,\n,,,,,,,\n").encode())
    assert len(rows) == 1


def test_a_windows_1252_file_is_read_and_a_binary_one_refused_in_words():
    _, _, rows = parse_export(NAME, (HEAD + "a,b,Expense,2029-04-02,Caf\xe9,c,1.00,\n").encode("cp1252"))
    assert rows[0]["Merchant"] == "Café"
    assert "not a text file in UTF-8 or Windows-1252; save it again as \"CSV UTF-8\"" in refused(b"\x81\x8d\x8f")


def test_an_unexpected_error_is_logged_and_the_page_gets_a_plain_line(caplog):
    with caplog.at_level(logging.ERROR, logger="ledger"):
        said = file_problem("x.csv", RuntimeError('null value in column "merchant" of relation "transactions"'))
    assert "relation" not in said and "server log" in said
    assert 'relation "transactions"' in caplog.text
    assert file_problem("x.csv", ValueError("x.csv: row 2, Amount: nothing there")) == "x.csv: row 2, Amount: nothing there"


def test_the_upload_page_shows_the_row_and_no_database_text(client, reset_db):
    bad = (HEAD + 'Food,Groceries,Expense,2029-04-02,Shop,Card,"$1,234.00",\nFood,Groceries,Expense,2029-04-03,Shop,Card,notanumber,\n').encode()
    assert client.post("/upload", files=[("files", (NAME, bad, "text/csv"))]).status_code == 303
    page = client.get("/upload").text
    assert "row 3, Amount: &#34;notanumber&#34; is not an amount" in page or 'row 3, Amount: "notanumber" is not an amount' in page
    for leak in ("invalid input syntax", "portal parameter", "codec", "relation"):
        assert leak not in page


def test_upload_runs_in_a_worker_thread():
    """The upload route is a plain def, so FastAPI runs it in its thread pool and other requests are answered meanwhile."""
    from app.routes import upload, sources
    assert not inspect.iscoroutinefunction(upload.upload)
    assert not inspect.iscoroutinefunction(sources._map_confirm)


def test_two_uploads_of_one_month_at_once_both_end_cleanly(client, reset_db):
    """With uploads in worker threads, two of the same month and kind meet on UNIQUE(kind, budget_month): ingest takes turns."""
    from app import db
    from pipeline.run_pipeline import ingest
    bodies = [(HEAD + f"Food,Groceries,Expense,2029-04-0{i + 1},Shop,Card,-{i + 1}.00,\n").encode() for i in range(2)]
    errors, first_in = [], threading.Event()

    def one(i):
        try:
            with db.pool.connection() as conn:
                if i == 1:
                    first_in.wait(5)
                ingest(conn, NAME, bodies[i], commit=False)
                if i == 0:
                    first_in.set(); threading.Event().wait(0.5)   # hold the month while the other upload arrives
                conn.commit()
        except Exception as e:  # noqa: BLE001
            errors.append(e)
    ts = [threading.Thread(target=one, args=(i,)) for i in range(2)]
    [t.start() for t in ts]; [t.join(10) for t in ts]
    assert errors == []
    with db.pool.connection() as conn:
        assert conn.execute("SELECT count(*) AS n FROM source_files").fetchone()["n"] == 1
        assert conn.execute("SELECT amount FROM transactions").fetchone()["amount"] == -2   # the second one replaced the first
        assert conn.execute("SELECT count(*) AS n FROM source_file_history WHERE event='replaced'").fetchone()["n"] == 1


def _set_cookie_bytes(r) -> int:
    return max((len(v) for k, v in r.headers.multi_items() if k.lower() == "set-cookie"), default=0)


@pytest.fixture
def one_unmapped(client, reset_db):
    from app import db
    from conftest import GOLDEN, upload_files
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM item_mapping WHERE item = 'Holiday'"); conn.commit()
    upload_files(client, GOLDEN / "exports")


def test_a_huge_refused_draft_keeps_its_error_and_the_cookie_small(client, one_unmapped):
    body = "Item,CanonicalItem,Category,Flow,Note\n" + "".join(f"Item number {i} with a long name,Canonical {i},Groceries,expnse,é\n" for i in range(150))
    r = client.post("/settings/mapping/draft", data={"body": body})
    assert r.status_code == 303 and _set_cookie_bytes(r) < 3100
    page = client.get("/settings/mapping/draft").text
    assert 'id="draft-err"' in page and "too long to bring back" in page


def test_a_small_refused_draft_still_comes_back_as_typed(client, one_unmapped):
    body = "Item,CanonicalItem,Category,Flow,Note\nHoliday,Holiday,Savings,expnse,\n"
    client.post("/settings/mapping/draft", data={"body": body})
    page = client.get("/settings/mapping/draft").text
    assert "Holiday,Holiday,Savings,expnse" in page and "too long" not in page


def test_stash_form_cuts_bulky_fields_then_the_error_never_drops_it():
    from app.web_helpers import SESSION_BUDGET, session_bytes, stash_form

    class R:
        session = {"user": {"email": "a@b"}}
    r = R()
    assert stash_form(r, "f", {"body": "x" * 100, "error": "bad"}, {"body": ""})
    assert r.session["f"]["body"] == "x" * 100
    assert not stash_form(r, "f", {"body": "é" * 5000, "error": "bad"}, {"body": ""}, "; too long")
    assert r.session["f"] == {"body": "", "error": "bad; too long"} and session_bytes(r.session) <= SESSION_BUDGET
    stash_form(r, "f", {"body": "", "error": "e" * 9000}, {"body": ""})
    assert r.session["f"]["error"].startswith("eee") and r.session["f"]["error"].endswith("…") and session_bytes(r.session) <= SESSION_BUDGET
