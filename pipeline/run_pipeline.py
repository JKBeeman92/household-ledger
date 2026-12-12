"""Run the file-based pipeline against the database.

The database is the source of truth. For a rebuild we:
  1. export raw exports (transactions, budget_items) from Postgres as internal-format CSVs (pipeline/filenames.py),
  2. export the reference tables (item_mapping, cpi, goals, life_events, rules, accounts) and the typed balances into the files the scripts read,
  3. run the unchanged pipeline scripts in a scratch working directory,
  4. load ledger.csv and dash_data/*.json back into Postgres (tables `ledger`, `datasets`).

Everything here is callable from the web app; `python -m pipeline.run_pipeline` runs a rebuild from the CLI.
"""
from __future__ import annotations
import csv, io, json, logging, os, re, shutil, subprocess, sys, tempfile, hashlib
from pathlib import Path

import psycopg
from psycopg.rows import dict_row, tuple_row

from . import accounts_store, balances, filenames, mapping_store

HERE = Path(__file__).resolve().parent
SCRIPTS = ["build_ledger.py", "aggregate.py", "make_datasets.py", "make_budget_items.py"]
EXPORT_NAMES = "YYYY-MM-transactions.csv / YYYY-MM-budget.csv, or EveryDollar's <hex>-MM-YYYY-EveryDollar-Transactions|BudgetItems.csv"


class _Names:   # FN_RX.match(name): is it an export's file name, in either naming scheme (pipeline/filenames.py)
    @staticmethod
    def match(name: str) -> bool:
        return filenames.is_export(name)


FN_RX = _Names()


def norm(x: str) -> str:
    return re.sub(r"\s+", " ", (x or "").replace(" ", " ")).strip()


