"""Fetch the latest CPI (appends missing months, replaces estimated ones) and choose the series URL."""
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import db, auth, cpi_fetch, hooks
from ..web_helpers import flash, render
from pipeline.run_pipeline import rebuild

router = APIRouter()


@router.get("/cpi", response_class=HTMLResponse)
def cpi_page(request: Request, user=Depends(auth.require_editor)):
    with db.pool.connection() as conn:
        url = cpi_fetch.series_url(conn)
        rows = conn.execute("SELECT month, cpi, source FROM cpi ORDER BY month DESC").fetchall()
    latest = rows[0] if rows else None
    # Two kinds of estimate, newest first: a month carried forward (or estimated) waits for the series to publish it; an interpolated
    # month fills a gap the series has no value for, so no fetch is expected to replace it.
    gaps = [r for r in rows if cpi_fetch.is_interpolated(r["source"])]
    waiting = [r for r in rows if cpi_fetch.is_estimate(r["source"]) and not cpi_fetch.is_interpolated(r["source"])]
    latest_waits = bool(waiting) and waiting[0] is latest
    return render(request, "cpi.html", user, active="settings", url=url, default_url=cpi_fetch.DEFAULT_URL, latest=latest,
                  latest_waits=latest_waits, latest_carried=latest_waits and "carried" in latest["source"].lower(),
                  waiting=waiting[1:] if latest_waits else waiting, gaps=gaps, cpi_form=request.session.pop("cpi_form", None))


@router.post("/cpi/url")
def cpi_url_save(request: Request, url: str = Form(""), user=Depends(auth.require_editor)):
    request.session.pop("cpi_form", None)
    with db.pool.connection() as conn:
        try:
            url = url.strip()
            if url and url != cpi_fetch.DEFAULT_URL:
                db.put_setting(conn, cpi_fetch.SETTING, cpi_fetch.check_url(url))
            else:
                conn.execute("DELETE FROM settings WHERE key=%s", (cpi_fetch.SETTING,))
            conn.commit(); flash(request, "Saved the CPI series URL.")
        except cpi_fetch.CpiFetchError as e:
            conn.rollback(); flash(request, f"Not saved: {e}", "bad")
            request.session["cpi_form"] = {"url": url, "error": str(e)}   # under its field too, with what was typed kept (DS-FORM-1)
    return RedirectResponse("/cpi", status_code=303)


@router.post("/cpi/fetch")
def cpi_fetch_now(request: Request, user=Depends(auth.require_editor)):
    with db.pool.connection() as conn:
        try:
            res = cpi_fetch.fetch_latest(conn); conn.commit()
        except cpi_fetch.CpiFetchError as e:
            conn.rollback(); flash(request, f"Nothing changed: {e}", "bad")
            return RedirectResponse("/cpi", status_code=303)
        n = len(res["added"]) + len(res["replaced"])
        if not n:
            flash(request, "Nothing new: the series has no month the table lacks, and no estimated month is published yet.")
            return RedirectResponse("/cpi", status_code=303)
        db.mark_inputs_changed(conn); conn.commit()   # cleared by the rebuild below; stays if that rebuild cannot run
        msg = f"Added {len(res['added'])} month(s), replaced {len(res['replaced'])} estimated month(s)."
        try:
            r = rebuild(conn)
            rec = r["reconciliation"]
            hooks.notify_async(conn, "build.completed")
            if rec["clean"]:
                flash(request, f"{msg} Rebuilt: {r['summary']}.")
            else:   # stored and rebuilt: only a look is wanted (warn). The summary's "(listed below)" is not true on /cpi: say where the list is
                flash(request, f"{msg} Rebuilt, but {len(rec.get('problems') or [])} envelope-month(s) do not reconcile: "
                               "see Reconciliation on Close a month.", "warn")
        except Exception as e:  # noqa: BLE001
            flash(request, f"{msg} Rebuild failed: {str(e)[:800]}", "bad")
    return RedirectResponse("/cpi", status_code=303)
