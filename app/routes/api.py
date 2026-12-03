from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from .. import db, auth
from ..web_helpers import _months, _format_settings
from .. import stale, mcp_endpoint

router = APIRouter()


def _etag_matches(header: str | None, etag: str) -> bool:
    if not header:
        return False
    if header.strip() == "*":
        return True
    return any(t.strip().removeprefix("W/") == etag.removeprefix("W/") for t in header.split(","))


@router.get("/api/datasets")
def api_datasets(request: Request, user=Depends(auth.require_dataset_reader)):
    """All datasets as one JSON object. Revalidated with an ETag from the build time, row count and sizes of `datasets`.
    An `mcp` token gets only the MCP allow-list, as MCP serves it (#300)."""
    agent = auth.agent_only(user)
    with db.pool.connection() as conn:
        v = conn.execute("SELECT max(built_at) AS t, count(*) AS n, coalesce(sum(row_count), 0) AS rc FROM datasets").fetchone()
        etag = 'W/"%s-%s-%s%s"' % (v["t"].timestamp() if v["t"] else 0, v["n"], v["rc"], "-mcp" if agent else "")
        headers = {"ETag": etag, "Cache-Control": "private, no-cache"}
        if _etag_matches(request.headers.get("if-none-match"), etag):
            return Response(status_code=304, headers=headers)
        rows = conn.execute("SELECT name, rows FROM datasets ORDER BY name COLLATE \"C\"").fetchall()   # byte order, whatever the locale: a stable body for a checksum
        if agent:
            return JSONResponse({r["name"]: mcp_endpoint.public_rows(conn, r["name"], r["rows"]) for r in rows if r["name"] in mcp_endpoint.DATASETS}, headers=headers)
    return JSONResponse({r["name"]: r["rows"] for r in rows}, headers=headers)


@router.get("/api/dataset/{name}")
def api_dataset(name: str, user=Depends(auth.require_dataset_reader)):
    agent = auth.agent_only(user)
    if agent and name not in mcp_endpoint.DATASETS:
        raise HTTPException(404)   # as for a name that does not exist: an `mcp` token reads the MCP allow-list only
    with db.pool.connection() as conn:
        r = conn.execute("SELECT rows FROM datasets WHERE name=%s", (name,)).fetchone()
        if not r:
            raise HTTPException(404)
        if agent:
            return JSONResponse(mcp_endpoint.public_rows(conn, name, r["rows"]))
    return JSONResponse(r["rows"])


@router.get("/api/status")
def api_status(user=Depends(auth.require_user_api)):
    with db.pool.connection() as conn:
        months = _months(conn)
        last = conn.execute("SELECT started_at, finished_at, ok, summary FROM build_log ORDER BY id DESC LIMIT 1").fetchone()
        hh = db.get_setting(conn, "household", {})
    return {**_format_settings(hh), "months": len(months), "first": months[-1] if months else None, "last": months[0] if months else None, "last_build": last, **stale.stale_status(months)}


@router.get("/healthz")
def healthz():
    with db.pool.connection() as conn:
        last = conn.execute("SELECT ok FROM build_log WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
    # `ok` is liveness only (the Docker HEALTHCHECK marks the container unhealthy on non-200; nothing restarts it, only an exit does); a failed build shows in last_build, never in the status code.
    return {"ok": True, "last_build": "none" if not last else "ok" if last["ok"] else "failed"}