# ---------------------------------------------------------------- intake
_MINUS = str.maketrans({"\u2212": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-"})   # a typographic minus is a minus (#300)
_AMOUNT_RX = re.compile(r"(?P<s1>[+-]?)(?P<c1>[$£€¥]?)(?P<s2>[+-]?)(?P<int>\d{1,3}(?:,\d{3})+|\d*)(?P<frac>\.\d*)?(?P<c2>[$£€¥]?)")
_AMOUNT_HINT = "write it like 1234.56 or -12.00 (a currency sign and commas between thousands are fine)"


def export_amount(value: str | None) -> str:
    """An export's amount as plain decimal text ("1234.00", "-12.5"): a leading or trailing currency sign and commas between
    thousands are read where they cannot mean anything else; anything else raises ValueError saying what is wrong."""
    v = (value or "").strip().translate(_MINUS)
    if not v:
        raise ValueError("nothing there; every row needs an amount")
    m = _AMOUNT_RX.fullmatch(v)
    if not m or (m["s1"] and m["s2"]) or (m["c1"] and m["c2"]) or not (m["int"] or (m["frac"] or "")[1:]):   # ".50" and "12." are
        # amounts, as the database always read them; a lone "." or sign is not
        raise ValueError(f"\"{value.strip()}\" is not an amount; {_AMOUNT_HINT}")
    if m["frac"] and len(m["frac"]) > 3:
        raise ValueError(f"\"{value.strip()}\" has more than two decimal places; round it to cents")
    out = (m["s1"] or m["s2"]).replace("+", "") + (m["int"].replace(",", "") or "0") + ((m["frac"] or "") if len(m["frac"] or "") > 1 else "")
    if len(m["int"].replace(",", "").lstrip("0")) > 10:
        raise ValueError(f"\"{value.strip()}\" is too large to be an amount")
    return out


def _decode(filename: str, data: bytes) -> str:
    """The file's text: UTF-8 (with or without BOM), else Windows-1252, which is what Excel saves a plain "CSV" in."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1252")
    except UnicodeDecodeError:
        raise ValueError(f"{filename}: this is not a text file in UTF-8 or Windows-1252; save it again as \"CSV UTF-8\"") from None


def parse_export(filename: str, data: bytes):
    """Return (kind, budget_month, rows) for an export in the internal format or EveryDollar's, or raise ValueError.

    Every row is checked before anything is stored, and a refusal says in a sentence what is wrong, on which row and in which
    column (row 1 is the header), so no database or codec message reaches the page (#300). Amounts come back as plain decimals."""
    p = filenames.parse(filename)
    if not p:
        raise ValueError(f"{filename}: not named like a monthly export ({EXPORT_NAMES})")
    kind, bm = p
    text = _decode(filename, data)
    try:
        rows = list(csv.DictReader(text.splitlines(keepends=True)))
    except csv.Error as e:
        raise ValueError(f"{filename}: this is not a CSV file that can be read ({e})") from None
    need = {"transactions": {"Group", "Item", "Type", "Date", "Merchant", "Amount"}, "budget_items": {"Group", "Item", "Planned", "Spent", "Remaining"}}[kind]
    if rows and not need.issubset(rows[0].keys()):
        raise ValueError(f"{filename}: missing columns {sorted(need - set(rows[0].keys()))}")
    while rows and not any((v or "").strip() for k, v in rows[-1].items() if k is not None) and not any(rows[-1].get(None) or []):
        rows.pop()   # a spreadsheet's trailing ",,,," lines: nothing in them
    money = ("Amount",) if kind == "transactions" else ("Planned", "Spent", "Remaining")
    for n, r in enumerate(rows, start=2):
        if any(v is None for v in r.values()):
            got = sum(1 for k, v in r.items() if k is not None and v is not None)
            raise ValueError(f"{filename}: row {n} has {got} values but the header has {len(r) - (None in r)} columns; a value or a comma is missing")
        if any((x or "").strip() for x in r.get(None) or []):
            raise ValueError(f"{filename}: row {n} has more values than the header has columns; a value with a comma in it needs quotes")
        if kind == "transactions":
            try:
                filenames.iso_date(r["Date"])
            except ValueError as e:
                raise ValueError(f"{filename}: row {n}, Date: {e}") from None
        for col in money:
            try:
                r[col] = export_amount(r[col])
            except ValueError as e:
                raise ValueError(f"{filename}: row {n}, {col}: {e}") from None
    return kind, bm, rows


def file_problem(filename: str, ex: Exception) -> str:
    """What to say about a file that was not stored: a ValueError is already a sentence for the household (parse_export, a profile);
    anything else (a database or driver error) goes to the log, and the page gets a plain line, never its text (#300)."""
    if isinstance(ex, ValueError):
        return str(ex)[:300]
    logging.getLogger("ledger").error("storing %s failed: %s: %s", filename, type(ex).__name__, str(ex)[:1000])
    return "could not be stored: something unexpected went wrong (the server log has the details); check the file and upload it again"


def record_history(cur, event: str, by: str = "", **where) -> None:
    """Keep what is about to be replaced or deleted (name, sha256, row count, upload time) in source_file_history. Never the rows."""
    cond = " AND ".join(f"{k}=%s" for k in where)
    cur.execute("INSERT INTO source_file_history (kind, budget_month, filename, sha256, row_count, uploaded_at, uploaded_by, event, event_by) "
                f"SELECT kind, budget_month, filename, sha256, row_count, uploaded_at, uploaded_by, %s, %s FROM source_files WHERE {cond}", (event, by, *where.values()))


def _store_rows(cur, sid: int, kind: str, bm: str, rows: list[dict]) -> None:
    """Insert one file's rows, already in the internal (EveryDollar) shape."""
    if kind == "transactions":
        cur.executemany(
            "INSERT INTO transactions (source_file_id,budget_month,row_no,grp,item,type,date,merchant,account,amount,note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [(sid, bm, i + 2, r["Group"], r["Item"], r["Type"], _date(r["Date"]), r.get("Merchant", ""), r.get("Account", ""), r["Amount"], r.get("Note", "")) for i, r in enumerate(rows)],
        )
    else:
        cur.executemany(
            "INSERT INTO budget_items (source_file_id,budget_month,grp,item,planned,spent,remaining) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            [(sid, bm, r["Group"], r["Item"], r["Planned"], r["Spent"], r["Remaining"]) for r in rows],
        )


FILE_LOCK = 0x6C66   # advisory lock class (with hashtext of kind:month) taken while one export file is replaced


def ingest(conn: psycopg.Connection, filename: str, data: bytes, uploaded_by: str = "", *,
           profile: dict | None = None, kind: str | None = None, budget_month: str | None = None, commit: bool = True) -> dict:
    """Store one export file. Replaces an existing file of the same kind+month.

    Without `profile` the file must be an EveryDollar export, named as EveryDollar names it. With a profile ({"id", "spec"} from
    source_profiles) the caller says which kind of file it is and for which budget month; the file is kept as uploaded and its
    rows are read through the profile's mapping. commit=False leaves the transaction open, so a batch is stored whole or not at all
    (store_planned, #165)."""
    if profile is None:
        kind, bm, rows = parse_export(filename, data)
        content, profile_id = None, None
    else:
        from .sources import apply
        if kind not in ("transactions", "budget_items"):
            raise ValueError(f"{filename}: say whether this is the transactions file or the budget file")
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", budget_month or ""):
            raise ValueError(f"{filename}: the budget month must be YYYY-MM")
        bm, rows = budget_month, apply(kind, data, profile["spec"])
        content, profile_id = data, profile["id"]
    sha = hashlib.sha256(data).hexdigest()
    with conn.cursor(row_factory=tuple_row) as cur:
        # two uploads of the same month and kind, at once, take turns here: the second replaces the first instead of failing on
        # UNIQUE(kind, budget_month) (#300; uploads run in worker threads). Held until this transaction ends.
        cur.execute("SELECT pg_advisory_xact_lock(%s, hashtext(%s))", (FILE_LOCK, f"{kind}:{bm}"))
        record_history(cur, "replaced", uploaded_by, kind=kind, budget_month=bm)
        cur.execute("DELETE FROM source_files WHERE kind=%s AND budget_month=%s", (kind, bm))
        cur.execute(
            "INSERT INTO source_files (kind, budget_month, filename, sha256, row_count, uploaded_by, profile_id, content) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
            (kind, bm, os.path.basename(filename), sha, len(rows), uploaded_by, profile_id, content),
        )
        _store_rows(cur, cur.fetchone()[0], kind, bm, rows)
    if commit:
        conn.commit()
    return {"kind": kind, "budget_month": bm, "rows": len(rows), "sha256": sha}


def stored_files(conn: psycopg.Connection) -> dict[tuple[str, str], str]:
    """{(kind, budget month): sha256} of every stored export file."""
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT kind, budget_month, sha256 FROM source_files")
        return {(k, m): sha for k, m, sha in cur.fetchall()}


def plan_files(conn: psycopg.Connection, files: list[tuple[str, bytes]], *, default_mode: bool, profile_name: str | None = None,
               present: set[tuple[str, str]] = frozenset()) -> list[dict]:
    """The dry run of a batch of files not named like exports (#165): sources.plan_batch against the saved profiles (only
    `profile_name`'s when given; ValueError if there is none by that name) and the files already stored. Stores nothing."""
    from .sources import plan_batch
    profiles = load_profiles(conn)
    if profile_name is not None:
        profiles = [p for p in profiles if p["name"] == profile_name.strip()]
        if not profiles:
            raise ValueError(f"no saved source profile is called {profile_name!r}")
    plan = plan_batch(files, profiles, default_mode=default_mode, present=set(present), stored=stored_files(conn))
    conn.commit()   # read only: end the transaction the reads opened
    return plan


def plan_named(files: list[tuple[str, bytes]], stored: dict[tuple[str, str], str]) -> list[dict]:
    """The dry run of files named like exports (the internal format, EveryDollar's) that a zip holds with another tool's files
    (#165): read as ingest reads them, in plan_batch's shape (profile None, "named": True), so the whole zip waits for the one
    confirmation and is stored in one transaction, and plan_batch can refuse a profiled file for the same month and kind (the
    batch's own export wins, as on the command line). Stores nothing."""
    out = []
    for i, (name, data) in enumerate(files):
        e = {"i": i, "name": name, "profile": None, "profile_id": None, "kind": None, "month": None, "how": "named like an export",
             "rows": 0, "state": "refused", "detail": "", "named": True}
        out.append(e)
        try:
            kind, bm, rows = parse_export(os.path.basename(name), data)
        except Exception as ex:  # noqa: BLE001  a bad file is named in the table, not stored
            e["detail"] = file_problem(name, ex); continue
        e.update(kind=kind, month=bm, rows=len(rows), state="ready")
        if stored.get((kind, bm)) == hashlib.sha256(data).hexdigest():
            e.update(state="unchanged", detail="already stored, unchanged")
        elif (kind, bm) in stored:
            e["detail"] = f"replaces the stored {bm} file"
    return out


def store_planned(conn: psycopg.Connection, plan: list[dict], files: list[tuple[str, bytes]], uploaded_by: str = "", *,
                  atomic: bool = True) -> list[dict]:
    """Store the files of a plan that are ready, each through its profile (or by its name, for plan_named's entries), for the
    month and kind the plan found. atomic: all of them in one transaction, or none (a zip's batch, confirmed once); otherwise each
    on its own, and one that fails is reported and the rest go on (the import directory). Returns [{"name", "ok", "detail"}] for
    the ready files."""
    specs = {p["id"]: p["spec"] for p in load_profiles(conn)}
    out = []
    for e in (x for x in plan if x["state"] == "ready"):
        try:
            if e.get("named"):
                info = ingest(conn, files[e["i"]][0], files[e["i"]][1], uploaded_by=uploaded_by, commit=not atomic)
                out.append({"name": e["name"], "ok": True, "detail": f"{info['budget_month']}, {info['kind'].replace('_', ' ')}, {info['rows']} rows, named like an export"})
                continue
            info = ingest(conn, files[e["i"]][0], files[e["i"]][1], uploaded_by=uploaded_by, profile={"id": e["profile_id"], "spec": specs[e["profile_id"]]},
                          kind=e["kind"], budget_month=e["month"], commit=not atomic)
            out.append({"name": e["name"], "ok": True, "detail": f"{info['budget_month']}, {info['kind'].replace('_', ' ')}, {info['rows']} rows, read with “{e['profile']}”"})
        except Exception as ex:  # noqa: BLE001
            conn.rollback()
            if atomic:
                raise ValueError(f"{e['name']}: {file_problem(e['name'], ex)}") from None
            out.append({"name": e["name"], "ok": False, "detail": file_problem(e["name"], ex)})
    conn.commit()
    return out


def reapply_profile(conn: psycopg.Connection, profile_id: int) -> int:
    """Re-read every stored file of a profile through its current spec, replacing the rows derived from them, in one transaction.
    The files themselves are not touched. Returns the number of files; raises ValueError naming the file that no longer reads."""
    from .sources import apply, ProfileError
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT spec FROM source_profiles WHERE id=%s", (profile_id,))
        row = cur.fetchone()
        if row is None:
            raise ValueError("no such profile")
        cur.execute("SELECT id, kind, budget_month, filename, content FROM source_files WHERE profile_id=%s ORDER BY budget_month, kind", (profile_id,))
        files = cur.fetchall()
        try:
            for f in files:
                rows = apply(f["kind"], bytes(f["content"]), row["spec"])
                cur.execute(f"DELETE FROM {'transactions' if f['kind'] == 'transactions' else 'budget_items'} WHERE source_file_id=%s", (f["id"],))
                _store_rows(cur, f["id"], f["kind"], f["budget_month"], rows)
                cur.execute("UPDATE source_files SET row_count=%s WHERE id=%s", (len(rows), f["id"]))
        except ProfileError as e:
            conn.rollback()
            raise ValueError(f"{f['filename']} ({f['budget_month']}): {e}") from None
    conn.commit()
    return len(files)


def save_profile(conn: psycopg.Connection, spec: dict, commit: bool = True) -> int:
    """Insert or update a profile by name (validated first); returns its id. The caller re-applies it to stored files if it changed:
    pass commit=False and let reapply_profile commit, so a profile that no longer reads its files is never saved."""
    from .sources import validate_profile
    validate_profile(spec)
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("INSERT INTO source_profiles (name, spec) VALUES (%s, %s) ON CONFLICT (name) DO UPDATE SET spec=EXCLUDED.spec, updated_at=now() RETURNING id",
                    (spec["name"].strip(), json.dumps(spec)))
        pid = cur.fetchone()[0]
    if commit:
        conn.commit()
    return pid


def load_profiles(conn: psycopg.Connection) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT p.id, p.name, p.spec, p.updated_at, count(f.id)::int AS files FROM source_profiles p LEFT JOIN source_files f ON f.profile_id=p.id "
                    "GROUP BY p.id ORDER BY p.name")
        return cur.fetchall()


def _date(value: str) -> str:
    yy, mm, dd = filenames.iso_date(value)   # YYYY-MM-DD, or EveryDollar's MM/DD/YYYY
    return f"{yy}-{mm}-{dd}"


# ---------------------------------------------------------------- reconcile (in SQL, same rule as reconcile.py)
def reconcile(conn: psycopg.Connection, budget_month: str | None = None) -> dict:
    """Sum of signed Amount per (month, item) must equal the summary's Spent. Returns counts + mismatches."""
    where = "WHERE t.budget_month = %s" if budget_month else ""
    args = (budget_month,) if budget_month else ()
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"""
          WITH tx AS (SELECT budget_month, item, SUM(amount) AS s, COUNT(*) AS n FROM transactions t {where} GROUP BY 1,2),
               bi AS (SELECT budget_month, item, spent FROM budget_items b {where.replace('t.', 'b.')})
          SELECT COALESCE(bi.budget_month, tx.budget_month) AS budget_month, COALESCE(bi.item, tx.item) AS item,
                 bi.spent, tx.s AS txn_sum, tx.n AS txn_count,
                 CASE WHEN bi.spent IS NULL THEN 'ITEM_NOT_IN_SUMMARY'
                      WHEN tx.s IS NULL AND bi.spent = 0 THEN 'OK_NO_ACTIVITY'
                      WHEN tx.s IS NULL THEN 'NO_TXNS_BUT_SPENT'
                      WHEN ABS(tx.s - bi.spent) < 0.005 THEN 'OK' ELSE 'MISMATCH' END AS status
          FROM bi FULL OUTER JOIN tx ON bi.budget_month = tx.budget_month AND bi.item = tx.item
        """, args + args if budget_month else ())
        rows = cur.fetchall()
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    bad = [dict(r, spent=float(r["spent"]) if r["spent"] is not None else None, txn_sum=float(r["txn_sum"]) if r["txn_sum"] is not None else None)
           for r in rows if r["status"] not in ("OK", "OK_NO_ACTIVITY")]
    return {"counts": counts, "problems": bad, "clean": not bad}


def unmapped_items(conn: psycopg.Connection) -> list[dict]:
    """Items in the raw exports that have no mapping row, worst (most rows) first."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT item FROM item_mapping")
        mapped = {r["item"] for r in cur.fetchall()}
        cur.execute("""SELECT item, MIN(grp) AS grp, array_agg(DISTINCT budget_month ORDER BY budget_month) AS months, SUM(n)::int AS n, SUM(amt) AS amount FROM (
                         SELECT item, grp, budget_month, COUNT(*) AS n, SUM(amount) AS amt FROM transactions GROUP BY 1,2,3
                         UNION ALL SELECT item, grp, budget_month, 0, 0 FROM budget_items) u GROUP BY item""")
        found: dict[str, dict] = {}
        for r in cur.fetchall():
            k = norm(r["item"])
            if k in mapped:
                continue
            f = found.setdefault(k, {"item": k, "group": r["grp"], "months": set(), "rows": 0, "amount": 0.0})
            f["months"].update(r["months"]); f["rows"] += r["n"]; f["amount"] += float(r["amount"])
    out = [dict(f, months=sorted(f["months"]), amount=round(f["amount"], 2)) for f in found.values()]
    return sorted(out, key=lambda f: (-f["rows"], f["item"]))


def save_findings(conn: psycopg.Connection, build_id: int, findings: dict) -> None:
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("UPDATE build_log SET findings=%s::jsonb WHERE id=%s", (json.dumps(findings), build_id))
    conn.commit()


# ---------------------------------------------------------------- rebuild
def export_for_pipeline(conn: psycopg.Connection, wd: Path) -> None:
    (wd / "txns").mkdir(parents=True, exist_ok=True)
    (wd / "summaries").mkdir(parents=True, exist_ok=True)
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, kind, budget_month, filename FROM source_files ORDER BY budget_month")
        files = cur.fetchall()
        for f in files:
            bm = f["budget_month"]
            if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", bm):   # only an upload from before 0.5.0 could have stored one
                raise ValueError(f"{f['filename']} is stored under budget month {bm}, which is not a month: delete that month on Close a month, "
                                 "then rebuild")
            if f["kind"] == "transactions":
                cur.execute("SELECT grp,item,type,to_char(date,'YYYY-MM-DD') d,merchant,account,amount,note FROM transactions WHERE source_file_id=%s ORDER BY row_no", (f["id"],))
                path = wd / "txns" / filenames.neutral_name("transactions", bm)   # the internal format (#161)
                with open(path, "w", newline="", encoding="utf-8") as out:
                    w = csv.writer(out, quoting=csv.QUOTE_ALL); w.writerow(["Group", "Item", "Type", "Date", "Merchant", "Account", "Amount", "Note"])
                    for r in cur: w.writerow([r["grp"], r["item"], r["type"], r["d"], r["merchant"], r["account"], f"{r['amount']:.2f}", r["note"]])
            else:
                cur.execute("SELECT grp,item,planned,spent,remaining FROM budget_items WHERE source_file_id=%s ORDER BY id", (f["id"],))
                path = wd / "summaries" / filenames.neutral_name("budget_items", bm)
                with open(path, "w", newline="", encoding="utf-8") as out:
                    w = csv.writer(out, quoting=csv.QUOTE_ALL); w.writerow(["Group", "Item", "Planned", "Spent", "Remaining"])
                    for r in cur: w.writerow([r["grp"], r["item"], f"{r['planned']:.2f}", f"{r['spent']:.2f}", f"{r['remaining']:.2f}"])
        # reference tables
        cur.execute("SELECT item, canonical_item, category, flow, note, debt_type, fund FROM mapping_rows ORDER BY item")
        with open(wd / "item_mapping.csv", "w", newline="") as out:   # DebtType: the optional sixth column (#141); Fund the seventh (#318)
            w = csv.writer(out); w.writerow(["Item", "CanonicalItem", "Category", "Flow", "Note", "DebtType", "Fund"])
            for r in cur: w.writerow([r["item"], r["canonical_item"], r["category"], r["flow"], r["note"], r["debt_type"] or "", "yes" if r["fund"] else ""])
        cur.execute("SELECT month, cpi, source FROM cpi ORDER BY month")
        with open(wd / "cpi_u.csv", "w", newline="") as out:
            w = csv.writer(out); w.writerow(["month", "cpi", "source"])
            for r in cur: w.writerow([r["month"], f"{r['cpi']:.3f}", r["source"]])
        cur.execute("SELECT key, value, unit, label, note, confirmed_at, target_amount, target_month, funded_by, funded_kind, since_month, done_at, done_month "
                    "FROM goals ORDER BY key")   # the dated columns: planned purchases (#158)
        goals = [dict(r, value=float(r["value"]) if r["value"] is not None else None, confirmed_at=r["confirmed_at"].isoformat() if r["confirmed_at"] else None,
                      target_amount=float(r["target_amount"]) if r["target_amount"] is not None else None, done_at=r["done_at"].isoformat() if r["done_at"] else None)
                 for r in cur]
        cur.execute("SELECT month m, label, kind, person, on_chart, new_normal FROM life_events ORDER BY month, label")
        with open(wd / "events.json", "w") as out:   # kind and person only when set (#109), on_chart only when off (#140), new_normal only when set (#159): plain events read as before
            json.dump([{k: v for k, v in r.items() if v is not None and not (k == "on_chart" and v) and not (k == "new_normal" and not v)} for r in cur], out)
        # accounts and month-end balances (#143): read by make_datasets.py through pipeline/balances.py
        cur.execute(f"SELECT {', '.join(balances.ACCOUNT_COLUMNS)} FROM accounts ORDER BY name")
        with open(wd / "accounts.csv", "w", newline="") as out:
            w = csv.writer(out); w.writerow(balances.ACCOUNT_COLUMNS)
            for r in cur: w.writerow(["" if r[c] is None else (str(r[c]).lower() if isinstance(r[c], bool) else r[c]) for c in balances.ACCOUNT_COLUMNS])
        cur.execute("SELECT account, budget_month, amount, source FROM balances ORDER BY account, budget_month")
        with open(wd / "balances.csv", "w", newline="") as out:
            w = csv.writer(out); w.writerow(balances.BALANCE_COLUMNS)
            for r in cur: w.writerow([r["account"], r["budget_month"], f"{r['amount']:.2f}", r["source"]])
        # decisions (#155): read by make_budget_items.py through pipeline/decisions.py; the private note stays behind
        cur.execute("SELECT id, made_in, text, kind, target, until, person, status FROM decisions ORDER BY made_in, id")
        decisions = [dict(r) for r in cur]
        cur.execute("SELECT decision_id, month, verdict, auto_verdict, auto_figure FROM decision_checks ORDER BY decision_id, month")
        checks = [dict(r, auto_figure=float(r["auto_figure"]) if r["auto_figure"] is not None else None) for r in cur]
        with open(wd / "decisions.json", "w") as out:
            json.dump({"decisions": decisions, "checks": checks}, out)
        # estimated tax payments ticked at the check-in (#153), read by make_budget_items.py through pipeline/tax.py
        cur.execute("SELECT month, amount FROM tax_payments ORDER BY month")
        with open(wd / "tax_payments.json", "w") as out:
            json.dump([{"month": r["month"], "amount": float(r["amount"]) if r["amount"] is not None else None} for r in cur], out)
        # the yearly withholding check (#153): each tax year's outcome, read by make_budget_items.py through pipeline/years.py
        cur.execute("SELECT year, amount FROM tax_outcomes ORDER BY year")
        with open(wd / "tax_outcomes.json", "w") as out:
            json.dump([{"year": r["year"], "amount": float(r["amount"])} for r in cur], out)
        # yearly bills (#151): the household's own list, read by make_budget_items.py through pipeline/yearly_bills.py
        cur.execute("SELECT item, month, amount, every_years, funded_by, source FROM yearly_bills ORDER BY item")
        with open(wd / "yearly_bills.csv", "w", newline="") as out:
            w = csv.writer(out); w.writerow(["item", "month", "amount", "every_years", "funded_by", "source"])
            for r in cur: w.writerow([r["item"], r["month"], "" if r["amount"] is None else f"{r['amount']:.2f}", r["every_years"], r["funded_by"] or "", r["source"]])
        cur.execute("SELECT value FROM settings WHERE key='rules'")
        row = cur.fetchone()
    with open(wd / "rules.json", "w") as out:
        json.dump(row["value"] if row else {}, out)
    (wd / "dash_data").mkdir(exist_ok=True)
    with open(wd / "dash_data" / "goals.json", "w") as out:
        json.dump(goals, out)


def run_scripts(wd: Path) -> str:
    log = []
    for s in SCRIPTS:
        p = subprocess.run([sys.executable, "-I", str(HERE / s)], cwd=wd, capture_output=True, text=True, timeout=600)
        log.append(f"$ {s}\n{p.stdout}{p.stderr}")
        if p.returncode != 0:
            raise RuntimeError("\n".join(log))
    return "\n".join(log)


def _read(path: Path) -> str:
    with open(path) as f:
        return f.read()


def load_outputs(conn: psycopg.Connection, wd: Path) -> dict:
    counts = {}
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("TRUNCATE ledger")
        with open(wd / "ledger.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        cur.executemany(
            """INSERT INTO ledger (budget_month,calendar_month,date,grp,item,type,canonical_item,category,flow,merchant,merchant_norm,amount,amount_real,
               earner,payer,employer,is_transfer,is_plug,transfer_pair,in_totals,has_note,note,source_file,source_row)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            [(r["BudgetMonth"], r["CalendarMonth"], r["Date"], r["Group"], r["Item"], r["Type"], r["CanonicalItem"], r["Category"], r["Flow"],
              r["Merchant"], r["MerchantNorm"], r["Amount"], r["AmountReal"], r["Earner"], r["Payer"], r["Employer"],
              r["IsTransfer"] == "1", r["IsPlug"] == "1", int(r["TransferPair"]) if r["TransferPair"] else None, r["InTotals"] == "1",
              r["HasNote"] == "1", r["Note"], r["SourceFile"], int(r["SourceRow"])) for r in rows],
        )
        counts["ledger"] = len(rows)
        for p in sorted((wd / "dash_data").glob("*.json")):
            with open(p) as f:
                data = json.load(f)
            cur.execute("INSERT INTO datasets (name, rows, row_count) VALUES (%s,%s,%s) ON CONFLICT (name) DO UPDATE SET rows=EXCLUDED.rows, row_count=EXCLUDED.row_count, built_at=now()",
                        (p.stem, json.dumps(data), len(data)))
            counts[p.stem] = len(data)
        # review dataset comes from the reviews table
        cur.execute("SELECT month, sections FROM reviews ORDER BY month")
        review_rows = [dict(m=m, **sec) for m, secs in cur.fetchall() for sec in secs]
        cur.execute("INSERT INTO datasets (name, rows, row_count) VALUES ('review',%s,%s) ON CONFLICT (name) DO UPDATE SET rows=EXCLUDED.rows, row_count=EXCLUDED.row_count, built_at=now()",
                    (json.dumps(review_rows), len(review_rows)))
    conn.commit()
    return counts


