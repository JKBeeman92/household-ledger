import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

from .. import brand_check, brand_kit
from ..brand_kit import BRAND_DEFAULT

router = APIRouter()
BRAND_DIR = brand_kit.BRAND_DIR   # tests point this at a temporary kit


def os_theme_css(css: str) -> str:
    """The kit's day tokens as a rule for a light OS with no data-theme set: the page without script (base.html's <noscript>)."""
    day = "".join(body for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)) if sel.strip() == ':root[data-theme="light"]')
    # the marks follow too; this lives here, not in app.css, because with script on night mode under a light OS also has no data-theme
    marks = ":root:not([data-theme]) .mark-day { display: inline-block !important; } :root:not([data-theme]) .mark-night { display: none !important; }"
    return f"@media (prefers-color-scheme: light) {{ :root:not([data-theme]) {{ color-scheme: light; {day.strip()} }} {marks} }}\n"


@router.get("/brand/{path:path}")
def brand(path: str):
    if "/" in path or path.startswith("."):
        raise HTTPException(404)
    if path == "theme-os.css":   # derived from the kit's theme.css, so a kit needs nothing extra
        p = brand_kit.find("theme.css", BRAND_DIR)
        return Response(os_theme_css(p.read_text(encoding="utf-8")) if p else "", media_type="text/css")
    if path == "theme.css":
        brand_check.check_dir(BRAND_DIR)   # a stat per request; the check itself runs only when the file changed (#110)
    if path == "glyphs.svg":   # the default set with the kit's glyphs laid over it by id (docs/DESIGN.md, Glyphs)
        return Response(brand_kit.glyph_sprite(BRAND_DIR), media_type="image/svg+xml")
    p = brand_kit.find(path, BRAND_DIR)   # a missing mark cut falls back to the kit's nearest mark before the shipped one
    if p:
        return FileResponse(p)
    if path == "custom.css":
        return Response("/* no custom.css in BRAND_DIR */", media_type="text/css")
    raise HTTPException(404)
