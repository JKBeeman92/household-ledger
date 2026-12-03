"""WCAG contrast of the token pairs the app actually draws (issue #15), for the shipped theme in both modes. The pairs and the arithmetic
live in app/brand_check.py, which also checks a household's own BRAND_DIR kit at start (#110), so there is one list of pairs.
Ratios are computed from the theme files themselves, so a theme edit that regresses fails here."""
from __future__ import annotations

import pytest

from conftest import ROOT
from app.brand_check import PAIRS, check, ratio, read, resolve, tokens

THEMES = {"bearings": ROOT / "app" / "web" / "static" / "brand" / "theme.css",
          "red-book (example kit)": ROOT / "examples" / "brand-kits" / "red-book" / "theme.css",
          "war-of-the-ring (example kit)": ROOT / "examples" / "brand-kits" / "war-of-the-ring" / "theme.css"}


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("mode", ["dark", "light"])
def test_token_pairs_meet_wcag(theme, mode):
    toks = tokens(read(THEMES[theme]), mode)
    bad = []
    for fg, bg, need, use in PAIRS:
        r = ratio(resolve(fg, toks), resolve(bg, toks))
        if r < need:
            bad.append(f"{fg} on {bg} = {r:.2f} (< {need}) for {use}")
    assert not bad, f"{theme}/{mode}: " + "; ".join(bad)


@pytest.mark.parametrize("theme", THEMES)
def test_shipped_themes_pass_the_start_up_check(theme):
    # the whole kit, as check_dir reads it: theme.css and, beside it, the custom.css whose keyframes its motion tokens may name
    custom = THEMES[theme].with_name("custom.css")
    assert check(read(THEMES[theme]), custom_css=custom.read_text(encoding="utf-8") if custom.exists() else "") == []


@pytest.mark.parametrize("theme", THEMES)
def test_theme_defines_text_variant_of_accent_2(theme):
    # a theme must define the token in both modes (docs/BRANDING.md); resolve() raises KeyError when it is missing
    for mode in ("dark", "light"):
        resolve("accent-2-text", tokens(read(THEMES[theme]), mode))


def test_ratio_helper():
    assert round(ratio("#000000", "#ffffff"), 1) == 21.0
    assert round(ratio("#777777", "#ffffff"), 2) == 4.48


def _oklab(hex_colour: str, deuteranopia: bool = False):
    """A #rrggbb in Oklab; with `deuteranopia` as a viewer without the green cone sees it (Machado 2009, severity 1)."""
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    if deuteranopia:
        r, g, b = [min(1.0, max(0.0, v)) for v in (.367322 * r + .860646 * g - .227968 * b, .280085 * r + .672501 * g + .047413 * b, -.011820 * r + .042940 * g + .968881 * b)]
    l, m, s = [v ** (1 / 3) for v in (.4122214708 * r + .5363325363 * g + .0514459929 * b, .2119034982 * r + .6806995451 * g + .1073969566 * b,
                                      .0883024619 * r + .2817188376 * g + .6299787005 * b)]
    return (.2104542553 * l + .7936177850 * m - .0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .8086757660 * s)


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_the_sample_households_two_people_are_told_apart_by_anyone(mode):
    """#300 (ux-marketing-10): the two people's chart colours differ in Oklab, and still do for a viewer without the green cone. The sample
    gives Sam a slot of his own (appearance.json); Rosie takes the first free slot from series-3 (dash.colorFor, skip 2)."""
    import json
    given = {a["name"]: a["color"] for a in json.loads((ROOT / "examples" / "sample-household" / "appearance.json").read_text()) if a["dimension"] == "person"}
    toks = tokens(read(THEMES["bearings"]), mode)
    series = {f"series-{i}": resolve(f"series-{i}", toks) for i in range(1, 9)}
    sam = series[given["Sam"]]
    rosie = next(v for k, v in series.items() if k not in given.values() and int(k[-1]) >= 3)   # the first free slot from series-3
    for deut in (False, True):
        a, b = _oklab(rosie, deut), _oklab(sam, deut)
        assert sum((x - y) ** 2 for x, y in zip(a, b)) ** .5 >= .10, (mode, deut, rosie, sam)
