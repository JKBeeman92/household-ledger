"""Suggest a feature (#256): a page that drafts a request and opens GitHub's issue form prefilled with it. GET only, and it
changes nothing; anyone signed in may use it. 404 when FEEDBACK_REPO is empty."""
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse

from .. import auth, feedback
from ..settings_export import app_version
from ..web_helpers import render

router = APIRouter()


@router.get("/suggest", response_class=HTMLResponse)
def suggest_page(request: Request, user=Depends(auth.require_user)):
    repo = feedback.repo()
    if not repo:
        raise HTTPException(status_code=404, detail="This install takes no feature requests (FEEDBACK_REPO is empty)")
    version = app_version()
    return render(request, "suggest.html", user, active="suggest", repo=repo, version=version, fields=feedback.FIELDS,
                  empty_url=feedback.empty_url(repo, version))
