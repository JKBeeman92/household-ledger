"""The item mapping in the database (issue #133): every write goes through here.

The mapping is three tables: `categories(name)`, `canonical_items(name, category)` and `item_mapping(item, canonical_item, flow, note)`;
the view `mapping_rows` joins them back into the five columns every reader, the CSV and the pipeline use (Item, CanonicalItem,
Category, Flow, Note). A canonical item has one category, so the category of a row follows from its canonical item.

`write_rows` keeps the three tables consistent: it creates categories and canonical items as needed, refuses rows that would put one
canonical item in two categories, and afterwards removes canonical items and categories no row uses any more (`prune`), so the
tables hold exactly what the five-column CSV can say and a settings.zip round trip is exact.

Not a standalone script: DB code for the app and pipeline/run_pipeline.py (the scripts beside it read item_mapping.csv only)."""
from __future__ import annotations
import psycopg
from psycopg.rows import dict_row, tuple_row

DEBT_TYPES = ("mortgage", "student", "auto", "card", "medical", "personal", "other")   # db/migrations/0141_debt_type.sql (#141)
UNMAPPED = "UNMAPPED"   # a build finding (an item with no row), never a category anyone chose: refused as a category


class MappingError(ValueError):
    """A set of rows the mapping cannot take; the message names each problem (and its CSV line when there is one)."""


def rows(conn: psycopg.Connection, order: str = "category, canonical_item, item") -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT item, canonical_item, category, flow, note, debt_type, fund FROM mapping_rows ORDER BY {order}")
        return cur.fetchall()