BUILD_LOCK = (0x6C65, 0x6264)  # advisory lock (two int4 keys) held, on the building connection, for the whole of a rebuild


class BuildBusy(RuntimeError):
    """Another rebuild holds the lock (this process or another one)."""


class ImportRebuildFailed(RuntimeError):
    """import_dir stored its files, then the rebuild after them failed. The message says both, and what to do about it."""
    def __init__(self, message: str, loaded: int, skipped: int):
        super().__init__(message)
        self.loaded, self.skipped = loaded, skipped


def _rebuild_failure(conn: psycopg.Connection, loaded: int, skipped: int, e: Exception) -> str:
    head = f"{loaded} file(s) stored, {skipped} unchanged; the rebuild after them failed"
    try:
        um = unmapped_items(conn)
    except Exception:  # noqa: BLE001  the message must not hide the original failure
        conn.rollback(); um = []
    if um:
        names = ", ".join(repr(x["item"]) for x in um[:3]) + (f" and {len(um) - 3} more" if len(um) > 3 else "")
        return (f"{head}: {len(um)} item(s) have no mapping ({names}). The files are kept; add the items on Settings → Item mapping, "
                "then press Rebuild without uploading on Close a month.")
    last = next((ln.strip() for ln in reversed(str(e).splitlines()) if ln.strip()), type(e).__name__)
    return f"{head}: {last[:500]}. The files are kept; fix the cause, then press Rebuild without uploading on Close a month."


