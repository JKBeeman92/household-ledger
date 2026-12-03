"""Close a month, the Loaded months panel and its neighbours (UX re-check 207-80, 207-84, 207-85, 207-86): every month picker and
month column says Budget month (DS-MONTH-1), number columns are headed on the right (DS-TABLE-1), a long file list gets the
shared filter box, and an export link that leads its own list item is a phone-sized target (DS-LAYOUT-2)."""
from __future__ import annotations
from app.web_helpers import static_url
import json, os, re, shutil, subprocess

import psycopg
import pytest

from conftest import RECON_FAIL, ROOT, SAMPLE, GOLDEN, upload_files
from pipeline import import_exports

STATIC = ROOT / "app" / "web" / "static"


def heads(page: str, label: str) -> list[str]:
    """The <th> cells of the table whose region is labelled `label`."""
    i = page.index(f'aria-label="{label}"')
    return re.findall(r"<th [^>]*>.*?</th>", page[i:page.index("</thead>", i)])


@pytest.fixture
def held_sample(client, reset_db):
    """The sample household (36 files) with Venmo Pass-Through mapped expense, so the money-held table is drawn too."""
    reset_db(SAMPLE)
    assert import_exports.main([str(SAMPLE)]) == 0
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("UPDATE item_mapping SET flow='expense' WHERE item='Venmo Pass-Through'"); conn.commit()
    client.post("/rebuild")
    assert client.get("/api/build").json()["state"] == "ok"


def test_loaded_months_heads_say_budget_month_and_put_rows_on_the_right(client, held_sample):
    page = client.get("/upload").text
    h = heads(page, "Loaded months, file by file")
    assert h[0] == '<th scope="col">Budget month</th>' and '<th scope="col" class="num">Rows</th>' in h
    assert heads(page, "Months with money held for someone else")[0] == '<th scope="col">Budget month</th>'


def test_the_long_file_list_has_the_shared_filter_box(client, held_sample):
    page = client.get("/upload").text
    n = page.count('<form method="post" action="/months/')   # one Delete per month
    assert n > 4
    box = re.search(r'<p class="filterbox"><label for="loaded-filter">Filter the (\d+) files</label><input type="search" id="loaded-filter" '
                    r'data-filter-table="loaded-table"[^>]*aria-describedby="loaded-filter-count"', page)
    assert box and int(box.group(1)) > 8
    assert '<p class="muted" id="loaded-filter-count" aria-live="polite"></p>' in page and 'id="loaded-table"' in page
    assert f'<script src="{static_url("filter-table.js")}" defer></script>' in page and client.get("/static/filter-table.js").status_code == 200
    # the box sits inside the disclosure, above the table, so the list stays the last thing in its panel
    i = page.index('id="loaded-months"')
    assert page.index("<summary", i) < page.index('id="loaded-filter"') < page.index('id="loaded-table"')
    # every row names its month as its group, so the filter keeps a month's rows, and its Delete, together
    body = page[page.index("<tbody>", page.index('id="loaded-table"')):page.index("</tbody>", page.index('id="loaded-table"'))]
    rows = re.findall(r"<tr[^>]*>", body)
    assert len(rows) == int(box.group(1)) and all(re.fullmatch(r'<tr data-group="\d{4}-\d{2}">', r) for r in rows), rows[:3]


def test_a_short_file_list_has_no_filter_box(client, reset_db):
    upload_files(client, GOLDEN / "exports")   # eight files
    page = client.get("/upload").text
    assert 'id="loaded-table"' in page and 'id="loaded-filter"' not in page and "filter-table.js" not in page


def test_reconciliation_heads_say_budget_month_and_put_money_on_the_right(client, reset_db):
    reset_db(RECON_FAIL if (RECON_FAIL / "item_mapping.csv").exists() else GOLDEN)
    upload_files(client, RECON_FAIL / "exports")
    h = heads(client.get("/upload").text, "Envelope-months that do not reconcile")
    assert h[0] == '<th scope="col">Budget month</th>'
    assert '<th scope="col" class="num">Σ transactions</th>' in h and '<th scope="col" class="num">Spent</th>' in h


def test_the_balances_picker_is_named_as_the_review_picker_is(client, reset_db):
    """Both month pickers on Close a month read "Budget month", and the visible label is the accessible name (no aria-label over it)."""
    upload_files(client, GOLDEN / "exports")
    from app import db
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO accounts (name, kind) VALUES ('Checking', 'asset')"); conn.commit()
    page = client.get("/upload").text
    assert '<label>Budget month <select name="balances_month">' in page
    assert "Month-end to enter" not in page
    assert '<label for="month">Budget month</label>' in (ROOT / "app" / "web" / "templates" / "upload.html").read_text()   # the review picker, drawn once a provider is set


def test_the_batch_check_uses_the_shared_filter_script():
    page = (ROOT / "app" / "web" / "templates" / "upload_batch.html").read_text()
    assert 'data-filter-table="batch-table" data-filter-one="file" data-filter-many="files"' in page
    assert '<script src="{{ static_url(\'filter-table.js\') }}" defer></script>' in page and "tr.hidden" not in page   # no second copy of it


