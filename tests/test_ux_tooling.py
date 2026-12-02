"""The UX review's own tooling (.claude/workflows/ux-shots.js, AGENTS.md "UX review"): a check that misreads a colour sends the critics
after a finding that is not there, or hides one that is."""
import json, shutil, subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _node_playwright() -> bool:
    return shutil.which("node") is not None and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _node_playwright(), reason="node with playwright is not installed")
def test_contrast_check_reads_every_colour_syntax_the_browser_computes():
    """Chromium computes a color-mix() ground as color(srgb 0..1). Reading its digits as 0..255 made the pressed segments of #297
    (ink on a 14% accent tint, 12.8:1) read 1.24:1. The check now judges colours as the browser paints them, in any syntax.
    A ratio is only reported below the bar, so a passing pair reads None; a failing one must carry its true ratio."""
    cases = [
        ["pressed-seg", "rgb(15, 29, 51)", "color(srgb 0.86251 0.883765 0.89302)"],   # #297's false 1.24:1, truly 12.8:1
        ["mixed-ground", "rgb(15, 29, 51)", "color-mix(in srgb, #174a8c 14%, #fcfaf2)"],
        ["plain-rgb", "rgb(15, 29, 51)", "rgb(252, 250, 242)"],
        ["srgb-low", "color(srgb 0.6 0.6 0.6)", "color(srgb 0.7 0.7 0.7)"],          # 1.35:1 by hand
        ["oklch-low", "oklch(0.75 0 0)", "oklch(0.85 0 0)"],
        ["rgb-low", "rgb(153, 153, 153)", "rgb(179, 179, 179)"],                    # the same greys as srgb-low, written as bytes
    ]
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "ux_shots_contrast_harness.js"),
                        json.dumps({"shots": str(ROOT / ".claude" / "workflows" / "ux-shots.js"), "cases": cases})],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    ratio = json.loads(p.stdout)["ratio"]
    assert ratio["pressed-seg"] is None and ratio["mixed-ground"] is None and ratio["plain-rgb"] is None, ratio
    assert ratio["srgb-low"] == pytest.approx(1.35, abs=0.02) and ratio["srgb-low"] == pytest.approx(ratio["rgb-low"], abs=0.02), ratio
    assert ratio["oklch-low"] is not None and 1.2 < ratio["oklch-low"] < 1.6, ratio