def build_running(conn: psycopg.Connection) -> bool:
    """True while some session holds the build lock. A crashed process drops its session, and with it the lock."""
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT 1 FROM pg_locks WHERE locktype='advisory' AND classid=%s AND objid=%s AND objsubid=2 AND granted "
                    "AND database = (SELECT oid FROM pg_database WHERE datname = current_database())", BUILD_LOCK)   # advisory locks are per database
        busy = cur.fetchone() is not None
    conn.commit()
    return busy


MAX_PASSES = 3   # a rebuild runs again while the source files keep changing underneath it, at most this many times


def source_fingerprint(conn: psycopg.Connection) -> str:
    """Identity of the stored export files: changes on every upload, replacement and delete (a replaced file gets a new id)."""
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT coalesce(md5(string_agg(id::text || ':' || sha256, ',' ORDER BY id)), '') FROM source_files")
        fp = cur.fetchone()[0]
    conn.commit()
    return fp


def rebuild(conn: psycopg.Connection) -> dict:
    """Rebuild ledger and datasets. Only one rebuild runs at a time across all processes (BuildBusy otherwise).
    If the source files changed while a pass was running (an upload or delete arrived mid-build), build again, at most MAX_PASSES times.
    The check is made after the lock is released: a request that saw the lock held and so queued nothing has committed its change before that,
    and one that comes later finds no build running and starts its own."""
    res = None
    for attempt in range(MAX_PASSES):
        with conn.cursor(row_factory=tuple_row) as cur:
            cur.execute("SELECT pg_try_advisory_lock(%s, %s)", BUILD_LOCK)
            got = cur.fetchone()[0]
        if not got:
            conn.commit()
            if attempt == 0:
                raise BuildBusy("a rebuild is already running")
            return res   # someone else started a build after our last pass; it reads the newest files
        try:
            res = _rebuild(conn)
        finally:
            conn.rollback()
            with conn.cursor(row_factory=tuple_row) as cur:
                cur.execute("SELECT pg_advisory_unlock(%s, %s)", BUILD_LOCK)
            conn.commit()
        if source_fingerprint(conn) == res["sources"]:
            return res
    conn.execute("UPDATE build_log SET summary = summary || %s WHERE id=%s", ("; the source files changed again during the build: press Rebuild", res["build_id"]))
    conn.commit()
    res["summary"] += "; the source files changed again during the build: press Rebuild"
    return res


