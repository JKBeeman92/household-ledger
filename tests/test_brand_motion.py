"""A kit's motion (docs/BRANDING.md, "Motion: tune, replace or mute it"): brand_check.check_motion reads the motion tokens from theme.css
and custom.css and the kit's own keyframes, and names each problem in the same form as a contrast line; check() and check_dir() run it
with the contrast checks, so the start-up log and the Settings page carry both. A token the kit leaves out is never a problem."""
from __future__ import annotations
import logging, os

import pytest

from conftest import ROOT
from app import brand_check as bc

SHIPPED = ROOT / "app" / "web" / "static" / "brand" / "theme.css"
KITS = {"bearings": ROOT / "app" / "web" / "static" / "brand", "red-book": ROOT / "examples" / "brand-kits" / "red-book",
        "war-of-the-ring": ROOT / "examples" / "brand-kits" / "war-of-the-ring"}


@pytest.fixture(autouse=True)
def fresh():
    bc._last.update(key=None, problems=[])
    yield
    bc._last.update(key=None, problems=[])


def motion(night: str = "", custom: str = "", day: str = "") -> list[str]:
    css = f":root {{ --ink: #fff; {night} }}\n" + (f':root[data-theme="light"] {{ {day} }}' if day else "")
    return bc.check_motion(css, custom)


@pytest.mark.parametrize("name", KITS)
def test_the_shipped_kits_motion_is_clean(name):
    d = KITS[name]
    custom = (d / "custom.css").read_text(encoding="utf-8") if (d / "custom.css").exists() else ""
    assert bc.check_motion(bc.read(d / "theme.css"), custom) == []
    assert bc.check(bc.read(d / "theme.css"), "theme.css", custom) == []


def test_example_kits_bring_their_own_motion():
    # Red Book: a book does not drift, and its entrances settle like ink; War of the Ring smoulders by night and stands still by day
    rb = bc.read(KITS["red-book"] / "theme.css")
    assert bc.resolve("ambient-backdrop", bc.tokens(rb, "dark")) == bc.resolve("ambient-mark", bc.tokens(rb, "light")) == "none"
    assert "@keyframes app-in" in (KITS["red-book"] / "custom.css").read_text(encoding="utf-8")
    wr = bc.read(KITS["war-of-the-ring"] / "theme.css")
    assert bc.resolve("ambient-backdrop", bc.tokens(wr, "dark")) == "wr-ember" and bc.resolve("ambient-count", bc.tokens(wr, "dark")) == "infinite"
    assert bc.resolve("ambient-backdrop", bc.tokens(wr, "light")) == bc.resolve("ambient-mark", bc.tokens(wr, "light")) == "none"
    assert "@keyframes wr-ember" in (KITS["war-of-the-ring"] / "custom.css").read_text(encoding="utf-8")
    assert motion("--ambient-backdrop: wr-ember;")[0].endswith("no @keyframes wr-ember in theme.css or custom.css")   # the name needs its keyframes


def test_a_missing_token_gives_no_line():
    assert motion() == [] and bc.check_motion("") == []


@pytest.mark.parametrize("decls, line", [
    ("--dur: 220;", "theme.css dark: --dur = 220: a time needs ms or s"),
    ("--rise: 0;", "theme.css dark: --rise = 0: a distance needs px"),
    ("--hover-tint: .06;", "theme.css dark: --hover-tint = .06: a share needs %"),
    ("--motion-scale: 1x;", "theme.css dark: --motion-scale = 1x: a plain number, with no unit"),
    ("--dur-fast: 400ms; --dur-slow: 300ms;", "theme.css dark: --dur-fast 400ms is longer than --dur-slow 300ms"),
    ("--dur-hover: .4s; --dur-slow: 300ms;", "theme.css dark: --dur-hover .4s is longer than --dur-slow 300ms"),
    ("--dur-slow: 800ms;", "theme.css dark: --dur-slow = 800ms (outside at most 500ms)"),
    ("--dur-ambient: 4s;", "theme.css dark: --dur-ambient = 4s (outside at least 8s)"),
    ("--dur-busy: 200ms;", "theme.css dark: --dur-busy = 200ms (outside 0.8s–3s)"),
    ("--stagger: 90ms;", "theme.css dark: --stagger = 90ms (outside 0–50ms)"),
    ("--hover-lift: 8px;", "theme.css dark: --hover-lift = 8px (outside 0–4px)"),
    ("--press-scale: .8;", "theme.css dark: --press-scale = .8 (outside .94–1)"),
    ("--hover-dim: 0;", "theme.css dark: --hover-dim = 0 (outside .3–1)"),
    ("--hover-tint: 30%;", "theme.css dark: --hover-tint = 30% (outside 0–12%)"),
    ("--ambient-count: 0;", "theme.css dark: --ambient-count = 0: a whole number of cycles, 1 or more, or infinite"),
    ("--ambient-mark: wr-glow;", "theme.css dark: --ambient-mark = wr-glow: no @keyframes wr-glow in theme.css or custom.css"),
    ("--ambient-busy: url(x);", "theme.css dark: --ambient-busy = url(x): the name of a @keyframes, or none"),
])
def test_each_check_names_its_token(decls, line):
    problems = motion(decls)
    assert problems[0] == line and problems[1] == line.replace(" dark:", " light:"), problems   # night, then day inherits it
    assert len(problems) == 2, problems


