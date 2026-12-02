"""What the last build found (unmapped items, reconciliation, money held for someone else) and the inline fix for unmapped items:
append to the mapping, then rebuild."""
from __future__ import annotations
from fastapi import APIRouter, BackgroundTasks, Request, Depends, Form
from fastapi.responses import RedirectResponse

from .. import db, auth, mapping_hints
from ..web_helpers import flash, stash_form, number_text
from ..builds import run_background
from pipeline.run_pipeline import norm, build_running
from pipeline import mapping_store

router = APIRouter()
FLOWS = ["expense", "income", "debt", "transfer", "plug", "zero", "exclude", "verify"]


def added_what(items: list[str]) -> str:
    """The items a flash names (DS-WORD-4): up to three by name, more as a count, so one item is never "1 item(s)"."""
    if len(items) <= 3:
        return ", ".join(items[:-1]) + (" and " if len(items) > 1 else "") + items[-1]
    return f"{number_text(len(items))} items"


def guess(item: str, group: str, rules: dict | None = None) -> dict:
    """A first draft for an unmapped item: the same rule as the Settings mapping draft (app/mapping_hints, issue #105)."""
    return mapping_hints.guess(item, group, rules)


def _checked(rec: dict) -> dict:
    """The count the build status states too (run_pipeline.rebuild): every (month, envelope) pair that reconciles, idle ones included."""
    return {**rec, "checked": sum(v for k, v in (rec.get("counts") or {}).items() if k.startswith("OK"))}


def latest_findings(conn) -> dict:
    """Findings of the newest finished build, plus the known categories for the form's suggestions."""
    row = conn.execute("SELECT id, finished_at, findings FROM build_log WHERE finished_at IS NOT NULL AND findings IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    f = (row and row["findings"]) or {}
    cats = [r["name"] for r in conn.execute("SELECT name FROM categories ORDER BY 1").fetchall()]
    mapping = mapping_store.rows(conn)
    stored = {norm(r["item"]): r["item"] for r in mapping}
    drafted = {d["item"]: d for d in mapping_hints.draft(f.get("unmapped", []), mapping, db.get_setting(conn, "rules", {}) or {})}
    unmapped = [{**u, **({"canonical_guess": d["canonical_item"], "flow_guess": d["flow"], "category_guess": d["category"]} if (d := drafted.get(norm(u.get("item", "")))) else
                         guess(u.get("item", ""), u.get("group") or ""))} for u in f.get("unmapped", [])]
    return {"build_id": row and row["id"], "finished_at": row and row["finished_at"], "unmapped": unmapped,
            "reconciliation": _checked(f.get("reconciliation") or {"counts": {}, "problems": [], "clean": True}), "categories": cats, "flows": FLOWS,
            "pass_through": [{**h, "links": [(i, stored.get(norm(i), i)) for i in h.get("items") or []]} for h in f.get("pass_through") or []]}
    # #107; absent on a build that failed before the scripts ran, or one from before it. Each item links to its Item mapping row by the
    # name that row stores: the build names items as it matched them (whitespace collapsed), and the Settings filter matches row text.


@router.post("/upload/map")
def map_items(request: Request, background: BackgroundTasks, item: list[str] = Form(default=[]), canonical: list[str] = Form(default=[]),
              category: list[str] = Form(default=[]), flow: list[str] = Form(default=[]), user=Depends(auth.require_editor)):
    """Rows with a category filled in are added to (or corrected in) item_mapping; rows left blank are skipped. Then rebuild."""
    rows = [(norm(i), norm(c) or norm(i), norm(g), f) for i, c, g, f in zip(item, canonical, category, flow) if norm(g)]
    bad = [r[0] for r in rows if r[3] not in FLOWS or r[2].upper() == "UNMAPPED"]

    def again(error: str, rows_bad=()):   # the panel comes back with what was typed and the error under it (DS-FORM-1, DS-FLASH-1)
        stash_form(request, "map_form", {"rows": {norm(i): {"canonical": c, "category": g, "flow": f} for i, c, g, f in zip(item, canonical, category, flow)},
                                         "bad": list(rows_bad), "error": error}, {"rows": {}, "bad": []},   # within the cookie's size (#300)
                   " What you typed was too long to bring back; fill the rows in again.")
        return RedirectResponse("/upload#unmapped-panel", status_code=303)
    if bad:
        return again(f"Choose a real category and flow for {', '.join(bad[:5])}{' and more' if len(bad) > 5 else ''}.", bad)
    if not rows:
        return again("Fill in a category for at least one item.")
    with db.pool.connection() as conn:
        try:   # an existing canonical item keeps its category (#133): a row naming another one is refused, not a silent move
            mapping_store.write_rows(conn, [{"item": i, "canonical_item": c, "category": g, "flow": f, "note": ""} for i, c, g, f in rows])
        except mapping_store.MappingError as e:
            conn.rollback()
            return again(f"{str(e)[:1].upper()}{str(e)[1:]}.")
        conn.commit()
        busy = build_running(conn)
    what = added_what([r[0] for r in rows])
    if busy:
        flash(request, f"Added {what} to Item mapping. A rebuild is already running; press Rebuild when it finishes.", "warn")
    else:
        background.add_task(run_background)
        flash(request, f"Added {what} to Item mapping. Rebuilding in the background; progress is shown below.")
    return RedirectResponse("/upload#findings-panel", status_code=303)
