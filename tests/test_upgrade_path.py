r"""Upgrade path (#167): a populated 0.3.0 database, started on the current code, migrates without loss and builds the same figures
as a new install given the same files.

The fixture, `tests/fixtures/upgrade_0_3_0.sql`, is a plain pg_dump of a 0.3.0 install that loaded the sample household as it was
at the v0.3.0 tag, with one change to its mapping so that #133's migration has a conflict to settle: `Date Night` is mapped to the
canonical item `Eating Out` while keeping its category `Fun`, so `Eating Out` sits under Food (its own row) and Fun (Date Night's),
one row each. It was made with 0.3.0's own code (its migrations, seed loader and import directory), from a checkout of this repo,
against a Postgres 16 server (the current requirements.txt runs 0.3.0's `app.db`, which needs only psycopg and the pipeline):

    git worktree add --detach /tmp/v030 v0.3.0
    mkdir /tmp/seed && cp /tmp/v030/examples/sample-household/*.json /tmp/v030/examples/sample-household/*.csv /tmp/seed/
    sed -i 's/^Date Night,Date Night,Fun,expense,$/Date Night,Eating Out,Fun,expense,counted with eating out/' /tmp/seed/item_mapping.csv
    createdb upgrade_0_3_0
    cd /tmp/v030 && DATABASE_URL=postgresql://ledger:ledger@localhost:5432/upgrade_0_3_0 SEED_DIR=/tmp/seed IMPORT_DIR=/tmp/seed \
        AUTH_DISABLED=true SESSION_SECRET=any-32-or-more-characters-will-do-here \
        python -c "from app import db; db.init(); db.pool.close()"
    cd - && pg_dump --no-owner --no-privileges postgresql://ledger:ledger@localhost:5432/upgrade_0_3_0 \
        | sed '/^\\\(un\)\?restrict /d' > tests/fixtures/upgrade_0_3_0.sql
    dropdb upgrade_0_3_0 && git worktree remove /tmp/v030

The start-up imports all 36 exports (18 budget months) and builds once: "816 ledger rows; all 414 envelope-months reconcile". The
sed drops the `\restrict` / `\unrestrict` lines newer pg_dump releases write, which an older psql does not know; the fixture is
ours, so the protection they give a restore of an untrusted dump is not needed.

The test restores the dump into a scratch database with psql (the server's own major, as tests/test_backup.py picks it), runs the
current migration runner on it, then rebuilds. The "fresh build" is a second scratch database given the same inputs as files, read
from the 0.3.0 database before it migrates: the exports rebuilt from its rows under their own names, and its mapping (conflict and
all), CPI, goals, events, rules and household as a seed directory, loaded by the current seed loader and import directory."""
from __future__ import annotations
import csv, json, os, subprocess, uuid
from pathlib import Path

import psycopg, pytest
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from app import db
from pipeline.run_pipeline import import_dir, rebuild, seed_reference_tables
from test_backup import pg_bin, pgenv

FIXTURE = Path(__file__).parent / "fixtures" / "upgrade_0_3_0.sql"
AT_0_3_0 = ["0001_baseline.sql", "0005_build_findings.sql", "0010_auth_sessions.sql", "0011_auth_session_groups.sql",
            "0016_review_hand_edits.sql", "0020_goal_confirmed_at.sql", "0022_source_file_history.sql", "0029_upload_results.sql",
            "0034_api_tokens.sql", "0035_webhook_deliveries.sql", "0096_source_profiles.sql", "0124_review_jobs.sql"]


@pytest.fixture
def scratch_pair():
    base = os.environ.get("DATABASE_URL")
    if not base:
        pytest.skip("DATABASE_URL not set")
    names = [f"upg_{kind}_{uuid.uuid4().hex[:8]}" for kind in ("old", "new")]
    with psycopg.connect(base, autocommit=True) as admin:
        for n in names:
            admin.execute(f'CREATE DATABASE "{n}"')
    yield [make_conninfo(base, dbname=n) for n in names]
    with psycopg.connect(base, autocommit=True) as admin:
        for n in names:
            admin.execute(f'DROP DATABASE IF EXISTS "{n}" WITH (FORCE)')


