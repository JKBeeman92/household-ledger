"""Stale-data check: which budget months should be loaded by now but are not. Pure functions; `on` (today) is injectable."""
from __future__ import annotations
import datetime as _dt

_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def today() -> _dt.date:
    """Wrapped so tests can replace it; the functions below take an explicit date and default to this."""
    return _dt.date.today()


def expected_month(on: _dt.date) -> str:
    """The newest budget month that should be loaded on `on`: the previous calendar month."""
    return f"{on.year - (on.month == 1)}-{(on.month - 2) % 12 + 1:02d}"


def missing_months(months: list[str], on: _dt.date | None = None) -> list[str]:
    """Every month after the latest loaded one, through the previous calendar month ('YYYY-MM', oldest first).
    Nothing loaded means nothing is late, so []. Also the input for the months.missing event (issue #35)."""
    expected, out, m = expected_month(on or today()), [], max(months, default=None)
    while m and m < expected:
        m = f"{int(m[:4]) + int(m[5:7]) // 12}-{int(m[5:7]) % 12 + 1:02d}"
        out.append(m)
    return out


def _message(missing: list[str]) -> str | None:
    """One short, dated sentence however many months are late: up to six are named ("July to November 2026"), more are counted
    ("7 months, July 2025 to January 2026"). The year is always there, so a long gap never repeats month names."""
    if not missing:
        return None
    def name(x: str, year: bool) -> str:
        return f"{_NAMES[int(x[5:7]) - 1]} {x[:4]}" if year else _NAMES[int(x[5:7]) - 1]
    first, last, n = missing[0], missing[-1], len(missing)
    if n == 1:
        return f"{name(first, True)}'s exports are not loaded yet"
    same_year = first[:4] == last[:4]
    span = f"{name(first, not same_year)} {'and' if n == 2 else 'to'} {name(last, True)}"
    return f"{span}: exports are not loaded yet" if n <= 6 else f"{n} months, {name(first, True)} to {name(last, True)}: exports are not loaded yet"


def stale_status(months: list[str], on: _dt.date | None = None) -> dict:
    on = on or today()
    missing = missing_months(months, on)
    msg = _message(missing)
    return {"stale": bool(missing), "expected_month": expected_month(on), "latest_month": max(months, default=None), "months_missing": missing, "message": msg}


def announce(on: _dt.date | None = None) -> dict | None:
    """Tell the configured webhook about budget months that should be loaded by now. Each month is announced once (hooks keeps
    the record); run at start and on a timer, so the first of the month is noticed without anyone opening the page."""
    from . import db, hooks
    with db.pool.connection() as conn:
        months = [r["budget_month"] for r in conn.execute("SELECT DISTINCT budget_month FROM source_files").fetchall()]
    return hooks.notify_missing_months(missing_months(months, on))
