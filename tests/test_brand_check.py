"""A household's own BRAND_DIR kit is checked at start and when its theme.css changes (#110): one WARNING per problem, never a refusal."""
from __future__ import annotations
import logging, os

import pytest

from conftest import ROOT
from app import brand_check as bc

SHIPPED = ROOT / "app" / "web" / "static" / "brand" / "theme.css"


@pytest.fixture(autouse=True)
def fresh():
    bc._last.update(key=None, problems=[])
    yield
    bc._last.update(key=None, problems=[])


def kit(tmp_path, extra: str = "", name: str = "theme.css"):
    (tmp_path / name).write_text(SHIPPED.read_text() + "\n" + extra)
    return tmp_path


def test_a_faint_border_in_one_mode_is_named_with_its_ratio_and_use(tmp_path):
    kit(tmp_path, ':root[data-theme="light"] { --line-strong: #e8e8e8; }')
    problems = bc.check(bc.read(tmp_path / "theme.css"), "brand: theme.css")
    assert len(problems) == 3 and all(p.startswith("brand: theme.css light: line-strong on surface-") for p in problems)
    assert any(" (< 3.0) for input borders" in p for p in problems)


def test_the_lines_on_a_chart_and_the_grounds_of_a_row_are_checked():
    # #207: a kit's day --chart-axis at 2.89:1 on the chart cards went unflagged, and so did an error in a row being edited
    pairs = {(fg, bg): need for fg, bg, need, _ in bc.PAIRS}
    assert pairs[("chart-axis", "surface-200")] == pairs[("chart-reference", "surface-200")] == pairs[("line-strong", "surface-200")] == bc.GRAPHIC
    assert pairs[("danger", "surface-300")] == pairs[("success", "surface-200")] == bc.TEXT
    assert ("success", "success", 14, "surface-200", bc.TEXT, "'Saved' in a row") in bc.TINTS
    assert ("chart-grid", "surface-200") not in pairs   # a faint guide, not a mark
    problems = bc.check(SHIPPED.read_text() + '\n:root[data-theme="light"] { --chart-axis: #9c947d; --danger: #e06a5c; }')
    assert "theme.css light: chart-axis on surface-200 = 2.89 (< 3.0) for zero lines, axis lines, hover rules" in problems
    assert any(p.startswith("theme.css light: danger on surface-300 = ") and p.endswith("for errors in a row being edited") for p in problems)
    assert all(" light: " in p for p in problems)


def test_the_saved_message_is_checked_on_its_tinted_row_not_on_the_bare_sheet():
    # #207: 'Saved' is drawn in --success on a 14% --success tint over the sheet, which lowers the contrast by about a fifth, so a
    # --success that passes on surface-200 (4.73:1) can still be under 4.5:1 on the row it is shown on
    light = bc.tokens(SHIPPED.read_text(), "light")
    assert round(bc.ratio("#3f7d4c", bc.resolve("surface-200", light)), 2) == 4.73
    assert bc.blend("#ffffff", "#000000", 14) == "#242424" and bc.blend("#17633e", "#fcfaf2", 0) == "#fcfaf2"
    problems = bc.check(SHIPPED.read_text() + '\n:root[data-theme="light"] { --success: #3f7d4c; }')
    assert not any("success on surface-200" in p for p in problems)
    assert "theme.css light: success on 14% success over surface-200 = 3.95 (< 4.5) for 'Saved' in a row" in problems


def test_a_missing_token_and_an_unreadable_value_are_reported_not_raised():
    css = SHIPPED.read_text().replace("--accent-2-text", "--accent-2-txt") + "\n:root { --series-3: color-mix(in srgb, red, blue); }"
    problems = bc.check(css)
    assert "theme.css dark: --accent-2-text is not defined" in problems and "theme.css light: --accent-2-text is not defined" in problems
    assert "theme.css dark: --series-3: could not evaluate color-mix(in srgb, red, blue)" in problems
    assert bc.check(SHIPPED.read_text() + "\n:root { --ink: #ffffff80; }")[-1].endswith("--ink: translucent: its contrast depends on what is behind it")