def test_good_values_pass():
    assert motion("--dur-fast: 100ms; --dur: .2s; --dur-slow: 300ms; --dur-hover: var(--dur-fast); --stagger: 0ms; --rise: 0px; "
                  "--hover-lift: 4px; --press-scale: 1; --hover-tint: 12%; --hover-dim: .3; --motion-scale: 0; --dur-ambient: 8s; "
                  "--ambient-count: infinite; --dur-busy: 3s; --ambient-backdrop: none; --ambient-mark: bl-sway; --ambient-busy: bl-sweep;") == []


def test_the_ambient_floor_holds_after_motion_scale():
    # a cycle the viewer sees is --dur-ambient times --motion-scale: 24s at .25 is 6s, under DS-MOTION-3's 8s
    assert motion("--motion-scale: .25;") == ["theme.css dark: --dur-ambient 24s times --motion-scale .25 = 6s (a cycle needs at least 8s)",
                                              "theme.css light: --dur-ambient 24s times --motion-scale .25 = 6s (a cycle needs at least 8s)"]
    assert motion("--motion-scale: .5; --dur-ambient: 10s;")[0] == "theme.css dark: --dur-ambient 10s times --motion-scale .5 = 5s (a cycle needs at least 8s)"
    assert motion("--motion-scale: .5; --dur-ambient: 16s;") == motion("--motion-scale: 0;") == motion("--motion-scale: .8;") == []


def test_one_mode_alone_is_named():
    assert motion(day="--hover-dim: 0;") == ["theme.css light: --hover-dim = 0 (outside .3–1)"]


def test_kit_keyframes_move_only_transform_and_opacity():
    assert motion(custom="@keyframes glow { from { filter: blur(2px); opacity: 0; } to { box-shadow: 0 0 4px red; } }") == \
        ["theme.css: @keyframes glow in custom.css moves box-shadow, filter; a kit's keyframes move only transform and opacity"]
    assert motion(custom="@keyframes ok { 0%, 100% { transform: none; opacity: 1; animation-timing-function: ease-in; } 50% { opacity: .8; } }") == []
    # a keyframe a kit defines may be named by an ambient token, in theme.css or custom.css, and custom.css may set the token too
    assert motion("--ambient-mark: wobble;", "@keyframes wobble { 50% { transform: rotate(2deg); } }") == []
    assert motion(custom=":root { --ambient-mark: wobble; --dur-ambient: 2s; } @keyframes wobble { 50% { transform: rotate(2deg); } }") == \
        ["theme.css dark: --dur-ambient = 2s (outside at least 8s)", "theme.css light: --dur-ambient = 2s (outside at least 8s)"]


def test_check_runs_the_motion_checks_after_contrast():
    css = SHIPPED.read_text() + "\n:root { --ink-faint: #333; --dur-ambient: 4s; }"
    problems = bc.check(css)
    assert problems[0].startswith("theme.css dark: ink-faint on surface-100") and problems[-1] == "theme.css light: --dur-ambient = 4s (outside at least 8s)"
    assert bc.check(SHIPPED.read_text(), custom_css="@keyframes app-in { from { filter: blur(1px); } }") == \
        ["theme.css: @keyframes app-in in custom.css moves filter; a kit's keyframes move only transform and opacity"]


def test_check_dir_reads_custom_css_and_rechecks_when_it_changes(tmp_path, caplog):
    (tmp_path / "theme.css").write_text(SHIPPED.read_text())
    assert bc.check_dir(tmp_path) == []
    (tmp_path / "custom.css").write_text("@keyframes app-in { from { filter: blur(1px); } }")
    with caplog.at_level(logging.WARNING, logger="ledger.brand"):
        problems = bc.check_dir(tmp_path)
    assert problems == ["brand: theme.css: @keyframes app-in in custom.css moves filter; a kit's keyframes move only transform and opacity"]
    assert [r.getMessage() for r in caplog.records if r.name == "ledger.brand"] == problems
    (tmp_path / "custom.css").write_text("@keyframes app-in { from { opacity: 0; } }")
    os.utime(tmp_path / "custom.css", ns=(1, 10**18))
    assert bc.check_dir(tmp_path) == []
    # a custom.css with no theme.css dresses Bearings: its motion is still checked
    (tmp_path / "theme.css").unlink()
    (tmp_path / "custom.css").write_text(":root { --dur-busy: 9s; }")
    assert bc.check_dir(tmp_path) == ["brand: custom.css dark: --dur-busy = 9s (outside 0.8s–3s)", "brand: custom.css light: --dur-busy = 9s (outside 0.8s–3s)"]
    (tmp_path / "custom.css").write_bytes(b"\xff\xfe not css")   # the file that could not be read is the one named
    (tmp_path / "theme.css").write_text(SHIPPED.read_text())
    assert bc.check_dir(tmp_path)[0].startswith("brand: custom.css could not be checked")
    (tmp_path / "custom.css").unlink()
    assert bc.check_dir(tmp_path) == []
