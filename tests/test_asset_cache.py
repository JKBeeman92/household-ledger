"""Static and brand assets across an upgrade (eng-frontend-2): every /static URL a template writes carries the app version and may be cached
for good; /brand/* (a mounted kit can change without a version bump) is revalidated through a validator, generated files included."""
from __future__ import annotations
import re

from conftest import ROOT
from app.web_helpers import static_url

TEMPLATES = ROOT / "app" / "web" / "templates"
STATIC = ROOT / "app" / "web" / "static"


def test_no_template_references_an_unversioned_static_asset():
    # any literal /static/ path, quoted or not, in every template (checkin/ partials included) and in the shipped JS and CSS, which
    # would build or load an unversioned URL; static_url('file') writes none, so the text itself is the regression
    files = [*TEMPLATES.rglob("*.html"), *(p for p in STATIC.rglob("*") if p.suffix in (".js", ".css") and "vendor" not in p.parts)]
    bad = [f"{p.relative_to(ROOT)}: {m}" for p in files for m in re.findall(r"/static/[^\s\"'`)]*", p.read_text(encoding="utf-8"))]
    assert bad == [], "write static assets with {{ static_url('file') }}"


def test_static_url_carries_the_version():
    assert re.fullmatch(r"/static/app\.css\?v=\S+", static_url("app.css"))


def test_versioned_static_is_immutable_and_plain_is_revalidated(client):
    r = client.get(static_url("app.css"))
    assert r.status_code == 200 and "immutable" in r.headers["cache-control"] and "max-age=31536000" in r.headers["cache-control"]
    assert client.get("/static/app.css").headers["cache-control"] == "no-cache"
    assert client.get(static_url("app.css"), headers={"if-none-match": r.headers["etag"]}).status_code == 304


def test_pages_use_versioned_assets(client):
    html = client.get("/settings").text
    assert "/static/app.css?v=" in html and "/static/settings.js?v=" in html


def test_brand_files_revalidate_with_a_validator(client):
    for path in ("theme.css", "custom.css", "glyphs.svg", "theme-os.css", "mark.svg"):
        r = client.get(f"/brand/{path}")
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache" and r.headers.get("etag"), path
        again = client.get(f"/brand/{path}", headers={"if-none-match": r.headers["etag"]})
        assert again.status_code == 304, path