def test_modern_colour_forms_are_evaluated():
    css = SHIPPED.read_text() + "\n:root { --series-1: oklch(70% 0.15 150); --series-2: hsl(30 90% 60%); --series-4: rgb(120 170 230); --focus: #fc6; }"
    assert not [p for p in bc.check(css) if "could not" in p]


def test_local_imports_are_followed_inside_the_kit_only(tmp_path):
    (tmp_path / "tokens.css").write_text(SHIPPED.read_text())
    (tmp_path.parent / "outside.css").write_text(":root { --ink: #000; }")
    (tmp_path / "theme.css").write_text('@import url("https://fonts.example/x.css");\n@import "tokens.css";\n@import url(../outside.css);\n'
                                        ':root[data-theme="light"] { --line-strong: #e8e8e8; }')
    css = bc.read(tmp_path / "theme.css")
    assert "--surface-100" in css and "fonts.example" not in css and "--ink: #000" not in css
    assert any("line-strong" in p for p in bc.check(css))


def test_check_dir_warns_once_per_change_and_never_raises(tmp_path, caplog):
    assert bc.check_dir(tmp_path) == []   # no theme.css: the shipped theme is used
    kit(tmp_path, ':root[data-theme="light"] { --line-strong: #e8e8e8; }')
    with caplog.at_level(logging.WARNING, logger="ledger.brand"):
        first = bc.check_dir(tmp_path); again = bc.check_dir(tmp_path)
    assert first == again and len([r for r in caplog.records if r.name == "ledger.brand"]) == len(first) == 3
    caplog.clear()
    kit(tmp_path)   # fixed
    os.utime(tmp_path / "theme.css", ns=(1, 10**18))
    with caplog.at_level(logging.INFO, logger="ledger.brand"):
        assert bc.check_dir(tmp_path) == []
    assert any("passes every contrast and motion check" in r.getMessage() for r in caplog.records)
    (tmp_path / "theme.css").write_bytes(b"\xff\xfe not css")
    assert bc.check_dir(tmp_path)[0].startswith("brand: theme.css could not be checked")


def test_serving_theme_css_rechecks_and_settings_shows_the_count(client, monkeypatch, tmp_path, caplog):
    from app.routes import brand
    monkeypatch.setattr(brand, "BRAND_DIR", kit(tmp_path, ':root { --ink-faint: #333; }'))
    with caplog.at_level(logging.WARNING, logger="ledger.brand"):
        assert client.get("/brand/theme.css").status_code == 200
    assert any("ink-faint on surface-100" in r.getMessage() for r in caplog.records)
    page = client.get("/settings").text
    assert 'id="brand-problems"' in page and "Your theme fails 1 check" in page


def test_shipped_theme_shows_no_warning_on_settings(client):
    assert 'id="brand-problems"' not in client.get("/settings").text


def test_status_text_is_checked_on_a_hovered_row():
    # #317 (DS-COLOR-3): a hovered or focused row lays ink at --hover-tint over the panel; status and danger text there is checked on it
    assert {fg for fg, bg, need, _ in bc.HOVERED} == {"danger", "success", "warning", "info"} and all(bg == "surface-200" and need == bc.TEXT for _, bg, need, _ in bc.HOVERED)
    assert not [p for p in bc.check(SHIPPED.read_text()) if "hovered table row" in p]   # the shipped theme passes (lowest about 4.8:1)
    assert bc.hover_pct({}) == bc.hover_pct({"hover-tint": "soft"}) == 6.0 and bc.hover_pct({"hover-tint": "12%"}) == 12.0
    light = bc.tokens(SHIPPED.read_text(), "light")
    ground = bc.resolve("surface-200", light)
    fg = next(c for c in ("#b0473a", "#b4493c", "#b84b3e", "#bc4d40", "#c04f42") if bc.ratio(c, ground) >= 4.5 and bc.ratio(c, bc.blend(bc.resolve("ink", light), ground, 6)) < 4.5)
    problems = bc.check(SHIPPED.read_text() + f'\n:root[data-theme="light"] {{ --danger: {fg}; }}')
    assert not any(p.startswith("theme.css light: danger on surface-200 ") for p in problems)
    assert any(p.startswith("theme.css light: danger on 6% ink over surface-200 = ") and p.endswith("for danger text in a hovered table row") for p in problems)
