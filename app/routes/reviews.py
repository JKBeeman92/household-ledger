"""Reviews page: pick the month-close review provider/model and test the connection. Keys stay in the environment."""
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import db, auth, netguard, review, review_providers as rp
from ..web_helpers import flash, render, _months

router = APIRouter()


@router.get("/reviews", response_class=HTMLResponse)
def reviews_list(request: Request, user=Depends(auth.require_editor)):
    """The reviews themselves, newest first; provider settings are one link away."""
    with db.pool.connection() as conn:
        rows = conn.execute("SELECT month, model, generated_at, hand_edited_at, sections FROM reviews ORDER BY month DESC").fetchall()
        prov = rp.resolve(conn)
        log = conn.execute("SELECT at, old, new FROM renames ORDER BY at").fetchall()
        latest = next(iter(_months(conn)), None)   # the empty state offers to write this month's review (DS-EMPTY-1)
    # a stored review keeps its text (the record of what was said); renames since it was written are noted beside it (#133)
    later = {r["month"]: [x for x in log if x["at"] > r["generated_at"]] for r in rows}   # a hand edit keeps the generated names
    with db.pool.connection() as conn:
        job = review.latest_job(conn)   # a review being written, or one that failed, shows here too, not only on Close a month
    job = job if job and job["state"] != "stored" else None
    return render(request, "reviews_list.html", user, active="reviews", reviews=rows, prov=prov, problem=prov.problem(), later=later, job=job,
                  latest=latest, empty_back="/reviews")


@router.get("/reviews/provider", response_class=HTMLResponse)
def reviews_page(request: Request, user=Depends(auth.require_editor)):
    with db.pool.connection() as conn:
        saved = db.get_setting(conn, rp.SETTING, {}) or {}
        prov = rp.resolve(conn)
        recent = conn.execute("SELECT month, model, generated_at FROM reviews ORDER BY month DESC LIMIT 6").fetchall()
    form = request.session.pop("review_form", None)   # a refused save: what was typed, and the field it is wrong in (DS-FORM-1)
    return render(request, "reviews.html", user, active="reviews", providers=rp.PROVIDERS, saved=form or saved, form=form, prov=prov,
                  problem=prov.problem(), remedy=prov.remedy(), recent=recent)


@router.post("/reviews")
def reviews_save(request: Request, provider: str = Form(""), model: str = Form(""), base_url: str = Form(""), user=Depends(auth.require_editor)):
    provider, model, base_url = provider.strip().lower(), model.strip(), base_url.strip().rstrip("/")
    bad = (("provider", f"Unknown provider {provider}: choose one from the list.") if provider and provider not in rp.PROVIDERS else
           ("base_url", "The base URL must start with http:// or https://.") if base_url and not base_url.startswith(("http://", "https://")) else
           ("base_url", f"The base URL is not acceptable: {why}. The API key is sent to this address.") if base_url and (why := netguard.bad_url(base_url)) else None)
    if bad:   # kept as typed, with the error under its field; the flash only points there (DS-FORM-1)
        flash(request, "Not saved: see the field below.", "bad")
        request.session["review_form"] = {"provider": provider, "model": model, "base_url": base_url, "field": bad[0], "error": bad[1]}
    else:
        with db.pool.connection() as conn:
            db.put_setting(conn, rp.SETTING, {"provider": provider, "model": model, "base_url": base_url}); conn.commit()
        flash(request, "Saved. Blank fields fall back to the REVIEW_* environment.")
    return RedirectResponse("/reviews/provider", status_code=303)


@router.post("/reviews/test")
def reviews_test(request: Request, user=Depends(auth.require_editor)):
    with db.pool.connection() as conn:
        prov = rp.resolve(conn)
    if (why := prov.problem()):
        flash(request, f"Not configured — {why}.", "bad")
    else:
        try:
            reply = prov.complete("Reply with the single word: ok", "ping").strip()
            flash(request, f"Connected to {prov.label}. Reply: {reply[:80] or '(empty)'}")
        except Exception as e:  # noqa: BLE001
            flash(request, f"Test failed for {prov.label} — {str(e)[:400]}", "bad")
    return RedirectResponse("/reviews/provider", status_code=303)
