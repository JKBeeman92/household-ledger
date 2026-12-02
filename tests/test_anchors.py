"""#fragment links in a real browser (DS-NAV-6, #207): a link or a form sent to a fragment lands there at a phone's width as at a
desk's, while the current header tab is still brought into view; and the review-instructions preview lands on its result."""
from __future__ import annotations
import json, subprocess

import pytest

from conftest import ROOT
from test_appearance import browser, sample, server   # noqa: F401  (fixtures: the app in a process, the sample loaded)


def run(url: str, **opts) -> dict:
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "anchors_harness.js"), url, json.dumps(opts)], capture_output=True, text=True, timeout=240)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [], out["errors"]
    return out


def landed(w: dict) -> bool:
    """The fragment's element is at the top of the window (a few pixels either side: a late layout shift), or in view with the page
    scrolled as far as it goes (the last thing on a page cannot reach the top); and the current header tab is still in view."""
    top, h = w["top"], w["viewport"]
    return top is not None and -16 <= top and (top < h / 2 or (w["atEnd"] and top < h - 100)) and w["tabShown"]


@browser
@pytest.mark.parametrize("width", [390, 1280])
def test_fragment_links_land_on_their_fragment(sample, width):   # noqa: F811
    s = run(sample, width=width, month="2026-06")
    assert landed(s["upload"]), s["upload"]
    assert s["preview"]["hash"] == "#preview" and landed(s["preview"]), s["preview"]
    assert s["previewHeading"].startswith("Context for")
    assert landed(s["error"]), s["error"]   # the reason there is no context is landed on too
    assert s["previewFocused"] == "preview" and s["errorFocused"] == "preview"   # focus lands with the page, not only the eye
    assert s["errorHeading"] == "This month cannot be previewed"   # names the outcome, not a bare "No preview"
    assert s["resized"]["tabShown"], s["resized"]
    assert "<script" not in s["promptTitle"] and s["promptTitle"].startswith("Review instructions")
    assert s["dirty"] == {"disabled": True, "note": "Save the instructions first: Preview uses the saved ones."}
