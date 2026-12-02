import logging
from urllib.parse import quote

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import auth
from ..web_helpers import render

log = logging.getLogger("ledger")
router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
def login(request: Request, next: str = "/", error: str = ""):
    if auth.current_user(request):
        return RedirectResponse(auth._safe_next(next))
    return render(request, "login.html", None, next=next, error=error)


# What login.html shows after "Not signed in:" (DS-WORD-4: the cause in plain words, then what to do). The exception class and
# the group list go to the log, never to the page: they mean nothing to a household member.
UNREACHABLE = ("the sign-in service could not be reached. Try again in a minute; if it keeps happening, ask whoever runs this "
               "app to check it.")
FAILED = "the sign-in service did not finish signing you in. Press Sign in to try again; if it keeps happening, ask whoever runs this app."


def _login_error(text: str) -> RedirectResponse:
    return RedirectResponse(f"/login?error={quote(text, safe='')}", status_code=303)


@router.get("/auth/start")
async def auth_start(request: Request, next: str = "/"):
    try:
        return await auth.start_login(request, next)
    except Exception as e:  # noqa: BLE001  the discovery document is fetched here: an unreachable provider is the usual cause
        log.exception("oidc sign-in start failed (is OIDC_ISSUER reachable from this container?)")
        return _login_error(UNREACHABLE)


@router.get("/auth/callback")
async def auth_callback(request: Request):
    try:
        return await auth.finish_login(request)
    except HTTPException as e:
        return _login_error(str(e.detail))
    except Exception:  # noqa: BLE001
        log.exception("oidc callback failed")
        return _login_error(FAILED)


@router.get("/logout")
async def logout(request: Request):
    return RedirectResponse(await auth.logout(request), status_code=303)


@router.get("/signed-out", response_class=HTMLResponse)
def signed_out(request: Request):
    """Where the IdP sends the browser after end-session (`post_logout_redirect_uri`)."""
    if auth.current_user(request):
        return RedirectResponse("/")
    return render(request, "login.html", None, next="/", error="", signed_out=True)