def restore(url: str) -> None:
    psql = pg_bin("psql")
    done = subprocess.run([psql, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-f", str(FIXTURE)], env=pgenv(url), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def rows(conn, sql: str, *args) -> list[dict]:
    return conn.execute(sql, args).fetchall()


def write_inputs(conn, seed: Path, exports: Path) -> None:
    """The 0.3.0 database's inputs as files: its exports under their stored names (EveryDollar's dates) and its settings as seed files."""
    seed.mkdir(); exports.mkdir()
    for f in rows(conn, "SELECT id, kind, filename FROM source_files ORDER BY id"):
        with open(exports / f["filename"], "w", newline="") as fh:
            w = csv.writer(fh)
            if f["kind"] == "transactions":
                w.writerow(["Group", "Item", "Type", "Date", "Merchant", "Account", "Amount", "Note"])
                for r in rows(conn, "SELECT grp, item, type, to_char(date, 'MM/DD/YYYY') d, merchant, account, amount, note "
                                    "FROM transactions WHERE source_file_id=%s ORDER BY row_no", f["id"]):
                    w.writerow([r["grp"], r["item"], r["type"], r["d"], r["merchant"], r["account"], f"{r['amount']:.2f}", r["note"]])
            else:
                w.writerow(["Group", "Item", "Planned", "Spent", "Remaining"])
                for r in rows(conn, "SELECT grp, item, planned, spent, remaining FROM budget_items WHERE source_file_id=%s ORDER BY id", f["id"]):
                    w.writerow([r["grp"], r["item"], f"{r['planned']:.2f}", f"{r['spent']:.2f}", f"{r['remaining']:.2f}"])
    with open(seed / "item_mapping.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "CanonicalItem", "Category", "Flow", "Note"])
        for r in rows(conn, "SELECT item, canonical_item, category, flow, note FROM item_mapping ORDER BY item"):
            w.writerow([r["item"], r["canonical_item"], r["category"], r["flow"], r["note"]])
    with open(seed / "cpi_u.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "cpi", "source"])
        for r in rows(conn, "SELECT month, cpi, source FROM cpi ORDER BY month"):
            w.writerow([r["month"], str(r["cpi"]), r["source"]])
    goals = [{"key": g["key"], "value": float(g["value"]) if g["value"] is not None else None, "unit": g["unit"], "label": g["label"], "note": g["note"]}
             for g in rows(conn, "SELECT key, value, unit, label, note FROM goals ORDER BY key")]
    (seed / "goals.json").write_text(json.dumps(goals))
    (seed / "events.json").write_text(json.dumps([{"m": e["month"], "label": e["label"]} for e in rows(conn, "SELECT month, label FROM life_events ORDER BY month, label")]))
    settings = {r["key"]: r["value"] for r in rows(conn, "SELECT key, value FROM settings")}
    (seed / "rules.json").write_text(json.dumps(settings["rules"]))
    (seed / "household.json").write_text(json.dumps(settings["household"]))


def figures(conn) -> dict:
    """What the comparison reads: the ledger's rows and total per budget month, every dataset's row count, the monthly dataset (the
    per-month income, spending, debt and net, nominal and real), and then every dataset's rows, which name the first one that differs."""
    ds = {r["name"]: r for r in rows(conn, "SELECT name, row_count, rows FROM datasets")}
    return {"ledger": rows(conn, "SELECT budget_month, count(*) n, sum(amount) total FROM ledger GROUP BY 1 ORDER BY 1"),
            "counts": {n: r["row_count"] for n, r in ds.items()}, "monthly": ds["monthly"]["rows"],
            "datasets": {n: r["rows"] for n, r in ds.items()}}


RAW = {"source_files": "id, kind, budget_month, filename, sha256, row_count, uploaded_at, uploaded_by, profile_id, content",
       "transactions": "id, source_file_id, budget_month, row_no, grp, item, type, date, merchant, account, amount, note",
       "budget_items": "id, source_file_id, budget_month, grp, item, planned, spent, remaining"}


def raw_rows(conn) -> dict[str, list[dict]]:
    """Every raw row on its 0.3.0 columns, so a migration that rewrites a note, an account or a file's hash is caught, not only one
    that changes a count or a sum."""
    return {t: rows(conn, f"SELECT {cols} FROM {t} ORDER BY id") for t, cols in RAW.items()}


def categories(conn) -> set[str]:
    return {r["c"] for r in rows(conn, "SELECT DISTINCT r->>'category' c FROM datasets, jsonb_array_elements(rows) r WHERE name = 'cat_month'")}


def test_populated_0_3_0_database_upgrades_to_the_current_code(scratch_pair, tmp_path):
    old, new = scratch_pair
    restore(old)
    with psycopg.connect(old, row_factory=dict_row) as conn:
        assert [r["filename"] for r in rows(conn, "SELECT filename FROM schema_migrations ORDER BY filename")] == AT_0_3_0
        raw_before = raw_rows(conn)
        refs_before = {"mapping": rows(conn, "SELECT item, canonical_item, category, flow, note FROM item_mapping ORDER BY item"),
                       "cpi": rows(conn, "SELECT month, cpi, source FROM cpi ORDER BY month"),
                       "goals": rows(conn, "SELECT key, value, unit, label, note FROM goals ORDER BY key"),
                       "events": rows(conn, "SELECT month, label FROM life_events ORDER BY month, label"),
                       "settings": rows(conn, "SELECT key, value FROM settings ORDER BY key")}
        assert len(raw_before["source_files"]) == 36 and len(refs_before["events"]) > 0 and len(refs_before["goals"]) > 0
        assert "Fun" in categories(conn)   # 0.3.0's own build drew Date Night under Fun
        write_inputs(conn, tmp_path / "seed", tmp_path / "exports")

    # every migration file applies, in order, and is recorded: whatever the directory holds, not a list kept here
    every = [p.name for p in sorted(db.MIGRATIONS.glob("*.sql"))]
    assert db.migrate(old) == [f for f in every if f not in AT_0_3_0]
    with psycopg.connect(old, row_factory=dict_row) as conn:
        assert [r["filename"] for r in rows(conn, "SELECT filename FROM schema_migrations ORDER BY filename")] == every

        # #133: Eating Out had one row under Food and one under Fun; the tie goes alphabetically to Food, and says so
        assert rows(conn, "SELECT item, category FROM mapping_rows WHERE canonical_item = 'Eating Out' ORDER BY item") == [
            {"item": "Date Night", "category": "Food"}, {"item": "Eating Out", "category": "Food"}]
        assert [r["note"] for r in rows(conn, "SELECT note FROM mapping_migration_notes ORDER BY id")] == ["Eating Out: Food (1 row) kept; Fun (1 row) dropped"]
        assert "Fun" not in {r["name"] for r in rows(conn, "SELECT name FROM categories")}
        assert rows(conn, "SELECT count(*) n FROM canonical_items")[0]["n"] == len({r["canonical_item"] for r in refs_before["mapping"]})

        # raw and reference data survived; the columns later migrations added read as before (#109, #140, #141, #158, #159)
        assert raw_rows(conn) == raw_before
        assert rows(conn, "SELECT item, canonical_item, flow, note FROM item_mapping ORDER BY item") == \
            [{k: r[k] for k in ("item", "canonical_item", "flow", "note")} for r in refs_before["mapping"]]
        # every item keeps its category except Date Night, the one row #133 had to move
        moved = {r["item"]: r["category"] for r in refs_before["mapping"]}
        assert moved["Date Night"] == "Fun"
        moved["Date Night"] = "Food"
        assert {r["item"]: r["category"] for r in rows(conn, "SELECT item, category FROM mapping_rows")} == moved
        assert rows(conn, "SELECT month, cpi, source FROM cpi ORDER BY month") == refs_before["cpi"]
        assert rows(conn, "SELECT key, value, unit, label, note FROM goals ORDER BY key") == refs_before["goals"]
        assert rows(conn, "SELECT count(*) n FROM goals WHERE target_amount IS NOT NULL OR target_month IS NOT NULL OR done_at IS NOT NULL")[0]["n"] == 0
        assert rows(conn, "SELECT month, label FROM life_events ORDER BY month, label") == refs_before["events"]
        assert rows(conn, "SELECT count(*) n FROM life_events WHERE kind IS NOT NULL OR person IS NOT NULL OR NOT on_chart OR new_normal")[0]["n"] == 0
        assert rows(conn, "SELECT count(*) n FROM canonical_items WHERE debt_type IS NOT NULL")[0]["n"] == 0
        assert rows(conn, "SELECT key, value FROM settings WHERE key IN ('rules', 'household') ORDER BY key") == \
            [r for r in refs_before["settings"] if r["key"] in ("rules", "household")]
        assert rows(conn, "SELECT count(*) n FROM yearly_checklist_items")[0]["n"] == 7   # 0157 seeds its list into an upgraded install too

        res = rebuild(conn)
        assert res["ok"] and res["reconciliation"]["clean"], res["reconciliation"]["problems"][:5]
        upgraded = figures(conn)
        assert "Fun" not in categories(conn) and "Food" in categories(conn)   # Date Night is drawn under Food from now on

    # a new install given the same files
    db.migrate(new)
    with psycopg.connect(new, row_factory=dict_row) as conn:
        seed_reference_tables(conn, tmp_path / "seed")
        db.seed_household(conn, tmp_path / "seed")
        conn.commit()
        assert [r["note"] for r in rows(conn, "SELECT note FROM mapping_migration_notes ORDER BY id")] == ["Eating Out: Food (1 row) kept; Fun (1 row) dropped"]
        out = import_dir(conn, tmp_path / "exports")
        assert out["loaded"] == 36 and not out["failed"], out
        assert rows(conn, "SELECT ok FROM build_log ORDER BY id DESC LIMIT 1") == [{"ok": True}]
        fresh = figures(conn)

    assert len(upgraded["monthly"]) == 18
    assert upgraded["counts"] == fresh["counts"]
    assert upgraded["ledger"] == fresh["ledger"]
    assert upgraded["monthly"] == fresh["monthly"]
    assert [n for n in sorted(upgraded["datasets"]) if upgraded["datasets"][n] != fresh["datasets"][n]] == []
