"""API tokens page (#34): a signed-in editor creates and revokes their own tokens. Only the hash is stored; the token is shown once.

`create`, `live` and `revoke` take a connection and are what `python -m app.admin new-token|list-tokens|revoke-token` (#248) call
too, so a token made from the shell is checked and named exactly as one made here."""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import db, auth
from ..web_helpers import flash, render

router = APIRouter()
NOT_CREATED = "Not created — give the token a name and pick a scope."


def clean_name(name: str) -> str:
    """A token name as stored: runs of spaces made one, trimmed, cut to 60 characters. `revoke-token NAME` matches by it too."""
    return " ".join(name.split())[:60]


def create(conn, name: str, scope: str, owner: str) -> tuple[str, str]:
    """Store a new token for `owner`: (the name as stored, the raw token to show once). ValueError(NOT_CREATED) on an empty name
    or an unknown scope. The owner is whoever the caller vouches for: the page's signed-in editor, the command line's checked email."""
    name = clean_name(name)
    if not name or scope not in auth.SCOPES:
        raise ValueError(NOT_CREATED)
    raw, digest = auth.new_token()
    conn.execute("INSERT INTO api_tokens (token_hash, name, scope, owner_email) VALUES (%s, %s, %s, %s)", (digest, name, scope, owner))
    return name, raw


def live(conn, owner: str | None = None) -> list[dict]:
    """The tokens not revoked, newest first: `owner`'s, or everyone's for None."""
    return conn.execute("SELECT id, name, scope, owner_email, created_at, last_used_at FROM api_tokens WHERE revoked_at IS NULL "
                        "AND (%(o)s::text IS NULL OR owner_email=%(o)s) ORDER BY created_at DESC, id DESC", {"o": owner}).fetchall()


def revoke(conn, token_id: int, owner: str | None = None) -> str | None:
    """Revoke live token `token_id` (only if it is `owner`'s, when given): its name, or None when there is no such live token."""
    row = conn.execute("UPDATE api_tokens SET revoked_at=now() WHERE id=%(i)s AND (%(o)s::text IS NULL OR owner_email=%(o)s) "
                       "AND revoked_at IS NULL RETURNING name", {"i": token_id, "o": owner}).fetchone()
    return row["name"] if row else None


def _page(request: Request, user, new=None, status: int = 200):
    with db.pool.connection() as conn:
        rows = live(conn, user["email"])
    resp = render(request, "tokens.html", user, active="settings", tokens=rows, scopes=list(auth.SCOPES), new=new)
    resp.status_code = status
    resp.headers["Cache-Control"] = "no-store"   # the one response that carries a new token must not be cached
    return resp


@router.get("/settings/tokens", response_class=HTMLResponse)
def tokens_page(request: Request, user=Depends(auth.require_editor)):
    return _page(request, user)


@router.post("/settings/tokens/new", response_class=HTMLResponse)
def token_create(request: Request, name: str = Form(""), scope: str = Form("read"), user=Depends(auth.require_editor)):
    try:
        with db.pool.connection() as conn:
            name, raw = create(conn, name, scope, user["email"])
    except ValueError as e:
        flash(request, str(e), "bad")
        return RedirectResponse("/settings/tokens", status_code=303)
    return _page(request, user, new={"name": name, "scope": scope, "token": raw})   # rendered here, never put in the (signed, not encrypted) session cookie


@router.post("/settings/tokens/{token_id}/revoke")
def token_revoke(request: Request, token_id: int, user=Depends(auth.require_editor)):
    with db.pool.connection() as conn:
        name = revoke(conn, token_id, user["email"])
    if not name:
        raise HTTPException(404, "No such token")
    flash(request, f"Revoked {name}. Anything using it stops working; create a new token to replace it.")
    return RedirectResponse("/settings/tokens", status_code=303)
