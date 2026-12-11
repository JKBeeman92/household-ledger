"""Source profiles: read a budget tool's own two CSVs (transactions, budget) through a column mapping (issue #96).

The pipeline reads its own **internal format** (issue #161; file names and dates in pipeline/filenames.py):
  YYYY-MM-transactions.csv  Group, Item, Type, Date (YYYY-MM-DD), Merchant, Account, Amount (income +, spending -), Note
  YYYY-MM-budget.csv        Group, Item, Planned (>= 0), Spent (income +, spending -), Remaining
EveryDollar's exports are that shape already, with MM/DD/YYYY dates and their own file names: EveryDollar is the built-in profile
(BUILTIN), read without a mapping step. A profile turns another tool's files into rows of that shape, so everything downstream (the database tables, the four pipeline
scripts, the goldens) is unchanged. The original bytes are kept as uploaded; a corrected profile is re-applied to them.

A profile is plain JSON, so it can be exported and imported:
  {"name": "Bree Bank",
   "transactions": {"headers": [...], "columns": {"date": "Posted", "amount": null, "debit": "Debit", "credit": "Credit",
                    "group": "Category", "item": "Subcategory", "merchant": "Description", "account": null, "note": "Memo",
                    "type": null},
                    "date_format": "YYYY-MM-DD", "decimal": ".", "thousands": ",",
                    "amount_mode": "signed" | "split" | "type", "expense_sign": "negative" | "positive",
                    "income_values": ["income"], "income_groups": ["Wages"]},
   "budget": {"headers": [...], "columns": {"group": ..., "item": ..., "planned": ..., "spent": ...},
              "decimal": ".", "thousands": ",", "spent_sign": "negative" | "positive", "income_groups": ["Wages"]},
   "month_from": {"filename": "(?P<yyyy>\\d{4})-(?P<mm>\\d{2})"} | {"column": "date", "rule": "mode"}}   (optional, #165)

month_from says where a back catalogue's budget months come from when many months arrive at once (a zip, the import directory,
`python -m pipeline.import_exports --profile`): plan_batch below. The budget month stays the rule; this only finds it.

Standalone: `python -m pipeline.sources normalize --profile p.json --month 2026-03 --transactions t.csv --budget b.csv --out DIR`
writes the pair as internal-format files (YYYY-MM-transactions.csv, YYYY-MM-budget.csv), which the pipeline scripts read.
"""
from __future__ import annotations
import argparse, collections, csv, hashlib, io, json, os, re, sys, unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import filenames

KINDS = ("transactions", "budget_items")
TXN_FIELDS = ("date", "amount", "debit", "credit", "type", "merchant", "account", "note", "group", "item")
BUDGET_FIELDS = ("group", "item", "planned", "spent")
REQUIRED = {"transactions": ("date", "group", "item"), "budget_items": ("group", "item", "planned", "spent")}
DATE_FORMATS = ("MM/DD/YYYY", "DD/MM/YYYY", "YYYY-MM-DD", "DD.MM.YYYY", "YYYY/MM/DD", "DD-MM-YYYY", "MM-DD-YYYY")
ED_TXN = ["Group", "Item", "Type", "Date", "Merchant", "Account", "Amount", "Note"]   # the internal format's columns (EveryDollar's too)
ED_BUDGET = ["Group", "Item", "Planned", "Spent", "Remaining"]
# EveryDollar, the first built-in profile: its exports are the internal format with MM/DD/YYYY dates and their own file names, so
# uploads named like them need no mapping step. Shown, read-only and exportable, on Sources, linked from Settings (#161).
BUILTIN = {"name": "EveryDollar (built in)",
           "transactions": {"headers": ED_TXN, "columns": {"date": "Date", "amount": "Amount", "debit": None, "credit": None, "type": "Type",
                                                           "merchant": "Merchant", "account": "Account", "note": "Note", "group": "Group", "item": "Item"},
                            "date_format": "MM/DD/YYYY", "decimal": ".", "thousands": ",", "amount_mode": "signed", "expense_sign": "negative",
                            "income_values": ["income"], "income_groups": ["Income"]},   # format value, not a role: EveryDollar's own group
           "budget": {"headers": ED_BUDGET, "columns": {"group": "Group", "item": "Item", "planned": "Planned", "spent": "Spent"},
                      "decimal": ".", "thousands": ",", "spent_sign": "negative", "income_groups": ["Income"]}}   # format value, not a role