def debt_types_of(conn: psycopg.Connection) -> dict[str, str | None]:
    """{canonical item: its debt type, or None}."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT name, debt_type FROM canonical_items")
        return {r["name"]: r["debt_type"] for r in cur.fetchall()}


def debt_type_problems(new: list[dict], current: dict[str, str | None] | None = None, lines: list[int] | None = None) -> list[str]:
    """Rows that carry a debt_type (the CSV's optional DebtType column; absent means "leave it"): it must be one of DEBT_TYPES or
    empty, one canonical item has one type, and (append mode, `current` given) an existing canonical item keeps the type it has."""
    seen: dict[str, tuple[str | None, int | None]] = {}
    out = []
    for i, r in enumerate(new):
        if "debt_type" not in r:
            continue
        where = f"line {lines[i]}: " if lines else ""
        t, canon = r["debt_type"] or None, r["canonical_item"]
        if t and t not in DEBT_TYPES:
            out.append(f"{where}DebtType {t!r} is not one of {', '.join(DEBT_TYPES)} (or empty)"); continue
        if canon in seen and seen[canon][0] != t:
            out.append(f"{where}{canon} is given DebtType {t or '(empty)'}, but {'line ' + str(seen[canon][1]) if seen[canon][1] else 'another row'} gives it {seen[canon][0] or '(empty)'}")
        elif current and canon in current and t and current[canon] and current[canon] != t:
            out.append(f"{where}{canon} has debt type {current[canon]}, not {t}: change it on Settings → Item mapping → Canonical items")
        seen.setdefault(canon, (t, lines[i] if lines else None))
    return out


FUND_WORDS = {"yes": True, "y": True, "true": True, "1": True, "fund": True, "": False, "no": False, "n": False, "false": False, "0": False}


def fund_value(raw) -> bool:
    """The CSV's Fund column (#318): yes or empty. Raises MappingError on anything else."""
    v = (raw or "").strip().lower() if not isinstance(raw, bool) else ("yes" if raw else "")
    if v not in FUND_WORDS:
        raise MappingError(f"Fund {raw!r} is not yes or empty")
    return FUND_WORDS[v]


def funds_of(conn: psycopg.Connection) -> set[str]:
    """The canonical items marked as sinking funds (#318)."""
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT name FROM canonical_items WHERE fund")
        return {r[0] for r in cur.fetchall()}


def fund_problems(new: list[dict], lines: list[int] | None = None) -> list[str]:
    """Rows that carry a fund mark (the CSV's optional Fund column; absent means "leave it"): one canonical item, one mark."""
    seen: dict[str, tuple[bool, int | None]] = {}
    out = []
    for i, r in enumerate(new):
        if "fund" not in r:
            continue
        where = f"line {lines[i]}: " if lines else ""
        canon, f = r["canonical_item"], bool(r["fund"])
        if canon in seen and seen[canon][0] != f:
            out.append(f"{where}{canon} is given Fund {'yes' if f else '(empty)'}, but {'line ' + str(seen[canon][1]) if seen[canon][1] else 'another row'} gives it {'yes' if seen[canon][0] else '(empty)'}")
        seen.setdefault(canon, (f, lines[i] if lines else None))
    return out


def set_fund(conn: psycopg.Connection, name: str, fund: bool) -> None:
    if conn.execute("UPDATE canonical_items SET fund=%s WHERE name=%s", (bool(fund), name)).rowcount == 0:
        raise MappingError(f"there is no canonical item {name}")


def set_debt_type(conn: psycopg.Connection, name: str, debt_type: str | None) -> None:
    debt_type = (debt_type or "").strip().lower() or None
    if debt_type and debt_type not in DEBT_TYPES:
        raise MappingError(f"debt type must be one of {', '.join(DEBT_TYPES)}, or empty")
    if conn.execute("UPDATE canonical_items SET debt_type=%s WHERE name=%s", (debt_type, name)).rowcount == 0:
        raise MappingError(f"there is no canonical item {name}")


def categories_of(conn: psycopg.Connection) -> dict[str, str]:
    """{canonical item: its category}."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT name, category FROM canonical_items")
        return {r["name"]: r["category"] for r in cur.fetchall()}


def _rows(n: int) -> str:
    return f"{n} row{'' if n == 1 else 's'}"


def settle_legacy(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """A mapping in the 0.4 shape (any canonical item in any category) made fit for this one, by the rules migration 0133 applies:
    a row whose category is blank or UNMAPPED (any case) leaves; a blank canonical item takes the item's name; a canonical item in
    several categories keeps the one most of its rows use (ties: alphabetical). Returns the rows and a note per change, as the
    migration words them. For seeds: a settings.zip or seed directory written by 0.4 still starts a new install."""
    notes, kept = [], []
    for r in rows:
        cat = (r.get("category") or "").strip()
        if not cat or cat.upper() == UNMAPPED:
            notes.append(f"{r['item']}: its category was {'blank' if not cat else 'the placeholder ' + cat}, so it left Item mapping; "
                         "it is listed as unmapped until you map it")
            continue
        if not (r.get("canonical_item") or "").strip():
            notes.append(f"{r['item']}: its canonical item was blank, so it is now {r['item']}")
            r = {**r, "canonical_item": r["item"]}
        kept.append({**r, "category": cat})
    votes: dict[str, dict[str, int]] = {}
    for r in kept:
        v = votes.setdefault(r["canonical_item"], {}); v[r["category"]] = v.get(r["category"], 0) + 1
    winner = {}
    for canon, v in sorted(votes.items()):
        order = sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))
        winner[canon] = order[0][0]
        if len(order) > 1:
            notes.append(f"{canon}: {order[0][0]} ({_rows(order[0][1])}) kept; " + ", ".join(f"{c} ({_rows(n)})" for c, n in order[1:]) + " dropped")
    return [{**r, "category": winner[r["canonical_item"]]} for r in kept], notes


def conflicts(new: list[dict], current: dict[str, str] | None = None, lines: list[int] | None = None) -> list[str]:
    """Problems with giving these rows' canonical items their categories: one canonical item with two categories among the rows, a row
    whose category differs from the canonical item's category in `current` (when given), or the reserved UNMAPPED. A row with an empty
    category takes its canonical item's category from `current` and is a problem only when there is none."""
    seen: dict[str, tuple[str, int | None]] = {}
    out = []
    for i, r in enumerate(new):
        where = f"line {lines[i]}: " if lines else ""
        canon, cat = r["canonical_item"], r.get("category") or ""
        if cat.upper() == UNMAPPED:
            out.append(f"{where}{UNMAPPED} is not a category (an item with no row is listed as unmapped): choose a real one for {r['item']}")
            continue
        if not cat:
            if not current or canon not in current:
                out.append(f"{where}{canon} is a new canonical item, so it needs a category")
            continue
        if canon in seen and seen[canon][0] != cat:
            first = f"line {seen[canon][1]}" if seen[canon][1] else "another row"
            out.append(f"{where}{canon} is given category {cat}, but {first} gives it {seen[canon][0]}: a canonical item has one category")
        elif current and canon in current and current[canon] != cat:
            out.append(f"{where}{canon} is in {current[canon]}, not {cat}: leave its category as {current[canon]}, or move {canon} to {cat} "
                       "on Settings → Item mapping → Canonical items")
        seen.setdefault(canon, (cat, lines[i] if lines else None))
    return out


def write_rows(conn: psycopg.Connection, new: list[dict], *, replace: bool = False, lines: list[int] | None = None) -> None:
    """Upsert mapping rows ({item, canonical_item, category, flow, note}). With replace=True the rows are the whole mapping (the bulk CSV):
    items not among them are deleted and a canonical item takes the category the rows give it, which may move it. Otherwise an existing
    canonical item keeps its category and a row naming another one is refused (moving is the Canonical items panel's job).
    Raises MappingError, before writing anything, on any problem."""
    current = categories_of(conn)
    problems = conflicts(new, None if replace else current, lines) + debt_type_problems(new, None if replace else debt_types_of(conn), lines) \
        + fund_problems(new, lines)
    if replace:   # the CSV is the whole mapping: blank categories are not filled from what it replaces
        problems = [p for p in problems if "needs a category" not in p] + \
                   [(f"line {lines[i]}: " if lines else "") + f"category required on: {r['item']}" for i, r in enumerate(new) if not r.get("category")]
    if problems:
        raise MappingError(f"{len(problems)} problem{'s' * (len(problems) != 1)}: " + "; ".join(problems[:8])
                           + (f"; and {len(problems) - 8} more" if len(problems) > 8 else ""))
    want = {}
    for r in new:
        want.setdefault(r["canonical_item"], r.get("category") or current[r["canonical_item"]])
    with conn.cursor(row_factory=tuple_row) as cur:
        cur.executemany("INSERT INTO categories (name) VALUES (%s) ON CONFLICT DO NOTHING", [(c,) for c in sorted(set(want.values()))])
        if replace:   # the CSV says each canonical item's category: it may move one
            cur.executemany("INSERT INTO canonical_items (name, category) VALUES (%s, %s) ON CONFLICT (name) DO UPDATE SET category = EXCLUDED.category",
                            sorted(want.items()))
        else:   # never move one: another writer may have added it since categories_of() above, so check what is stored now
            cur.executemany("INSERT INTO canonical_items (name, category) VALUES (%s, %s) ON CONFLICT (name) DO NOTHING", sorted(want.items()))
            cur.execute("SELECT name, category FROM canonical_items WHERE name = ANY(%s) FOR UPDATE", (sorted(want),))
            moved = [f"{n} is in {c}, not {want[n]}" for n, c in cur.fetchall() if c != want[n]]
            if moved:
                raise MappingError(f"{len(moved)} problem{'s' * (len(moved) != 1)}: " + "; ".join(moved[:8]))
        cur.executemany("INSERT INTO item_mapping (item, canonical_item, flow, note) VALUES (%s, %s, %s, %s) ON CONFLICT (item) DO UPDATE SET "
                        "canonical_item = EXCLUDED.canonical_item, flow = EXCLUDED.flow, note = EXCLUDED.note, updated_at = now()",
                        [(r["item"], r["canonical_item"], r["flow"], r.get("note") or "") for r in new])
        typed = {r["canonical_item"]: (r["debt_type"] or None) for r in new if "debt_type" in r}
        if typed:   # rows that carry a DebtType set it; without the column a canonical item keeps the type it has (#141)
            cur.executemany("UPDATE canonical_items SET debt_type=%s WHERE name=%s AND debt_type IS DISTINCT FROM %s",
                            [(t, n, t) for n, t in sorted(typed.items()) if replace or t])
        marked = {r["canonical_item"]: bool(r["fund"]) for r in new if "fund" in r}
        if marked:   # rows that carry a Fund mark set it; without the column a canonical item keeps its mark (#318). Appending only ever marks
            cur.executemany("UPDATE canonical_items SET fund=%s WHERE name=%s AND fund IS DISTINCT FROM %s",
                            [(f, n, f) for n, f in sorted(marked.items()) if replace or f])
        if replace:
            cur.execute("DELETE FROM item_mapping WHERE item <> ALL(%s)", ([r["item"] for r in new],))
    prune(conn)


def delete_items(conn: psycopg.Connection, items: list[str]) -> int:
    n = conn.execute("DELETE FROM item_mapping WHERE item = ANY(%s)", (items,)).rowcount
    prune(conn)
    return n


def clear(conn: psycopg.Connection) -> None:
    conn.execute("DELETE FROM item_mapping"); prune(conn)


def prune(conn: psycopg.Connection) -> None:
    """Canonical items no row uses, then categories no canonical item uses, leave: the tables say what the mapping says."""
    conn.execute("DELETE FROM canonical_items c WHERE NOT EXISTS (SELECT 1 FROM item_mapping m WHERE m.canonical_item = c.name)")
    conn.execute("DELETE FROM categories g WHERE NOT EXISTS (SELECT 1 FROM canonical_items c WHERE c.category = g.name)")
