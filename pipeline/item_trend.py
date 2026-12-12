"""The item trend (issue #318, part 1): for the latest budget month, each budget item against its own average, with a recommended
monthly plan, so the Last month tab and the check-in can say which item moved, not only which category. Standalone, like
averaging.py: the standard library only, no database.

Per canonical item (the name Item mapping gives it, so one item keeps one row whatever the export called it):
  window       averaging.window with the household's trend_window_months (default 15) as its trailing length: a marked new normal
               still cuts it, as it cuts #236's twelve. Its fields are on every row as win_from, win_months, win_since, win_switch*.
  avg_months   the window's months from the item's first month in use (planned or spent not zero) on: an item that began inside
               the window is averaged over the months it has been used, not diluted by the months before it. avg_from is the first.
  avg          the item's spent summed over those months, divided by avg_months (a month with no row for the item counts as 0).
  vs_avg       last month's spent minus avg.
  suggest      avg rounded up to the next $10, the suggested plan's rule (decisions.plan_suggestions) applied per item; None when
               avg_months is under MIN_MONTHS (too short to recommend). An item kept at its plan (its category is in
               plan_keep_categories, or its group in goal_savings_groups) suggests its current plan and says kept.
  flag         the item is worth a look: |vs_avg| at least trend_flag_share (25%) of avg and at least trend_flag_min ($25), with at
               least MIN_MONTHS months averaged. A savings-group item (set_aside) is never flagged: what it does not move out stays
               set aside, so a quiet month is not a miss. A sinking fund has its own rule, below.
  yearly_bill  the item is a yearly bill (#151, the yearly_bills dataset): it is paid in one or two months a year from what is set
               aside for it, so a month is no measure of it. It has no suggest and no flag; its set-aside is on the Coming up list.
  fund         a sinking fund (part 2): marked in Item mapping (Fund), or the envelope a yearly bill names as its fund (funded_by).
               It sets a little aside each month and spends it in a lump, so it is judged on accrual, never on one month:
                 cost     its long-run monthly cost: avg (all it spent over the averaged months, divided by them, spikes smoothed);
                 need     the larger of cost and what its yearly bills still need a month to be covered when due (their per_month);
                 balance  what it holds: the sum of planned minus spent over every month since it was first used;
                 suggest  need rounded up to the next $10 (the same rule), once avg_months reaches MIN_MONTHS or a bill gives a need;
                 flag     only when the plan in force trails need by trend_flag_share of need and trend_flag_min: a spike month or a
                          quiet one is never a flag. vs_avg stays on the row, but is not judged.
               A fund wins over goal_savings_groups: a marked envelope is not kept at its plan. Savings that are never drawn stay kept.
  want_more    income, debt and giving: more than the average is good (the Last month tab's rule, for the words beside a flag).
"""
from __future__ import annotations

import math

TREND_WINDOW = 15
FLAG_SHARE = 0.25
FLAG_MIN = 25.0
MIN_MONTHS = 6


def _ceil10(x: float) -> float:
    return float(math.ceil(round(x, 6) / 10) * 10)


def trend(rows: list[dict], window, keep: list[str] = (), savings_groups=(), giving=(),
          flag_share: float = FLAG_SHARE, flag_min: float = FLAG_MIN, min_months: int = MIN_MONTHS, yearly=(), funds=(),
          bill_need: dict | None = None) -> list[dict]:
    """The `item_trend` dataset from the budget_items rows ({m, group, item, canonical, category, flow, planned, actual}). `window` is
    averaging.window already bound to the events and the trend length: window(months) -> the window dict for the latest month.
    `funds` names the sinking funds; `bill_need` gives, per fund, what its yearly bills need a month (yearly_bills' per_month, summed)."""
    months = sorted({r["m"] for r in rows})
    if not months:
        return []
    last = months[-1]
    w = window(months)
    win = [m for m in w["months"] if m in months]
    keep, saves, giving, yearly, funds, bill_need = set(keep or ()), set(savings_groups or ()), set(giving or ()), set(yearly or ()), set(funds or ()), bill_need or {}
    by: dict[str, list[dict]] = {}
    for r in rows:
        by.setdefault(r.get("canonical") or r["item"], []).append(r)
    out = []
    for name, rs in sorted(by.items()):
        cur = [r for r in rs if r["m"] == last]
        latest = max(rs, key=lambda r: r["m"])
        live = [r["m"] for r in rs if float(r["planned"]) or float(r["actual"])]   # a row of zeros is a line not yet in use
        first = min(live) if live else min(r["m"] for r in rs)
        span = [m for m in win if m >= first]
        n = len(span)
        spent_by = {}
        for r in rs:
            spent_by[r["m"]] = spent_by.get(r["m"], 0.0) + float(r["actual"])
        avg = sum(spent_by.get(m, 0.0) for m in span) / n if n else 0.0
        planned = round(sum(float(r["planned"]) for r in cur), 2)
        spent = round(sum(float(r["actual"]) for r in cur), 2)
        if not cur and not avg:
            continue   # gone from the window: nothing to say about last month or a plan
        category, flow, group = latest["category"], latest["flow"], latest["group"]
        bill = name in yearly
        fund = name in funds and not bill
        set_aside = any(r.get("group") in saves for r in rs) and not fund
        kept = (category in keep or set_aside) and not fund
        enough = n >= min_months
        gap = spent - avg
        cost = need = balance = None
        if fund:   # judged on accrual: what goes in against what it costs over time, never one month's spend
            planned_by = {}
            for r in rs:
                planned_by[r["m"]] = planned_by.get(r["m"], 0.0) + float(r["planned"])
            cost = round(avg, 2)
            need = round(max(avg, float(bill_need.get(name) or 0.0)), 2)
            balance = round(sum(planned_by.get(m, 0.0) - spent_by.get(m, 0.0) for m in sorted(set(planned_by) | set(spent_by)) if first <= m <= last), 2)
            ready = enough or bool(bill_need.get(name))
            suggest = _ceil10(need) if ready else None
            short = need - planned
            flag = bool(ready and short >= flag_min and short >= flag_share * need)
        else:
            suggest = None if bill else planned if kept else (_ceil10(avg) if enough else None)
            flag = bool(enough and not set_aside and not bill and abs(gap) >= flag_min and abs(gap) >= flag_share * abs(avg))
        out.append({"m": last, "item": name, "category": category, "group": group, "flow": flow,
                    "planned": planned, "spent": spent, "avg": round(avg, 2), "vs_avg": round(gap, 2), "suggest": suggest,
                    "avg_from": span[0] if span else None, "avg_months": n, "kept": kept, "set_aside": set_aside, "yearly_bill": bill, "flag": flag,
                    "fund": fund, "cost": cost, "need": need, "balance": balance,
                    "want_more": flow in ("income", "debt") or category in giving,
                    "win_from": w["from"], "win_months": w["n"], "win_since": w["since"], "win_switch": w["switch"],
                    "win_switch_since": w["switch_since"], "win_switch_event": w["switch_event"]})
    out.sort(key=lambda r: (r["category"], r["item"]))
    return out