# header names that propose each field, best first; matching ignores case, spaces, underscores and punctuation
SYNONYMS = {
    "date": ["date", "transaction date", "posted", "posting date", "posted date", "booking date", "value date", "day"],
    "amount": ["amount", "amt", "value", "sum", "transaction amount"],
    "debit": ["debit", "withdrawal", "withdrawals", "outflow", "money out", "paid out", "spent"],
    "credit": ["credit", "deposit", "deposits", "inflow", "money in", "paid in", "received"],
    "type": ["type", "transaction type", "kind", "direction"],
    "merchant": ["merchant", "payee", "description", "name", "counterparty", "vendor", "details"],
    "account": ["account", "account name", "card"],
    "note": ["note", "notes", "memo", "comment", "comments", "reference"],
    "group": ["group", "category group", "master category", "budget group", "category"],
    "item": ["item", "subcategory", "sub category", "envelope", "budget item", "category", "line"],
    "planned": ["planned", "budgeted", "budget", "assigned", "allocated", "plan"],
}
BUDGET_SYNONYMS = dict(SYNONYMS, spent=["spent", "actual", "activity", "actual spent", "outflows", "used"])


class ProfileError(ValueError):
    """A profile that cannot be used. `fields` maps the field at fault ("transactions.date", "budget.spent", "transactions.date_format",
    "name") to a short message, so the Set up a source profile page can put it under that field (DS-FORM-1)."""
    def __init__(self, msg: str, fields: dict | None = None):
        super().__init__(msg)
        self.fields = dict(fields or {})


def _key(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (h or "").lower()).strip()