def describe_problems(problems: list[dict], conn: psycopg.Connection) -> list[str]:
    """Reconciliation problems as sentences, status code last (the Method tab and the findings use the code). A month whose
    BudgetItems file is missing makes every envelope "not in summary": that is said once, not once per envelope."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT budget_month FROM source_files GROUP BY 1 HAVING bool_and(kind = 'transactions')")
        no_budget = {r["budget_month"] for r in cur.fetchall()}
    money = lambda v: f"{v:,.2f}" if v is not None else "—"
    out, collapsed = [], {}
    for p in problems:
        m, item, st = p.get("budget_month"), p.get("item"), p.get("status")
        if st == "ITEM_NOT_IN_SUMMARY" and m in no_budget:
            collapsed[m] = collapsed.get(m, 0) + 1; continue
        if st == "ITEM_NOT_IN_SUMMARY":
            out.append(f"{m} {item}: {p.get('txn_count') or 0} transaction(s) totalling {money(p.get('txn_sum'))}, but no line for it in the budget file ({st})")
        elif st == "NO_TXNS_BUT_SPENT":
            out.append(f"{m} {item}: the budget file says {money(p.get('spent'))} was spent, but there are no transactions ({st})")
        else:
            out.append(f"{m} {item}: transactions total {money(p.get('txn_sum'))}, the budget file says {money(p.get('spent'))} ({st})")
    return [f"{m}: {n} envelope(s) have transactions but no budget line, because the BudgetItems file is missing (ITEM_NOT_IN_SUMMARY)"
            for m, n in sorted(collapsed.items())] + out


def pass_through_findings(wd: Path) -> list[dict]:
    """The months build_ledger.py found where an item that is usually quiet took in more than is usual for it and large for the
    household (#107). Absent when the scripts are older than the file, which reads as none."""
    p = wd / "pass_through.json"
    return json.loads(_read(p)) if p.exists() else []


def pass_through_after(h: dict) -> str:
    """What went back out after a pass-through finding, as evidence: '$X went back out ...', or that none did. Empty with no window."""
    money = lambda v: f"{v:,.2f}"
    n = h.get("months_after", h.get("window"))
    if h.get("later_outflows") is None:
        return ""
    if not n:
        return "no months after it yet"
    span = f"the {n} month{'' if n == 1 else 's'} after"
    return (f"{money(h['later_outflows'])} more than usual went back out through it in {span}" if h["later_outflows"]
            else f"none went back out through it in {span} (a transfer may have carried it)")


def describe_pass_through(held: list[dict]) -> list[str]:
    """The pass-through findings as sentences for the build log, each ending with the fix (Flow exclude), as the page says it."""
    money = lambda v: f"{v:,.2f}"
    out = []
    for h in held:
        after = pass_through_after(h)
        out.append(f"{h['m']} {', '.join(h['items'])}: {money(h['inflow'])} came in, against a usual {money(h['median'])} a month"
                   + (f" and a floor of {money(h['floor'])} for this household" if h.get("floor") is not None else "")
                   + (f"; {after}" if after else "") + ". Money held for someone else? "
                   f"Set Flow exclude on {' and '.join(h['items'])}.")
    return out


def incomplete_months_note(conn: psycopg.Connection) -> str:
    """'2026-06: the BudgetItems file is missing (upload it to finish this month). ' for every month with only one of its two files."""
    with conn.cursor(row_factory=dict_row) as cur:   # the app's pool and the CLI's plain connection return different row shapes
        cur.execute("""SELECT budget_month, bool_or(kind = 'transactions') AS has_txns FROM source_files
                       GROUP BY 1 HAVING count(DISTINCT kind) < 2 ORDER BY 1""")
        rows = cur.fetchall()
    return "".join(f"{r['budget_month']}: the {'BudgetItems' if r['has_txns'] else 'Transactions'} file is missing "
                   "(upload it to finish this month). " for r in rows)


def _rebuild(conn: psycopg.Connection) -> dict:
    with conn.cursor(row_factory=tuple_row) as cur:
        # holding the lock, so any row still unfinished belongs to a process that died mid-build
        cur.execute("UPDATE build_log SET finished_at=now(), ok=false, summary='interrupted: the process stopped before this build finished' WHERE finished_at IS NULL")
        cur.execute("INSERT INTO build_log DEFAULT VALUES RETURNING id"); bid = cur.fetchone()[0]
    conn.commit()
    note = incomplete_months_note(conn)   # half a month reconciles as every envelope wrong: name the missing file first
    sources = source_fingerprint(conn)   # what this pass builds from; rebuild() compares it with the files once the pass is over
    wd = Path(tempfile.mkdtemp(prefix="ledger-build-"))
    try:
        rec = reconcile(conn)
        # recorded before the scripts run: an unmapped item makes build_ledger.py exit, and that is when the list matters most
        findings = {"unmapped": unmapped_items(conn), "reconciliation": dict(rec, problems=rec["problems"][:200])}
        save_findings(conn, bid, findings)
        held: list[dict] = []
        if conn.execute("SELECT 1 FROM source_files LIMIT 1").fetchone() is None:   # every month deleted: nothing to build, derived tables empty
            conn.execute("TRUNCATE ledger, datasets"); log = "no source files loaded; ledger and datasets emptied"; counts = {"ledger": 0}
        else:
            export_for_pipeline(conn, wd)
            log = run_scripts(wd)
            counts = load_outputs(conn, wd)
            held = pass_through_findings(wd)
        save_findings(conn, bid, {**findings, "pass_through": held[:200]})   # known only once build_ledger.py has run (#107)
        n_ok = sum(v for k, v in rec["counts"].items() if k.startswith("OK"))
        summary = note + (f"{counts.get('ledger')} ledger rows; " + (f"all {n_ok} envelope-months reconcile" if rec["clean"]
                   else f"{len(rec['problems'])} envelope-month(s) do not reconcile (listed below)"))
        detail = log + "".join(f"\nReconciliation: {line}" for line in describe_problems(rec.get("problems", []), conn)) \
                     + "".join(f"\nPass-through: {line}" for line in describe_pass_through(held))
        with conn.cursor(row_factory=tuple_row) as cur:
            cur.execute("UPDATE build_log SET finished_at=now(), ok=true, summary=%s, detail=%s WHERE id=%s", (summary, detail, bid))
        conn.commit()
        return {"ok": True, "summary": summary, "reconciliation": rec, "counts": counts, "sources": sources, "build_id": bid, "pass_through": held}
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        with conn.cursor(row_factory=tuple_row) as cur:
            cur.execute("UPDATE build_log SET finished_at=now(), ok=false, summary=%s, detail=%s WHERE id=%s", ((note + str(e))[:500], note + str(e), bid))
        conn.commit()
        raise
    finally:
        shutil.rmtree(wd, ignore_errors=True)


# ---------------------------------------------------------------- bulk import
SEED_CSVS = {"item_mapping.csv", "cpi_u.csv", "accounts.csv", "balances.csv", "yearly_bills.csv"}   # seed_reference_tables' files, not exports


def other_csv(path: Path, root: Path) -> bool:
    """Whether a CSV under root that is not named like an export is offered to the source profiles (#165): not a seed file, and not
    under a dot-folder or dot-named, the way to keep an unrelated CSV (a bank statement, notes) in the import directory without
    it being named as a failure in the build log at every start."""
    rel = path.relative_to(root) if path.is_relative_to(root) else Path(path.name)
    return not filenames.is_export(path.name) and path.name not in SEED_CSVS and not any(part.startswith(".") for part in rel.parts)


def import_dir(conn: psycopg.Connection, import_dir: Path, uploaded_by: str = "import") -> dict:
    """Load every export under import_dir that is new or changed (by sha256), then rebuild once if anything loaded.
    Safe to run at every start: already-loaded files are skipped, so the directory can stay in place.

    Files named like exports (the internal format, EveryDollar's) are read as they are. Once a source profile is saved, the other
    CSVs are matched against the saved profiles by their headers (#165), and their months come from the profile's own month rule
    (month_from) only: nobody sees this import before it stores, so the dates are never guessed from without one. A file that no
    profile recognises, or that has no month or no other half, is not stored and is named in the build log. The seed files
    (item_mapping.csv, accounts.csv, …: the sample household's folder is both) are not exports and are left alone."""
    import_dir = Path(import_dir)
    if not import_dir.is_dir():
        return {"loaded": 0, "skipped": 0}
    known = stored_files(conn)
    loaded = skipped = 0
    failed: list[dict] = []
    csvs = sorted(import_dir.rglob("*.csv"))
    named = [x for x in csvs if filenames.is_export(x.name)]
    other = [x for x in csvs if other_csv(x, import_dir)]
    if other and load_profiles(conn):
        files = [(str(x.relative_to(import_dir)), x.read_bytes()) for x in other]
        plan = plan_files(conn, files, default_mode=False, present={filenames.parse(x.name) for x in named})
        skipped += sum(1 for e in plan if e["state"] == "unchanged")
        failed += [{"file": e["name"], "error": e["detail"]} for e in plan if e["state"] == "refused"]
        for r in store_planned(conn, plan, files, uploaded_by, atomic=False):
            if r["ok"]:
                loaded += 1
            else:
                failed.append({"file": r["name"], "error": r["detail"]})
    conn.commit()
    for f in named:
        data = f.read_bytes()
        kind, bm = filenames.parse(f.name)
        if known.get((kind, bm)) == hashlib.sha256(data).hexdigest():
            skipped += 1; continue
        try:
            ingest(conn, f.name, data, uploaded_by=uploaded_by); loaded += 1
        except Exception as e:  # noqa: BLE001  one bad file must not stop the others
            conn.rollback()
            failed.append({"file": f.name, "error": file_problem(f.name, e)})
    conn.commit()
    try:
        res = rebuild(conn) if loaded else None
    except BuildBusy:
        raise
    except Exception as e:  # noqa: BLE001  the files are committed above: say so, rather than "import failed"
        raise ImportRebuildFailed(_rebuild_failure(conn, loaded, skipped, e), loaded, skipped) from e
    finally:
        if failed:   # after the rebuild, so this is the newest build_log row and the failure shows on the dashboard and the build log
            lines = "".join(f"\n{x['file']}: {x['error']}" for x in failed)
            conn.execute("INSERT INTO build_log (finished_at, ok, summary, detail) VALUES (now(), false, %s, %s)",
                         (f"import: {len(failed)} file(s) could not be loaded ({failed[0]['file']}: {failed[0]['error']})"[:500], f"{len(failed)} import file(s) failed:{lines}"))
            conn.commit()
    return {"loaded": loaded, "skipped": skipped, "failed": failed, "rebuild": res and res["summary"]}


# ---------------------------------------------------------------- seed
EVENT_KINDS = ("job", "move", "family", "health", "purchase", "debt", "other")   # the CHECK in db/migrations/0109_life_event_kind.sql


def _seed_event_fields(e: dict, path) -> tuple[str | None, str | None, bool, bool]:
    """A seed event's kind, person, on_chart switch (#140) and new_normal mark (#159), checked as the Settings editor and set-events
    check them; a bad one stops seeding with a message naming it, rather than a bare constraint error. A file without on_chart (every
    file before 0.9.0) puts every event on the chart; one without new_normal marks none."""
    where = f"{path}: event {e.get('m')} {e.get('label')!r}"
    for f in ("kind", "person"):
        if e.get(f) is not None and not isinstance(e.get(f), str):
            raise ValueError(f"{where}: {f} must be text")
    kind = (e.get("kind") or "").strip().lower() or None
    if kind and kind not in EVENT_KINDS:
        raise ValueError(f"{where}: kind {kind!r} is not one of {', '.join(EVENT_KINDS)} (or leave it out)")
    from app.routes.settings import check_on_chart, new_normal_value   # one rule with Settings, the JSON editor and set-events: missing or null is on
    on_chart = check_on_chart(e.get("on_chart"))
    if on_chart is None:
        raise ValueError(f"{where}: on_chart must be yes or no, true or false (or leave it out)")
    new_normal = new_normal_value(e.get("new_normal"))   # the same rule: missing, null or empty is false
    if new_normal is None:
        raise ValueError(f"{where}: new_normal must be yes or no, true or false (or leave it out)")
    return kind, (e.get("person") or "").strip() or None, on_chart, new_normal


# the yearly checklist's seven defaults as db/migrations/0157_yearly_checklist.sql ships them (#157): a seed file replaces the list only
# while it is still exactly these and nothing is ticked (tests/test_yearly_checklist.py keeps the two equal)
YEARLY_CHECKLIST_DEFAULTS = [("insurance", "Review insurance renewals and coverage"), ("beneficiaries", "Check beneficiaries on retirement and insurance accounts"),
                             ("credit_reports", "Pull credit reports"), ("subscriptions", "Audit subscriptions (the Recurring tab)"),
                             ("goals", "Review goals and set next year's targets"), ("tax_outcome", "Record last year's tax outcome"),
                             ("yearly_bills", "Confirm the yearly bills list")]


def seed_reference_tables(conn: psycopg.Connection, seed_dir: Path = HERE) -> None:
    """First boot: load the mapping, CPI, goals, rules, events, accounts, balances and past reviews, only into empty tables.
    Each file is taken from seed_dir when present there, else from the generic files shipped next to this module."""
    _given = Path(seed_dir)

    class _Dir:
        def __truediv__(self, name):
            p = _given / name
            return p if p.exists() else HERE / name
    seed_dir = _Dir()
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT count(*) FROM item_mapping")
        if cur.fetchone()[0] == 0 and (seed_dir / "item_mapping.csv").exists():
            with open(seed_dir / "item_mapping.csv") as f:
                seed = {}
                for r in csv.DictReader(f):   # first row of an item wins, as before
                    seed.setdefault(norm(r["Item"]), {"item": norm(r["Item"]), "canonical_item": norm(r["CanonicalItem"]), "category": norm(r["Category"]),
                                                      "flow": r["Flow"], "note": r.get("Note") or "",
                                                      **({"debt_type": (r["DebtType"] or "").strip().lower() or None} if "DebtType" in r else {}),
                                                      **({"fund": mapping_store.fund_value(r["Fund"])} if "Fund" in r else {})})
            rows, notes = mapping_store.settle_legacy(list(seed.values()))   # a 0.4 settings.zip still seeds (#133)
            try:
                mapping_store.write_rows(conn, rows, replace=True)
            except mapping_store.MappingError as e:
                raise mapping_store.MappingError(f"seed {seed_dir / 'item_mapping.csv'}: {e}") from None
            cur.executemany("INSERT INTO mapping_migration_notes (note) VALUES (%s)", [(n,) for n in notes])
        cur.execute("SELECT count(*) FROM cpi")
        if cur.fetchone()[0] == 0 and (seed_dir / "cpi_u.csv").exists():
            with open(seed_dir / "cpi_u.csv") as f:
                for r in csv.DictReader(f):
                    cur.execute("INSERT INTO cpi VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (r["month"], r["cpi"], r["source"]))
        cur.execute("SELECT count(*) FROM goals")
        if cur.fetchone()[0] == 0 and (seed_dir / "goals.json").exists():
            with open(seed_dir / "goals.json") as f:
                goals_seed = json.load(f)
            for g in goals_seed:
                cur.execute("INSERT INTO goals (key,value,unit,label,note,target_amount,target_month,funded_by,funded_kind,since_month,done_at,done_month) "
                            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",   # a planned purchase's columns when set (#158)
                            (g["key"], g.get("value"), g.get("unit", ""), g["label"], g.get("note", ""), g.get("target_amount"), g.get("target_month"),
                             g.get("funded_by"), g.get("funded_kind"), g.get("since_month"), g.get("done_at"), g.get("done_month")))
        cur.execute("SELECT count(*) FROM life_events")
        if cur.fetchone()[0] == 0 and (seed_dir / "events.json").exists():
            with open(seed_dir / "events.json") as f:
                events_seed = json.load(f)
            for e in events_seed:
                kind, person, on_chart, new_normal = _seed_event_fields(e, seed_dir / "events.json")
                cur.execute("INSERT INTO life_events (month,label,kind,person,on_chart,new_normal) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (e["m"], e["label"], kind, person, on_chart, new_normal))
        cur.execute("SELECT count(*) FROM settings WHERE key='rules'")
        if cur.fetchone()[0] == 0 and (seed_dir / "rules.json").exists():
            cur.execute("INSERT INTO settings (key, value) VALUES ('rules', %s)", (_read(seed_dir / "rules.json"),))
        accounts_store.seed(conn, seed_dir / "accounts.csv", seed_dir / "balances.csv")   # #143: balances.csv is in sources.zip
        cur.execute("SELECT count(*) FROM checkins")
        if cur.fetchone()[0] == 0 and (seed_dir / "checkins.json").exists():   # the check-ins done (#164), from settings.zip
            for c in json.loads(_read(seed_dir / "checkins.json")):
                cur.execute("INSERT INTO checkins (month, mode, steps, completed_at, completed_by, reopened_at, figures) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (c["month"], c.get("mode") or "month", json.dumps(c.get("steps") or {}), c.get("completed_at"), c.get("completed_by"), c.get("reopened_at"),
                             json.dumps(c["figures"]) if c.get("figures") else None))   # the totals it was finished on (#300); older files have none
        cur.execute("SELECT count(*) FROM tax_payments")
        if cur.fetchone()[0] == 0 and (seed_dir / "tax_payments.json").exists():   # the quarters' estimated tax ticked paid (#153)
            for p in json.loads(_read(seed_dir / "tax_payments.json")):
                cur.execute("INSERT INTO tax_payments (month, deadline_m, label, expected, amount, note) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                            (p["month"], p.get("deadline_m"), p.get("label") or "", p.get("expected"), p.get("amount"), p.get("note") or ""))
        cur.execute("SELECT count(*) FROM tax_outcomes")
        if cur.fetchone()[0] == 0 and (seed_dir / "tax_outcomes.json").exists():   # the yearly withholding check (#153)
            for o in json.loads(_read(seed_dir / "tax_outcomes.json")):
                cur.execute("INSERT INTO tax_outcomes (year, amount, note) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (str(o["year"]), o["amount"], o.get("note") or ""))
        cur.execute("SELECT count(*) FROM yearly_bills")
        if cur.fetchone()[0] == 0 and (seed_dir / "yearly_bills.csv").exists():   # the household's yearly bills (#151), from settings.zip
            for r in csv.DictReader(io.StringIO(_read(seed_dir / "yearly_bills.csv"))):
                cur.execute("INSERT INTO yearly_bills (item, month, amount, every_years, funded_by, source, dismissed_from) SELECT %s,%s,%s,%s,%s,%s,%s "
                            "WHERE EXISTS (SELECT 1 FROM canonical_items WHERE name=%s) ON CONFLICT DO NOTHING",
                            (r["item"], int(r["month"]), r.get("amount") or None, int(r.get("every_years") or 1), r.get("funded_by") or None, r["source"],
                             r.get("dismissed_from") if r["source"] == "dismissed" and r.get("dismissed_from") in ("added", "confirmed") else None, r["item"]))
        if (seed_dir / "yearly_checklist.json").exists():   # the yearly checklist and its ticks (#157), only into a list still as shipped
            cur.execute("SELECT count(*) FROM yearly_checklist")
            ticked = cur.fetchone()[0]
            cur.execute("SELECT key, label FROM yearly_checklist_items ORDER BY position, key")
            if not ticked and [tuple(r) for r in cur.fetchall()] == YEARLY_CHECKLIST_DEFAULTS:
                yc = json.loads(_read(seed_dir / "yearly_checklist.json"))
                cur.execute("DELETE FROM yearly_checklist_items")
                for r in yc.get("items", []):
                    cur.execute("INSERT INTO yearly_checklist_items (key, label, position, takes_amount) VALUES (%s,%s,%s,%s) ON CONFLICT (key) DO NOTHING",
                                (r["key"], r["label"], int(r.get("position") or 0), bool(r.get("takes_amount"))))
                for t in yc.get("ticks", []):
                    cur.execute("INSERT INTO yearly_checklist (year, item, label, note, done_at, done_by) VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                                (t["year"], t["item"], t.get("label") or "", t.get("note") or "", t.get("done_at"), t.get("done_by") or ""))
        from app import appearance   # chart colours and hidden names (#132); display only, so read here and never by the build
        appearance.seed(conn, seed_dir / "appearance.json")
        cur.execute("SELECT count(*) FROM decisions")
        if cur.fetchone()[0] == 0 and (seed_dir / "decisions.json").exists():   # the decisions log and its checks (#155), from settings.zip
            for d in json.loads(_read(seed_dir / "decisions.json")):
                cur.execute("INSERT INTO decisions (made_in, text, kind, target, until, person, status, note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                            (d["made_in"], d["text"], d.get("kind") or "other", json.dumps(d["target"]) if d.get("target") else None, d.get("until"),
                             d.get("person"), d.get("status") or "open", d.get("note") or ""))
                did = cur.fetchone()[0]
                for c in d.get("checks") or []:
                    cur.execute("INSERT INTO decision_checks (decision_id, month, verdict, auto_verdict, auto_figure) VALUES (%s,%s,%s,%s,%s)",
                                (did, c["month"], c.get("verdict"), c.get("auto_verdict") or "unknown", c.get("auto_figure")))
        cur.execute("SELECT count(*) FROM reviews")
        if cur.fetchone()[0] == 0 and (seed_dir / "review.json").exists():
            with open(seed_dir / "review.json") as f:
                rows = json.load(f)
            by: dict[str, list] = {}
            for r in rows: by.setdefault(r["m"], []).append({"order": r["order"], "heading": r["heading"], "text": r["text"]})
            for m, secs in by.items():
                cur.execute("INSERT INTO reviews (month, model, sections, prompt) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING", (m, "seed", json.dumps(secs), "seeded from the original build"))
    conn.commit()


if __name__ == "__main__":
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url) as c:
        print(json.dumps(rebuild(c)["summary"]))