def test_export_links_are_phone_sized():
    css = (STATIC / "app.css").read_text()
    phone = re.search(r"@media \(max-width: 820px\) \{(.*?)\n\}\n@media", css, re.S).group(1)
    rule = next(line for line in phone.splitlines() if ".downloads li > a:first-child" in line)
    assert "display: inline-flex" in rule and "min-height: 44px" in rule


HARNESS = r"""
const fs = require('fs');
class El { constructor(attrs) { Object.assign(this, attrs); this.listeners = {}; }
  getAttribute(k) { return this.attrs[k]; } addEventListener(t, f) { this.listeners[t] = f; } }
const rows = ['Jan 2025 Transactions a.csv', 'Jan 2025 Budget b.csv', 'Feb 2025 Transactions c.csv'].map((t) => ({ textContent: t, hidden: false }));
const say = { textContent: 'x' };
const inp = new El({ value: '', dataset: { filterTable: 't', filterOne: 'file', filterMany: 'files' }, attrs: { 'aria-describedby': 'say' } });
global.document = { querySelectorAll: () => [inp], getElementById: (id) => ({ t: { tBodies: [{ rows }] }, say }[id]) };
eval(fs.readFileSync(process.argv[1], 'utf8'));
const out = [];
for (const q of ['jan', 'zzz', '']) { inp.value = q; inp.listeners.input(); out.push([rows.map((r) => r.hidden), say.textContent]); }
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_filter_hides_rows_and_says_what_it_left():
    p = subprocess.run(["node", "-e", HARNESS, str(STATIC / "filter-table.js")], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == [
        [[False, False, True], "Showing 2 of 3 files."],
        [[True, True, True], "No file matches “zzz”."],
        [[False, False, False], ""],
    ]


GROUP_HARNESS = r"""
const fs = require('fs');
class El { constructor(attrs) { Object.assign(this, attrs); this.listeners = {}; }
  getAttribute(k) { return this.attrs[k]; } addEventListener(t, f) { this.listeners[t] = f; } }
// Loaded months: a month's budget_items row comes first and is the only one with the month's Delete.
const rows = [['2025-02', 'Feb 2025 budget_items b2.csv Delete Feb 2025'], ['2025-02', 'Feb 2025 transactions t2.csv'],
              ['2025-01', 'Jan 2025 budget_items b1.csv Delete Jan 2025'], ['2025-01', 'Jan 2025 transactions t1.csv']]
  .map(([g, t]) => ({ textContent: t, hidden: false, dataset: { group: g } }));
const say = { textContent: 'x' };
const inp = new El({ value: '', dataset: { filterTable: 't', filterOne: 'file', filterMany: 'files' }, attrs: { 'aria-describedby': 'say' } });
global.document = { querySelectorAll: () => [inp], getElementById: (id) => ({ t: { tBodies: [{ rows }] }, say }[id]) };
eval(fs.readFileSync(process.argv[1], 'utf8'));
const out = [];
for (const q of ['t2.csv', 'transactions', 'zzz']) { inp.value = q; inp.listeners.input(); out.push([rows.map((r) => r.hidden), say.textContent]); }
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_filter_keeps_a_months_rows_together_so_its_delete_stays_in_view():
    """A match on a month's second row (transactions) also shows its first row, the one that carries the month's Delete."""
    p = subprocess.run(["node", "-e", GROUP_HARNESS, str(STATIC / "filter-table.js")], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == [
        [[False, False, True, True], "Showing 1 of 4 files."],
        [[False, False, False, False], "Showing 2 of 4 files."],
        [[True, True, True, True], "No file matches “zzz”."],
    ]


def test_the_unmapped_items_head_says_budget_months(client, reset_db):
    """The one concept keeps one name on the page (DS-WORD-3): the unmapped table shows a first … last range of budget months."""
    upload_files(client, GOLDEN / "exports")
    from app import db
    with db.pool.connection() as conn:
        conn.execute("DELETE FROM item_mapping WHERE item='Electric'"); conn.commit()
    client.post("/rebuild")
    h = heads(client.get("/upload").text, "Unmapped items")
    assert h[1] == '<th scope="col">Budget months</th>' and '<th scope="col">Months</th>' not in h


def test_one_balances_month_leaves_no_empty_paragraph(client, reset_db, tmp_path):
    """The Earlier months line is drawn only when there are earlier months, so no empty muted paragraph is left behind."""
    for f in (GOLDEN / "exports").glob("c0ffee-01-2025-*.csv"):
        shutil.copy(f, tmp_path / f.name)
    upload_files(client, tmp_path)   # one budget month
    from app import db
    with db.pool.connection() as conn:
        conn.execute("INSERT INTO accounts (name, kind) VALUES ('Checking', 'asset')"); conn.commit()
    page = client.get("/upload").text
    i = page.index('id="balances"')
    assert "Earlier months" not in page[i:] and not re.search(r'<p class="muted">\s*</p>', page[i:page.index("</form>", i)])