# ---------------------------------------------------------------- reading files
def read_csv(data: bytes) -> tuple[list[str], list[dict]]:
    """Header and rows of a CSV in UTF-8 (with or without BOM) or Windows-1252; the delimiter is sniffed (comma, semicolon, tab)."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rd = csv.reader(io.StringIO(text), dialect)
    rows = [r for r in rd if any(c.strip() for c in r)]
    if not rows:
        raise ProfileError("the file is empty")
    header = [h.strip() for h in rows[0]]
    if len(set(header)) != len(header):
        raise ProfileError("the header row repeats a column name")
    return header, [dict(zip(header, (c.strip() for c in r))) for r in rows[1:]]


def headers_of(data: bytes) -> list[str]:
    return read_csv(data)[0]


# ---------------------------------------------------------------- proposing a mapping
def guess_columns(headers: list[str], kind: str) -> dict:
    """Propose a column for each field from the header names; each header is used at most once. None where nothing fits."""
    syn = SYNONYMS if kind == "transactions" else BUDGET_SYNONYMS
    fields = TXN_FIELDS if kind == "transactions" else BUDGET_FIELDS
    by_key = {_key(h): h for h in headers}
    taken: set[str] = set()
    out: dict[str, str | None] = {}
    for f in fields:
        out[f] = None
        for name in syn[f]:
            h = by_key.get(name)
            if h and h not in taken:
                out[f] = h; taken.add(h); break
    if kind == "transactions" and out["amount"]:   # one signed amount column wins over a stray "spent"/"deposit" guess
        for f in ("debit", "credit"):
            if out[f]: taken.discard(out[f]); out[f] = None
    return out


def _guess_date_format(values: list[str]) -> str:
    vals = [v for v in values if v][:200]
    if vals and all(re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", v) for v in vals): return "YYYY-MM-DD"
    if vals and all(re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", v) for v in vals): return "YYYY/MM/DD"
    if vals and all(re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", v) for v in vals): return "DD.MM.YYYY"
    for sep in "/-":
        pat = rf"(\d{{1,2}}){re.escape(sep)}(\d{{1,2}}){re.escape(sep)}\d{{4}}"
        if vals and all(re.fullmatch(pat, v) for v in vals):
            firsts = [int(re.fullmatch(pat, v).group(1)) for v in vals]
            seconds = [int(re.fullmatch(pat, v).group(2)) for v in vals]
            day_first = max(firsts) > 12 and max(seconds) <= 12
            return ("DD" + sep + "MM" + sep + "YYYY") if day_first else ("MM" + sep + "DD" + sep + "YYYY")
    return "MM/DD/YYYY"


def _guess_separators(values: list[str]) -> tuple[str, str]:
    vals = [v for v in values if v]
    if any(re.search(r"\d,\d{2}$", v) for v in vals) and not any(re.search(r"\d\.\d{2}$", v) for v in vals):
        return ",", "."
    return ".", ","


DEFAULT_INCOME_GROUPS = ["Income"]   # role default: build_ledger.RULES["income_groups"]; the app passes the household's rule


def propose(kind: str, data: bytes, income_groups: list[str] | None = None) -> dict:
    """A starting profile section for one file, from its headers and values; the user confirms or corrects it. income_groups is the
    income_groups rule (default DEFAULT_INCOME_GROUPS): the budget groups that hold income."""
    groups = list(income_groups) if income_groups is not None else DEFAULT_INCOME_GROUPS
    header, rows = read_csv(data)
    cols = guess_columns(header, kind)
    col = lambda f: [r.get(cols[f], "") for r in rows] if cols.get(f) else []
    if kind == "transactions":
        money = col("amount") or col("debit") + col("credit")
        dec, th = _guess_separators(money)
        mode = "signed" if cols["amount"] else "split"
        amounts = [a for v in col("amount") if v and (a := _maybe_money(v, dec, th)) is not None]
        if mode == "signed" and amounts and all(a >= 0 for a in amounts) and cols["type"]:
            mode = "type"
        return {"headers": header, "columns": cols, "date_format": _guess_date_format(col("date")), "decimal": dec, "thousands": th,
                "amount_mode": mode, "expense_sign": "negative" if any(a < 0 for a in amounts) or mode != "signed" else "positive",
                "income_values": ["income", "credit", "deposit"], "income_groups": groups}
    dec, th = _guess_separators(col("planned") + col("spent"))
    # how spending is signed: by the majority of the non-income rows (one refund or balancing entry must not decide it)
    signs = [_maybe_money(r.get(cols["spent"], ""), dec, th) or 0 for r in rows if cols.get("spent") and cols.get("group")
             and r.get(cols["group"], "").strip().lower() not in {g.lower() for g in groups} and r.get(cols["spent"], "").strip()]
    neg, pos = sum(1 for v in signs if v < 0), sum(1 for v in signs if v > 0)
    return {"headers": header, "columns": cols, "decimal": dec, "thousands": th,
            "spent_sign": "negative" if neg > pos else "positive", "income_groups": groups}


def which_kind(header: list[str], profile: dict) -> str | None:
    """The kind of file this header belongs to under the profile (the same set of column names), or None."""
    hs = set(header)
    for kind, sec in (("transactions", profile.get("transactions")), ("budget_items", profile.get("budget"))):
        if sec and set(sec.get("headers") or []) == hs:
            return kind
    return None


def match_profile(header: list[str], profiles: list[dict]) -> tuple[dict, str] | None:
    """The first saved profile that recognises this header, with the kind it recognises it as."""
    for p in profiles:
        k = which_kind(header, p)
        if k:
            return p, k
    return None


# ---------------------------------------------------------------- applying a profile
_MINUS = str.maketrans({"\u2212": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-"})   # a typographic minus or dash is a minus
_SPACES = str.maketrans("", "", " \u00a0\u2009\u202f")   # spaces, also the no-break and thin ones some locales group thousands with


def parse_money(v: str, decimal: str = ".", thousands: str = ",") -> Decimal:
    """An amount as the profile writes it: its decimal and thousands separators, a sign, parentheses for a negative and currency
    symbols. Anything else (letters such as CR or DR, unknown marks) is refused, never dropped: a dropped minus flips a sign (#300)."""
    s = (v or "").strip().translate(_MINUS).translate(_SPACES)
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    s = "".join(c for c in s if unicodedata.category(c) != "Sc")   # currency symbols: $ £ € ¥ ...
    if re.search(r"[^\d\-+" + re.escape(decimal) + re.escape(thousands) + "]", s):
        raise ProfileError(f"{v!r} is not an amount: only digits, a sign, the profile's separators and a currency symbol are read")
    if thousands:
        s = s.replace(thousands, "")
    if decimal != ".":
        s = s.replace(decimal, ".")
    if s in ("", "-", "+"):
        return Decimal(0)
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ProfileError(f"{v!r} is not an amount")
    return -d if neg else d


def _maybe_money(v: str, decimal: str, thousands: str) -> Decimal | None:
    """parse_money for a guess (propose): an amount it cannot read is left out of the guess; apply() refuses it, naming the row."""
    try:
        return parse_money(v, decimal, thousands)
    except ProfileError:
        return None


def parse_date(v: str, fmt: str) -> str:
    """The date in the internal format's YYYY-MM-DD."""
    if fmt not in DATE_FORMATS:
        raise ProfileError(f"unknown date format {fmt!r}; use one of {', '.join(DATE_FORMATS)}")
    py = fmt.replace("YYYY", "%Y").replace("MM", "%m").replace("DD", "%d")
    try:
        return datetime.strptime((v or "").strip(), py).strftime("%Y-%m-%d")
    except ValueError:
        raise ProfileError(f"{v!r} is not a date in {fmt}")


def _money(d: Decimal) -> str:
    return f"{d.quantize(Decimal('0.01')):.2f}"


def _sec(kind: str) -> str:
    return "transactions" if kind == "transactions" else "budget"


# The column names as Set up a source profile labels them, so an error names the field the person sees (DS-WORD-4)
TXN_LABELS = {"date": "Date", "amount": "Amount (one signed column)", "debit": "Debit / money out", "credit": "Credit / money in",
              "type": "Type (income or expense)", "merchant": "Merchant / payee", "account": "Account", "note": "Note / memo",
              "group": "Group (budget category)", "item": "Item (budget line)"}
BUDGET_LABELS = {"group": "Group (budget category)", "item": "Item (budget line)", "planned": "Planned", "spent": "Spent / actual"}


def _and(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _section_problems(kind: str, sec) -> list[tuple[str, dict]]:
    """Every problem with one section, each as (sentence, {field: message}), so the page can mark all of them at once (DS-FORM-1)."""
    whose = "transactions file" if kind == "transactions" else "budget file"
    if not isinstance(sec, dict):
        return [(f"the profile has no {'transactions' if kind == 'transactions' else 'budget'} section", {})]
    labels = TXN_LABELS if kind == "transactions" else BUDGET_LABELS
    cols = sec.get("columns") or {}
    out = []
    missing = [f for f in REQUIRED[kind] if not cols.get(f)]
    if missing:
        out.append((f"choose the {_and([labels[f] for f in missing])} column{'s' if len(missing) > 1 else ''} of the {whose}",
                    {f"{_sec(kind)}.{f}": "Choose a column." for f in missing}))
    if kind == "transactions":
        mode = sec.get("amount_mode", "signed")
        if mode not in ("signed", "split", "type"):
            out.append(("the amount mode of the transactions file must be signed, split or type", {}))
        if mode in ("signed", "type") and not cols.get("amount"):
            out.append((f"choose the {labels['amount']} column of the {whose}", {"transactions.amount": "Choose the amount column."}))
        if mode == "split" and not (cols.get("debit") or cols.get("credit")):
            both = "Choose a debit column, a credit column or both."
            out.append((f"choose a {labels['debit']} or {labels['credit']} column (or both) of the {whose}",
                        {"transactions.debit": both, "transactions.credit": both}))
        if mode == "type" and not cols.get("type"):
            out.append((f"choose the {labels['type']} column of the {whose}, which says whether a row is income",
                        {"transactions.type": "Choose the column that says whether a row is income."}))
        if sec.get("date_format", "MM/DD/YYYY") not in DATE_FORMATS:
            out.append((f"choose one of the listed date formats ({', '.join(DATE_FORMATS)})",
                        {"transactions.date_format": "Choose one of the listed formats."}))
    return out


def _raise(problems: list[tuple[str, dict]]) -> None:
    if problems:
        fields = {}
        for _, f in problems:
            fields.update(f)
        msg = "; ".join(m for m, _ in problems)
        raise ProfileError(msg, fields)


def validate_section(kind: str, sec: dict | None) -> None:
    _raise(_section_problems(kind, sec))


def validate_month_from(mf) -> None:
    """month_from (#165): {"filename": regex with (?P<yyyy>) and (?P<mm>)}, {"column": "date", "rule": "mode"}, or both (the name
    first, the dates when the name carries no month)."""
    if mf is None:
        return
    if not isinstance(mf, dict) or not mf or set(mf) - {"filename", "column", "rule"}:
        raise ProfileError('month_from must be {"filename": "<pattern>"} or {"column": "date", "rule": "mode"}')
    if "filename" in mf:
        try:
            rx = re.compile(str(mf["filename"]))
        except re.error as e:
            raise ProfileError(f"month_from: the filename pattern is not a regular expression ({e})") from None
        if not {"yyyy", "mm"} <= set(rx.groupindex):
            raise ProfileError("month_from: the filename pattern needs the groups (?P<yyyy>…) and (?P<mm>…)")
    if ("column" in mf or "rule" in mf) and (mf.get("column") != "date" or mf.get("rule") != "mode"):
        raise ProfileError('month_from: the only date rule is {"column": "date", "rule": "mode"}, the most common month of the dates')


def validate_profile(p: dict) -> dict:
    if not isinstance(p, dict):
        raise ProfileError("a profile must be a JSON object")
    problems = [] if str(p.get("name", "")).strip() else [("give the source a name", {"name": "Give the source a name."})]
    problems += _section_problems("transactions", p.get("transactions")) + _section_problems("budget_items", p.get("budget"))
    _raise(problems)   # every problem in both sections at once, so one round trip marks every field at fault (DS-FORM-1)
    validate_month_from(p.get("month_from"))
    return p


def _row_fields(kind: str, n: int, field: str | None, value: str, sec: dict) -> dict:
    """A row error, marked where the person can fix it (DS-FORM-1, DS-WORD-4): under the column the value came from, and under the
    setting that more often causes it (the date format for a date; the decimal mark and thousands separator for an amount)."""
    if not field:
        return {}
    s = _sec(kind)
    if field == "date":
        fmt = sec.get("date_format", "MM/DD/YYYY")
        return {f"{s}.date": f"Row {n} holds {value!r}, which is not a date in {fmt}. Choose the column that holds dates.",
                f"{s}.date_format": f"Row {n}'s date {value!r} is not in {fmt}. Choose the format this file uses."}
    sep = f"Row {n}'s amount {value!r} could not be read. Set the decimal mark and thousands separator this file uses."
    return {f"{s}.{field}": f"Row {n} holds {value!r}, which is not an amount. Choose the column that holds amounts.",
            f"{s}.decimal": sep}   # once, under the first of the two settings, which the sentence names together


def apply(kind: str, data: bytes, profile: dict) -> list[dict]:
    """The file's rows in the internal (EveryDollar) shape. Raises ProfileError naming the row and column that could not be read."""
    sec = profile.get("transactions") if kind == "transactions" else profile.get("budget")
    validate_section(kind, sec)
    header, rows = read_csv(data)
    cols = sec["columns"]
    absent = [c for c in cols.values() if c and c not in header]
    if absent:
        raise ProfileError(f"columns not in the file: {', '.join(absent)}",
                           {f"{_sec(kind)}.{f}": f"“{c}” is not a column of this file." for f, c in cols.items() if c and c not in header})
    dec, th = sec.get("decimal", "."), sec.get("thousands", ",")
    get = lambda r, f: (r.get(cols[f], "") if cols.get(f) else "").strip()
    at = [None]   # the field being read, so a row error is marked under its column on the page, not only in the alert (DS-FORM-1)

    def money(r, f):
        at[0] = f
        return parse_money(get(r, f), dec, th)
    out = []
    for n, r in enumerate(rows, start=2):
        at[0] = None
        try:
            if kind == "transactions":
                mode = sec.get("amount_mode", "signed")
                if mode == "split":
                    amt = money(r, "credit").copy_abs() - money(r, "debit").copy_abs()
                elif mode == "type":
                    a = money(r, "amount").copy_abs()
                    amt = a if get(r, "type").lower() in {v.lower() for v in sec.get("income_values", [])} else -a
                else:
                    a = money(r, "amount")
                    amt = a if sec.get("expense_sign", "negative") == "negative" else -a
                if not get(r, "date") and amt == 0:
                    continue   # a blank or summary line
                # Type is EveryDollar's: the kind of budget line (income or expense), not the sign of this row
                income = (mode == "type" and get(r, "type").lower() in {v.lower() for v in sec.get("income_values", [])}) or \
                         get(r, "group").lower() in {g.lower() for g in sec.get("income_groups", DEFAULT_INCOME_GROUPS)}
                at[0] = "date"
                day = parse_date(get(r, "date"), sec.get("date_format", "MM/DD/YYYY"))
                out.append({"Group": get(r, "group"), "Item": get(r, "item"), "Type": "Income" if income else "Expense",   # format value, not a role
                            "Date": day, "Merchant": get(r, "merchant"),
                            "Account": get(r, "account"), "Amount": _money(amt), "Note": get(r, "note")})
            else:
                if not get(r, "item"):
                    continue
                income = get(r, "group").lower() in {g.lower() for g in sec.get("income_groups", DEFAULT_INCOME_GROUPS)}
                planned = money(r, "planned").copy_abs()
                spent = money(r, "spent")
                if not income and sec.get("spent_sign", "negative") == "positive":
                    spent = -spent
                remaining = planned - spent if income else planned + spent
                out.append({"Group": get(r, "group"), "Item": get(r, "item"), "Planned": _money(planned), "Spent": _money(spent), "Remaining": _money(remaining)})
        except ProfileError as e:
            raise ProfileError(f"row {n}: {e}", _row_fields(kind, n, at[0], get(r, at[0]) if at[0] else "", sec)) from None
    if not out:   # every row was skipped: mark the columns that decide whether a row is read, with what to do
        s = _sec(kind)
        if kind == "transactions":
            raise ProfileError("no rows could be read", {f"{s}.date": "Every row was blank here, with a zero amount, so none was read. Choose the column that holds the dates."}
                               if cols.get("date") else {f"{s}.date": "Choose the column that holds the dates."})
        raise ProfileError("no rows could be read", {f"{s}.item": "Every row was blank here, so none was read. Choose the column that holds the budget lines."}
                           if cols.get("item") else {f"{s}.item": "Choose the column that holds the budget lines."})
    return out


def to_internal(kind: str, rows: list[dict], month: str) -> tuple[str, bytes]:
    """The rows as an internal-format CSV for the standalone scripts: (YYYY-MM-transactions.csv or YYYY-MM-budget.csv, bytes).
    Dates are written YYYY-MM-DD, whichever form the rows carry."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
        raise ProfileError("the budget month must be YYYY-MM")
    if kind == "transactions":
        rows = [{**r, "Date": "-".join(filenames.iso_date(r["Date"]))} for r in rows]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=ED_TXN if kind == "transactions" else ED_BUDGET, lineterminator="\n")
    w.writeheader(); w.writerows(rows)
    return filenames.neutral_name(kind, month), buf.getvalue().encode()


# ---------------------------------------------------------------- a back catalogue (#165)
def month_of_dates(data: bytes, sec: dict) -> tuple[str | None, str]:
    """(budget month, how it was found) from a transactions file's dates: the most common YYYY-MM among them, read with the
    section's date format. A tie or no readable date gives None and says why: a guess between two months is no guess."""
    try:
        _, rows = read_csv(data)
    except ProfileError as e:
        return None, str(e)
    col, fmt = (sec.get("columns") or {}).get("date"), sec.get("date_format", "MM/DD/YYYY")
    ms = collections.Counter()
    for r in rows:
        try:
            ms[parse_date(r.get(col, ""), fmt)[:7]] += 1   # YYYY-MM-DD: its budget-month part
        except ProfileError:
            pass   # a blank or summary line; apply() decides whether the file reads at all
    if not ms:
        return None, "no transaction date could be read"
    (m, n), *rest = ms.most_common()
    if rest and rest[0][1] == n:
        tied = sorted(k for k, v in ms.items() if v == n)
        return None, f"as many dates fall in {' as in '.join(tied)}, so the month cannot be told from them"
    return m, f"the most common month of its dates ({n} of {sum(ms.values())})"


def guess_month(name: str, data: bytes, profile: dict, kind: str, *, default_mode: bool = False) -> tuple[str | None, str]:
    """(budget month, how it was found) for one file under its profile's month_from: the file name's pattern first, then (for a
    transactions file) the most common month of its dates. default_mode uses the dates for a profile with no month_from; only
    a caller that shows the guess before storing passes it (a zip upload, the command line), never the unattended import directory.
    A budget file has no dates: with no month in its name, plan_batch pairs it with the transactions file it reconciles with."""
    mf = profile.get("month_from")
    if mf and mf.get("filename"):
        m = re.search(mf["filename"], os.path.basename(name))
        if m and re.fullmatch(r"\d{4}", m["yyyy"] or "") and (m["mm"] or "").isdigit() and 1 <= int(m["mm"]) <= 12:
            return f"{m['yyyy']}-{int(m['mm']):02d}", "from the file name"
        if not mf.get("rule"):
            return None, "the file name does not match the profile's month pattern"
    if not (mf and mf.get("rule") == "mode") and not default_mode:
        return None, "the profile has no month rule (month_from), so the month is not guessed"
    if kind != "transactions":
        return None, "a budget file has no dates"
    month, how = month_of_dates(data, profile["transactions"])
    return month, (how + ("" if mf else "; a guess: the profile has no month rule") if month else how)


PAIR_SHARE = 0.5   # a budget file pairs with the transactions file whose sums match its spent figures on at least this share of lines


def _spent_match(budget_rows: list[dict], txn_rows: list[dict]) -> tuple[int, int]:
    """(lines that reconcile, lines looked at): the reconciliation rule, Σ Amount per item == Spent, as a pairing test."""
    sums: dict[str, Decimal] = {}
    for r in txn_rows:
        sums[r["Item"]] = sums.get(r["Item"], Decimal(0)) + Decimal(r["Amount"])
    spent = {r["Item"]: Decimal(r["Spent"]) for r in budget_rows}
    lines = {i for i, v in spent.items() if v} | set(sums)
    return sum(1 for i in lines if sums.get(i, Decimal(0)) == spent.get(i, Decimal(0))), len(lines)


def plan_batch(files: list[tuple[str, bytes]], profiles: list[dict], *, default_mode: bool = False,
               present: set[tuple[str, str]] = frozenset(), stored: dict[tuple[str, str], str] | None = None) -> list[dict]:
    """The dry run of a batch of files not named like exports: for each, the saved profile that recognises its headers, its
    kind, its budget month and how that was found, and whether it would be stored. Nothing is stored here.

    profiles are source_profiles rows ({"id", "name", "spec"}); present is the (kind, month) of named exports in the same batch, and
    stored the {(kind, month): sha256} already in the database. Pairing is by (month, kind): a file whose other half is neither in
    the batch nor stored is refused (half a month reconciles as every line wrong), as are two files for one month and kind, and a
    file no profile recognises: none of these is ever guessed. Returns one dict per file, in the order given:
    {"i", "name", "profile", "profile_id", "kind", "month", "how", "rows", "state": "ready" | "unchanged" | "refused", "detail"}."""
    stored = stored or {}
    cands = [dict(p["spec"], _id=p["id"], _name=p["name"]) for p in profiles]
    out, rows_of = [], {}
    for i, (name, data) in enumerate(files):
        e = {"i": i, "name": name, "profile": None, "profile_id": None, "kind": None, "month": None,
             "how": "", "rows": 0, "state": "refused", "detail": ""}
        out.append(e)
        try:
            header = headers_of(data)
        except ProfileError as err:
            e["detail"] = f"not read: {err}"; continue
        m = match_profile(header, cands)
        if not m:
            e["detail"] = "no saved source profile recognises its columns"; continue
        p, kind = m
        e.update(profile=p["_name"], profile_id=p["_id"], kind=kind)
        try:
            rows_of[i] = apply(kind, data, p)
        except ProfileError as err:
            e["detail"] = f"not read with “{p['_name']}”: {err}"; continue
        e["rows"] = len(rows_of[i])
        e["month"], e["how"] = guess_month(name, data, p, kind, default_mode=default_mode)
        e["state"] = "ready" if e["month"] else "refused"
        if not e["month"] and kind == "transactions":
            e["detail"] = f"no budget month: {e['how']}"
    # a budget file with no month in its name: the transactions file of its profile whose sums give its spent figures
    txns = [e for e in out if e["kind"] == "transactions" and e["month"]]
    claims: dict[int, list[dict]] = {}
    for b in (e for e in out if e["kind"] == "budget_items" and not e["month"] and e["i"] in rows_of):
        share = lambda x: x[0] / x[1] if x[1] else 0
        scored = sorted(((*_spent_match(rows_of[b["i"]], rows_of[t["i"]]), t) for t in txns if t["profile_id"] == b["profile_id"]), key=lambda x: -share(x))
        if scored and share(scored[0]) >= PAIR_SHARE and (len(scored) == 1 or share(scored[1]) < share(scored[0])):
            claims.setdefault(scored[0][2]["i"], []).append(b)
            b["month"], b["how"] = scored[0][2]["month"], f"paired with {os.path.basename(scored[0][2]['name'])}: its spent matches those transactions on {scored[0][0]} of {scored[0][1]} lines"
            b["state"] = "ready"
        else:
            b["detail"] = f"no budget month: {b['how']}, and no transactions file in the batch matches its spent figures"
    for t, bs in claims.items():
        if len(bs) > 1:   # two budget files reconcile with one transactions file: neither is chosen
            for b in bs:
                b.update(state="refused", detail=f"more than one budget file matches {out[t]['name']}: {', '.join(x['name'] for x in bs)}")
    # pairing by (month, kind): one file of each per month, and its other half here or already stored
    ready = [e for e in out if e["state"] == "ready"]
    by_slot: dict[tuple[str, str], list[dict]] = {}
    for e in ready:
        by_slot.setdefault((e["kind"], e["month"]), []).append(e)
    for (kind, month), es in by_slot.items():
        what = "transactions" if kind == "transactions" else "budget"
        if (kind, month) in present:
            for e in es:
                e.update(state="refused", detail=f"the batch also has a {what} file for {month} named like an export")
        elif len(es) > 1:
            for e in es:
                e.update(state="refused", detail=f"more than one {what} file for {month}: {', '.join(x['name'] for x in es)}")
    for e in (x for x in out if x["state"] == "ready"):
        other = "budget_items" if e["kind"] == "transactions" else "transactions"
        slot = (other, e["month"])
        mate = by_slot.get(slot, [])
        if not (len(mate) == 1 and mate[0]["state"] == "ready") and slot not in present and slot not in stored:
            e.update(state="refused", detail=f"unpaired: no {'budget' if other == 'budget_items' else 'transactions'} file for {e['month']} in the batch or stored")
    for e in (x for x in out if x["state"] == "ready"):
        if stored.get((e["kind"], e["month"])) == hashlib.sha256(files[e["i"]][1]).hexdigest():
            e.update(state="unchanged", detail="already stored, unchanged")
        elif (e["kind"], e["month"]) in stored:
            e["detail"] = f"replaces the stored {e['month']} file"
    return out


# ---------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pipeline.sources", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("propose", help="print a starting profile for a transactions file and a budget file")
    pr.add_argument("--name", required=True); pr.add_argument("--transactions", required=True, type=Path); pr.add_argument("--budget", required=True, type=Path)
    nm = sub.add_parser("normalize", help="write a pair as internal-format files the pipeline scripts read")
    nm.add_argument("--profile", required=True, type=Path); nm.add_argument("--month", required=True)
    nm.add_argument("--transactions", required=True, type=Path); nm.add_argument("--budget", required=True, type=Path); nm.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "propose":
            print(json.dumps({"name": a.name, "transactions": propose("transactions", a.transactions.read_bytes()),
                              "budget": propose("budget_items", a.budget.read_bytes())}, indent=1))
            return 0
        p = validate_profile(json.loads(a.profile.read_text()))
        a.out.mkdir(parents=True, exist_ok=True)
        for kind, path in (("transactions", a.transactions), ("budget_items", a.budget)):
            raw = path.read_bytes()
            name, data = to_internal(kind, apply(kind, raw, p), a.month)
            (a.out / name).write_bytes(data)
            print(a.out / name)
        return 0
    except ProfileError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
