"""The parts of docs/DESIGN.md a machine can check: tokens only in the app's own styles (DS-TOKEN-1, DS-TOKEN-2), the files a kit
supplies and what each falls back to (section 7), glyphs replaced by id (DS-GLYPH-3), and the flourish words (DS-WORD-2).
What needs an eye is left to the ux-critique workflow (AGENTS.md, "UX review")."""
from __future__ import annotations
from app.web_helpers import static_url
import json, re

import pytest

from conftest import ROOT, make_client
from app import brand_kit

WEB = ROOT / "app" / "web"
OWN = [WEB / "static" / "app.css", *sorted((WEB / "static").glob("*.js")), *sorted((WEB / "templates").rglob("*.html"))]
KITS = {"bearings": WEB / "static" / "brand", "red-book": ROOT / "examples" / "brand-kits" / "red-book",
        "war-of-the-ring": ROOT / "examples" / "brand-kits" / "war-of-the-ring"}
GLYPH_IDS = {"dashboard", "check-in", "close-month", "reviews", "settings", "day", "night", "motion", "motion-calm", "motion-still", "sign-out", "savings-rate", "net-worth", "emergency-fund"}


@pytest.mark.parametrize("path", OWN, ids=lambda p: p.name)
def test_no_colour_typeface_or_alias_is_typed_into_the_app(path):
    text = re.sub(r"&#\w+;", "", path.read_text(encoding="utf-8"))
    assert not re.findall(r"#[0-9a-fA-F]{6}\b|:\s*#[0-9a-fA-F]{3}\b|\brgba?\(|\bhsla?\(", text), "a colour is typed here; use a token (DS-TOKEN-1)"
    assert not re.findall(r"--(?:cds|color)-[\w-]+|--font-anthropic|--brand[01]\b", text), "an alias for a contract token (DS-TOKEN-2)"
    assert not re.findall(r"font-family:\s*[\"'A-Z]", text), "a typeface is named here; use --font-display, --font-sans or --font-mono (DS-TOKEN-1)"


def _app_css_rules():
    """app.css without its :where(:root) fallbacks, which are the one place a size is typed (section 3, Type)."""
    return re.sub(r":where\(:root\)\s*\{[^}]*\}", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), count=1)


def test_app_css_sets_no_font_size_of_its_own():
    typed = re.findall(r"font-size:\s*[\d.]+(?:px|em|rem|%|ex|ch)\b", _app_css_rules())
    assert not typed, f"sizes come from --text-* (DS-TYPE-1): {typed}"


def test_app_css_fallback_scale_is_the_documented_one():
    """A kit written before the type tokens gets the scale docs/DESIGN.md documents, not one of its own (DS-TYPE-1)."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    fallback = dict(re.findall(r"--(text-[a-z]+):\s*(\d+)px", re.search(r":where\(:root\)\s*\{([^}]*)\}", css).group(1)))
    design = (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")
    documented = dict(re.findall(r"`--(text-[a-z]+)` (\d+)", design.split("### Type", 1)[1].split("###", 1)[0]))
    assert documented and fallback == documented
    shipped = (KITS["bearings"] / "theme.css").read_text(encoding="utf-8")
    assert re.search(r"--tracking-caps:\s*([.\d]+em)", css).group(1) == re.search(r"--tracking-caps:\s*([.\d]+em)", shipped).group(1)


def test_app_css_strong_weight_and_gutter_come_from_tokens():
    rules = _app_css_rules()
    assert not re.findall(r"font-weight:\s*600\b", rules), "a strong weight is var(--weight-strong), so a kit can set it"
    assert ".shell {" in rules and "max(var(--space-4), env(safe-area-inset-left" in rules and "max(var(--space-4), env(safe-area-inset-right" in rules, \
        "the page gutter is --space-4 (DS-SPACE-1)"


def test_default_glyph_set_is_the_documented_one():
    ids = set(re.findall(r'<symbol id="([\w-]+)"', (WEB / "static" / "glyphs.svg").read_text(encoding="utf-8")))
    assert ids == GLYPH_IDS
    listed = re.search(r"Ids: `([^`]+)`", (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")).group(1).split()
    assert set(listed) == GLYPH_IDS   # the list in the design system is the list in the file


@pytest.mark.parametrize("kit", KITS)
def test_a_kit_only_replaces_glyphs_and_words_that_exist(kit):
    d = KITS[kit]
    if (d / "glyphs.svg").is_file():
        assert set(re.findall(r'<symbol id="([\w-]+)"', (d / "glyphs.svg").read_text(encoding="utf-8"))) <= GLYPH_IDS
    if (d / "words.json").is_file():
        assert set(json.loads((d / "words.json").read_text(encoding="utf-8"))) <= set(brand_kit.WORDS)


def test_glyphs_merge_by_id_and_fall_back(tmp_path):
    (tmp_path / "theme.css").write_text(":root{}")
    plain = brand_kit.glyph_sprite(tmp_path)   # its own kit, no glyphs.svg: the plain set, not Bearings' chart symbols
    assert plain.count("<symbol") == len(GLYPH_IDS) and 'id="check-in"' in plain
    (tmp_path / "glyphs.svg").write_text('<svg><symbol id="check-in" viewBox="0 0 24 24"><path d="M1 1h22"/></symbol><symbol id="not-a-page"><path d="M0 0"/></symbol></svg>')
    brand_kit._cache.clear()
    merged = brand_kit.glyph_sprite(tmp_path)
    assert 'd="M1 1h22"' in merged and "not-a-page" not in merged and merged.count("<symbol") == len(GLYPH_IDS)
    brand_kit._cache.clear()
    assert brand_kit.glyph_sprite(tmp_path / "missing") == brand_kit.glyph_sprite(brand_kit.BRAND_DEFAULT)   # no kit: Bearings' own


def test_words_fall_back_and_ignore_what_is_not_a_flourish(tmp_path):
    brand_kit._cache.clear()
    assert brand_kit.words(tmp_path / "missing")["checkin_eyebrow"] == "Position at month's end"   # no kit: Bearings' words
    (tmp_path / "theme.css").write_text(":root{}")
    assert brand_kit.words(tmp_path) == brand_kit.WORDS   # its own kit, no words.json: the plain words
    (tmp_path / "words.json").write_text(json.dumps({"name": "The Red Book", "close_button": "Seal the month", "tagline": ""}))
    brand_kit._cache.clear()
    w = brand_kit.words(tmp_path)
    assert w["name"] == "The Red Book" and "close_button" not in w and w["tagline"] == brand_kit.WORDS["tagline"]
    (tmp_path / "words.json").write_text("{not json")
    brand_kit._cache.clear()
    assert brand_kit.words(tmp_path) == brand_kit.WORDS


def test_a_missing_mark_cut_falls_back_to_the_kits_own_mark(tmp_path):
    (tmp_path / "mark.svg").write_text("<svg/>")
    for cut in ("mark-small.svg", "mark-dark.svg", "mark-small-dark.svg"):
        assert brand_kit.find(cut, tmp_path) == tmp_path / "mark.svg"
    (tmp_path / "mark-small.svg").write_text("<svg/>")
    assert brand_kit.find("mark-small-dark.svg", tmp_path) == tmp_path / "mark-small.svg"
    assert brand_kit.find("mark-small.svg", tmp_path / "missing") == brand_kit.BRAND_DEFAULT / "mark-small.svg"
    assert brand_kit.find("nothing.svg", tmp_path) is None


def test_the_shell_draws_the_system(client):
    page = client.get("/").text
    assert 'class="admin"' in page and "/brand/glyphs.svg#settings" in page and "/brand/mark-small.svg" in page
    assert page.index('class="admin"') < page.index('aria-label="Pages"')   # administration is apart from the monthly tabs (DS-NAV-2)
    sprite = client.get("/brand/glyphs.svg")
    assert sprite.status_code == 200 and sprite.headers["content-type"].startswith("image/svg+xml") and sprite.text.count("<symbol") == len(GLYPH_IDS)
    assert client.get("/brand/mark-small-dark.svg").status_code == 200 and client.get("/brand/words.json").status_code == 200


def test_a_page_that_does_not_exist_keeps_the_header_and_a_way_back(client):
    page = client.get("/no-such-page", headers={"accept": "text/html"})   # DS-ERROR-1
    assert page.status_code == 404 and "That page does not exist" in page.text and 'aria-label="Pages"' in page.text and 'href="/"' in page.text
    api = client.get("/no-such-page", headers={"accept": "application/json"})
    assert api.status_code == 404 and api.json() == {"detail": "Not Found"}


def test_every_page_has_a_main_landmark_and_a_skip_link_first(client):
    page = client.get("/").text   # DS-A11Y-4
    assert page.count("<main") == 1 and page.index('class="skip"') < page.index('class="topbar"')
    assert "Switch to day mode" in page and "Switch between day and night" not in page   # DS-NAV-3


def test_the_skip_link_is_a_phone_sized_target():
    """The 1.0.0 UX re-check (207-57, 255-95): with the keyboard on it the skip link measured 43.19 px tall at 390 px (DS-LAYOUT-2)."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    rule = re.search(r"^\.skip \{([^}]*)\}", css, re.M).group(1)
    assert "min-height: 44px" in rule and "box-sizing: border-box" in rule and "display: inline-flex" in rule


def test_the_phone_header_is_two_rows_and_every_admin_button_keeps_its_name(client):
    """207-56: on a phone the admin buttons show their glyph alone and share the wordmark's row, and the household's name is left out
    (DS-NAV-2), which DS-BRAND-1 allows because the dashboard's eyebrow names the household. The label stays in the button, hidden
    only to the eye, so it is still the control's name (DS-GLYPH-2)."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    phone = next(b for b in re.findall(r"@media \(max-width: 600px\) \{\n(.*?)\n\}", css, re.S) if ".topbar" in b)
    lbl = re.search(r"\.topbar \.admin \.btn \.lbl \{([^}]*)\}", phone).group(1)
    assert "position: absolute" in lbl and "clip: rect(0 0 0 0)" in lbl and "display: none" not in lbl   # hidden to the eye, not to a screen reader
    assert re.search(r"\.topbar \.household \{ display: none; \}", phone)
    assert re.search(r"\.topbar \{ margin-bottom: var\(--space-4\); \}", phone) and re.search(r"\.shell \{ padding-top: var\(--space-2\); \}", phone)
    page = client.get("/").text
    admin = page[page.index('class="admin"'):page.index('aria-label="Pages"')]
    for label in ("Settings", "Day", "Night"):
        assert f'<span class="lbl">{label}</span>' in admin
    assert '<span class="lbl"><span class="m-lively">Lively</span>' in admin   # the motion switch: its label is one .lbl too
    # every glyph has its label beside it; the motion switch has a glyph for each setting, each with its word in the one .lbl
    motion = re.findall(r'<svg class="glyph (m-\w+)"', admin)
    assert motion == ["m-lively", "m-calm", "m-still"] and all(f'<span class="{m}">' in admin for m in motion)
    assert admin.count("<svg") - len(motion) == admin.count('class="lbl"') - 1
    design = (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")
    brand = re.search(r"- \*\*DS-BRAND-1\*\* (.*?)\n- \*\*", design, re.S).group(1)
    assert "On a phone" in brand and "DS-NAV-2" in brand   # the rule that asks for the name allows the phone header to leave it out
    assert re.search(r'<p class="eyebrow">[^<]*(?:\{% if household\.name %\}<span class="hh-name">)?[^<]*\{\{ household\.name\b', (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8"))


def test_the_footer_does_not_repeat_the_header(client, reset_db):
    """207-55: the shell footer carries the kit's footer words only, not the household's name, the app's name or the provenance the
    dashboard's own footnote gives; the dashboard shows its footnote and not the shell's (DS-NAV-7)."""
    footer = json.loads((WEB / "static" / "brand" / "words.json").read_text(encoding="utf-8"))["footer"]
    for path in ("/settings", "/upload", "/reviews"):   # /checkin goes to the dashboard on an empty install
        page = client.get(path).text
        foot = [re.sub(r' · <a href="/suggest">Suggest a feature</a>$', '', f) for f in re.findall(r'<p class="foot">(.*?)</p>', page)]
        assert foot == [footer], path   # the kit's words, and only the Suggest a feature link beside them (#256)
    dash = client.get("/").text
    assert dash.count('class="foot"') == 1 and footer not in dash and "built from your budget tool's exports" not in dash


def test_dashboard_charts_draw_fixes_courses_and_waypoints():
    """DS-CHART-1, 2, 3 (#191): line charts are fixes on a track (HL.fixes), goals are waypoints in --accent-2 (HL.waypoints); no chart
    draws a filled area or a dashed reference line of its own any more."""
    page = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
    assert "const fixes = (svg, pts, col" in page and "const wpMarker = (svg, x1, cx, grp)" in page and "const waypoints = (svg, x1, x2, items, el)" in page and "var(--accent-2)" in page
    assert "d3.area()" not in page and "stroke-dasharray', '5 4'" not in page and "url(#hl-inc)" not in page
    for chart in ("monthly", "goal-lines", "ef-lines", "dti-lines", "nw-chart"):
        start = page.index(f"dash.draw('{chart}'"); body = page[start:page.index("\ndash.draw(", start + 10)]
        assert "HL.fixes(" in body, chart


def test_templates_set_no_inline_style_except_a_custom_property_that_carries_data():
    """DS-SPACE-1: a page spaces itself with the classes in app.css; the dashboard's styles live there too (#191), and it has no <style> block."""
    bad = {}
    assert "<style" not in (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    for path in sorted((WEB / "templates").rglob("*.html")):
        found = [m for m in re.findall(r'style="([^"]*)"', path.read_text(encoding="utf-8")) if not m.startswith("--")]
        if found:
            bad[path.name] = found
    assert not bad, f"inline style: use a class from app.css (DS-SPACE-1): {bad}"


def test_dashboard_sheets_stamps_glyphs_and_accent_2():
    """#191: chart cards are sheets and tiles stay flat (DS-SHEET-1, 2), verdicts are stamps (DS-STATUS-1), the figure glyphs are placed
    and hidden from assistive technology (DS-GLYPH-1, 2), and --accent-2 marks only destinations (DS-COLOR-2)."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    page = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    assert re.search(r"\.hl \.card:not\(\.tile\) \{ border: 2px solid var\(--ink\); box-shadow: inset", css)
    assert not re.search(r"\.hl \.chip[ .:{,]", css) and "border-radius: 999px" not in css   # no round pill left
    assert "HL.stamp" in page and "'status-chip'" in page and "className = 'chip" not in page
    for g in ("savings-rate", "net-worth", "emergency-fund"):
        assert f"glyph('{g}')" in page, g
    dash_css = css[css.index("The dashboard page (#dash-root.hl)"):]
    lines = [ln for ln in dash_css.splitlines() if "--accent-2" in ln and not ln.lstrip().startswith("/*")]
    assert all(".key-mark.wp" in ln or ".eyebrow" in ln for ln in lines), lines   # destinations (the waypoint key) and eyebrows only


def test_the_spacing_classes_the_pages_use_are_built_from_tokens():
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    for cls in ("mt-0", "mt-2", "mt-3", "mt-4", "mb-0", "mb-2", "mb-3", "ml-2", "ml-4", "m-0", "measure", "page-title", "edge", "edge-note", "filterbox", "err"):
        assert re.search(rf"\.{cls}\b[^{{]*{{", css), cls
    assert re.search(r"\.measure\s*{\s*max-width:\s*75ch", css)   # DS-TYPE-4
    used = set()
    for path in (WEB / "templates").rglob("*.html"):
        for c in re.findall(r'class="([^"{}]*)"', path.read_text(encoding="utf-8")):
            used |= {x for x in c.split() if re.fullmatch(r"m[tbl]?-\d", x)}
    assert used <= {"mt-0", "mt-2", "mt-3", "mt-4", "mb-0", "mb-2", "mb-3", "ml-2", "ml-4", "m-0"}, used   # no class the stylesheet lacks


def test_no_route_flashes_not_saved_with_a_dash():
    for path in sorted((ROOT / "app" / "routes").glob("*.py")):
        assert "Not saved —" not in path.read_text(encoding="utf-8"), f"{path.name}: write \"Not saved: …\""


def _css_rules(css):
    """(selector, declarations) for every innermost rule of a stylesheet, comments stripped; an @media's rules come out bare."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(s.strip(), d) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


def _motion_decls(css):
    """(selector, property, value) for every animation* and transition* declaration."""
    return [(s, p, v.strip()) for s, d in _css_rules(css) for p, v in re.findall(r"(?:^|;)\s*((?:animation|transition)[\w-]*)\s*:\s*([^;]*)", d)]


def _top_level(text):
    """A selector list or a transition list, split at its own commas (not those inside :is() or var())."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            parts.append(cur.strip()); cur = ""
        else:
            cur += ch
    return [*parts, cur.strip()]


_STILL_GATES = (':root[data-motion="still"] *', ":root:not([data-motion]) *")
_MOTION_GATES = (':root[data-motion="lively"]', ':root:not([data-motion="still"])')
_TYPED_TIME = re.compile(r"(?<![\w.-])\d*\.?\d+m?s\b")


def test_motion_reads_tokens_and_a_missing_goal_figure_has_no_verdict():
    """DS-MOTION-1, DS-MOTION-5: every duration and delay is a token (times --motion-scale), never a typed ms, in app.css and in
    script, so no animation outlasts --dur-slow and a kit can tune or mute them all. And a gauge whose figure or goal is null is
    not drawn as on track: Number(null) is 0."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    typed = [(s, p, v) for s, p, v in _motion_decls(css) if _TYPED_TIME.search(v) and not s.startswith(_STILL_GATES)]
    assert not typed, f"a typed time; use --t-fast, --t, --t-slow, --t-hover or --t-stagger: {typed}"
    for path in OWN[1:]:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"animation-?delay|animationDelay|\.style\.transition|['\"]transition['\"]", text, re.I), \
            f"{path.name}: a delay or transition set in script; set --i and let app.css step it by --stagger"
    dash = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    assert "x == null || x === '' ? NaN : Number(x)" in dash


def test_one_motion_switch():
    """DS-MOTION-2: <html data-motion> is the one switch. Under still nothing animates or transitions, whatever a kit says; with no
    script, the OS's reduced motion alone decides; every animation and transition sits behind the switch."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    assert css.count("prefers-reduced-motion") == 1, "one query: the no-script belt; the head script turns it into data-motion"
    belt = re.search(r"@media \(prefers-reduced-motion: reduce\) \{\s*([^{}]+)\{([^{}]*)\}", css)
    assert belt and belt.group(1).strip().startswith(":root:not([data-motion]) *")
    assert "animation: none !important" in belt.group(2) and "transition: none !important" in belt.group(2)
    still = [d for s, d in _css_rules(css) if s.startswith(_STILL_GATES[0])]
    assert len(still) == 1 and "animation: none !important" in still[0] and "transition: none !important" in still[0]
    assert ':root[data-motion="still"] *::before' in css and ':root[data-motion="still"] *::after' in css
    # both gates sit in a cascade layer, so a kit's unlayered !important rule (an id selector included) cannot outrank them
    layer = re.search(r"@layer motion-gate \{(.*?)\n\}\n", css, flags=re.S)
    assert layer and ':root[data-motion="still"] *' in layer.group(1) and "@media (prefers-reduced-motion: reduce)" in layer.group(1)
    assert css.count("@layer") == 1, "one layer, the gates'; everything else stays unlayered so a kit can restyle it"
    for s, p, v in _motion_decls(css):
        if v.startswith("none"):
            continue
        assert all(part.startswith(_MOTION_GATES) for part in _top_level(s)), f"motion outside the switch: {s} {{ {p}: {v} }}"
    # ambient loops only on the surfaces DS-MOTION-3 names, and the dead source-state rules stay gone
    ambient = re.compile(r"\.login::before|\.mark\b|\.wordmark|#build-panel|#review-job|#gen-wait|aria-busy")
    for s, p, v in _motion_decls(css):
        if "infinite" in v or "var(--ambient-" in v:
            assert ambient.search(s), f"an ambient loop off the DS-MOTION-3 surfaces: {s}"
    assert "data-dash-source-state" not in css


def test_animated_properties_are_cheap():
    """DS-MOTION-5: only transform and opacity travel (a chart's wipe may clip); colours may fade; filter and box-shadow never animate."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    frames = re.findall(r"@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}", css)
    assert {"app-in", "hl-in", "hl-grow-y", "hl-wipe"} <= {n for n, _ in frames}
    for name, body in frames:
        props = set(re.findall(r"([\w-]+)\s*:", body))
        assert props <= ({"transform", "opacity", "clip-path"} if name == "hl-wipe" else {"transform", "opacity"}), (name, props)
    ok = {"opacity", "transform", "color", "background-color", "border-color", "text-decoration-thickness", "text-underline-offset", "display", "overlay"}
    for s, p, v in _motion_decls(css):
        if p in ("transition", "transition-property") and not v.startswith("none"):
            names = {part.split()[0] for part in _top_level(v)}
            assert names <= ok, f"{s}: transitions {names - ok}"
    assert not re.search(r"filter\s*:\s*(?:brightness|saturate)", css), "a hover dims its neighbours by opacity (--hover-dim), never a filter"


def test_motion_defaults_match_design_md():
    """A kit written before the motion tokens gets the values docs/DESIGN.md documents (DS-MOTION-1)."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    fallback = dict(re.findall(r"--([\w-]+):\s*([^;]+);", re.search(r":where\(:root\)\s*\{([^}]*)\}", css).group(1)))
    design = (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")
    para = design[design.index("Motion `--dur-fast`"):].split("\n\n", 1)[0]
    documented = {k: n + (u or "") for k, n, u in re.findall(r"`--([\w-]+)`\s*\(?(\.?\d[\d.]*)\s*(ms|px|%|s\b)?", para)}
    assert set(documented) == {"dur-fast", "dur", "dur-slow", "motion-scale", "stagger", "rise", "hover-dim",
                               "hover-lift", "press-scale", "hover-tint", "dur-ambient", "ambient-count", "dur-busy"}, documented
    assert all(fallback[k] == v for k, v in documented.items()), (documented, fallback)
    assert fallback["dur-hover"] == "var(--dur-fast)" and "`--dur-hover` (`--dur-fast`)" in para
    assert fallback["hover-glow"] == "none" and "`--hover-glow` (`none`" in para
    # the shipped kit writes the hover values out, so it documents them; a lift of a hair, which a kit written before it does without
    bearings = dict(re.findall(r"--([\w-]+):\s*([^;]+);", (KITS["bearings"] / "theme.css").read_text(encoding="utf-8")))
    assert {k: bearings.get(k) for k in ("hover-lift", "press-scale", "hover-tint", "hover-glow")} == \
        {"hover-lift": "1px", "press-scale": ".98", "hover-tint": "6%", "hover-glow": "none"}
    assert "Bearings 1 px" in para
    for name in ("ease", "ease-exit", "ease-ambient"):
        assert f"`--{name}`" in para and name in fallback
    # the ambient keyframes are named by token, so a kit mutes one with none; Bearings writes them out and rests after three cycles
    assert {k: fallback[k] for k in ("ambient-backdrop", "ambient-mark", "ambient-busy")} == \
        {"ambient-backdrop": "bl-drift", "ambient-mark": "bl-sway", "ambient-busy": "bl-sweep"}
    assert "`--ambient-backdrop`" in para and "`none` mutes" in para
    assert {k: bearings.get(k) for k in ("ambient-backdrop", "ambient-mark", "ambient-busy", "dur-ambient", "ambient-count")} == \
        {"ambient-backdrop": "bl-drift", "ambient-mark": "bl-sway", "ambient-busy": "bl-sweep", "dur-ambient": "24s", "ambient-count": "3"}
    branding = (ROOT / "docs" / "BRANDING.md").read_text(encoding="utf-8")
    assert all(f"--{k}" in branding for k in (*documented, "dur-hover", "ease-exit", "hover-glow", "ambient-backdrop", "ambient-mark",
                                              "ambient-busy", "ease-ambient"))


def test_head_scripts_set_data_motion():
    """DS-MOTION-2: every page (and the sign-in page, which has no base) sets data-motion before it paints: a stored choice, else
    still under reduced motion, else lively; and it follows the OS while nothing is stored."""
    for name in ("base.html", "login.html"):
        head = (WEB / "templates" / name).read_text(encoding="utf-8").split("<body>", 1)[0]
        for needle in ("localStorage.getItem('motion')", "matchMedia('(prefers-reduced-motion: reduce)')", "dataset.motion",
                       "'still'", "'calm'", "'lively'", "addEventListener('change'"):
            assert needle in head, (name, needle)
    # the sign-in page resolves the setting exactly as every other page does: the two scripts are the same lines
    lines = [[l.strip() for l in (WEB / "templates" / n).read_text(encoding="utf-8").split("<body>", 1)[0].splitlines()
              if "motion" in l.lower() or "rm.matches" in l] for n in ("base.html", "login.html")]
    assert lines[0] and lines[0] == lines[1], lines


def _sign_in_page(monkeypatch) -> str:
    import dataclasses
    from app import auth
    monkeypatch.setattr(auth, "settings", dataclasses.replace(auth.settings, auth_disabled=False))   # signed out: the sign-in page
    login = make_client(csrf=True).get("/login")
    assert login.status_code == 200
    return login.text


def test_the_motion_switch_is_in_the_header_and_on_the_sign_in_page(client, monkeypatch):
    """DS-MOTION-2, DS-NAV-2, DS-NAV-3, DS-GLYPH-2: a button beside the day and night switch, and in the sign-in card, with its glyph,
    one label that shows the setting it is on (from data-motion, in CSS, so it is right before paint), and a name that says what a
    press changes it to; motion.js (not an inline handler, which the CSP blocks) runs it. What it does is the browser test below."""
    header = client.get("/").text
    for path, page in (("/", header), ("/login", _sign_in_page(monkeypatch))):
        btn = re.search(r'<button type="button" class="btn" id="motion-toggle" aria-label="([^"]+)">(.*?)</button>', page, re.S)
        assert btn, path
        assert btn.group(1) == "Motion: Lively. Switch to Calm", path
        inner = btn.group(2)
        # a glyph for each setting, shown by CSS from data-motion like the label, so a phone (glyph alone) still shows it
        assert re.findall(r'<svg class="glyph (m-\w+)"[^>]*><use href="/brand/glyphs.svg#([\w-]+)"/>', inner) == \
            [("m-lively", "motion"), ("m-calm", "motion-calm"), ("m-still", "motion-still")], path
        assert inner.count('class="lbl"') == 1, path
        assert re.search(r'<span class="lbl"><span class="m-lively">Lively</span><span class="m-calm">Calm</span><span class="m-still">Still</span></span>', inner), path
        assert f'<script src="{static_url("motion.js")}"></script>' in page and page.index('id="motion-toggle"') < page.index("/static/motion.js"), path
        assert "onclick" not in btn.group(0)
    assert header.index('id="theme-toggle"') < header.index('id="motion-toggle"') < header.index('aria-label="Pages"')   # in the admin row
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    assert ".login .card #motion-toggle .lbl" in css   # glyph alone on a phone, like the header's (DS-GLYPH-2)


def _node_playwright() -> bool:
    import shutil, subprocess
    return shutil.which("node") is not None and subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@pytest.mark.skipif(not _node_playwright(), reason="node with playwright is not installed")
def test_the_motion_switch_cycles_stores_and_follows_the_os_in_a_browser(client, monkeypatch, tmp_path):
    """DS-MOTION-2, DS-NAV-3, DS-A11Y-6 on both pages, in a real browser: lively with nothing stored, still under reduced motion; a press moves
    Lively -> Calm -> Still -> Lively at once (data-motion, the label the eye sees, the name) and is stored, and a stored choice wins
    over the OS after a reload; with nothing stored the page follows a change of the OS setting; storage that throws breaks nothing."""
    import subprocess
    pages = {"/no-such-page": client.get("/no-such-page", headers={"accept": "text/html"}).text, "/login": _sign_in_page(monkeypatch)}   # the shell, with no data to fetch
    files = {}
    for path, html in pages.items():
        f = tmp_path / (path.strip("/") or "home"); f.write_text(html, encoding="utf-8"); files[path] = str(f)
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "motion_harness.js"), json.dumps({"pages": files, "static": str(WEB / "static")})],
                       capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [], out["errors"]
    glyphs = {"Lively": "motion", "Calm": "motion-calm", "Still": "motion-still"}
    say = lambda m, nxt, said="": {"motion": m.lower(), "shown": m, "glyph": glyphs[m], "name": f"Motion: {m}. Switch to {nxt}", "said": said}   # noqa: E731
    for path, r in out["pages"].items():
        assert r["fresh"] == {**say("Lively", "Calm"), "stored": None}, path
        assert r["presses"] == [{**say("Calm", "Still", "Motion: Calm"), "stored": "calm"}, {**say("Still", "Lively", "Motion: Still"), "stored": "still"},
                                {**say("Lively", "Calm", "Motion: Lively"), "stored": "lively"}]   # said once in the status region, path
        assert r["reloaded"] == {**say("Calm", "Still"), "stored": "calm"}, path
        assert r["reduce"] == {**say("Still", "Lively"), "stored": None}, path
        assert r["reduceChosen"] == {**say("Lively", "Calm"), "stored": "lively"}, path   # the viewer's choice wins over the OS
        assert r["osChanged"] == {**say("Still", "Lively"), "stored": None}, path
        assert r["noStorage"] == {**say("Calm", "Still"), "stored": "throws"}, path   # storage that throws: calm (the head script)
        assert r["noStoragePressed"] == {**say("Still", "Lively", "Motion: Still"), "stored": "throws"}, path


def test_dashboard_steps_through_i_and_draws_through_one_helper():
    """DS-MOTION-1, DS-MOTION-6: a chart's bars step by --i (at most six steps); and every drawing, a tab shown again included, goes
    through the one helper that keeps a redraw from replaying the entrance."""
    dash = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    steps = re.findall(r"\.style\('--i', \((\w), i\) => ([^)]*\))\)", dash)
    assert steps and all(v == "Math.min(i, 6)" for _, v in steps), steps
    assert dash.count(".style('--i'") == len(steps)
    shim = (WEB / "static" / "dash-shim.js").read_text(encoding="utf-8")
    assert shim.count("draws.get(") == 1 and "const drawOne" in shim and "dataset.still" in shim and "dataset.drawn" in shim
    for path in ("setParams(p) {", "resetParams() {"):
        line = next(l for l in shim.splitlines() if path in l)
        assert "fresh()" in line, f"{path} brings new figures, so the entrance plays again"


def test_display_size_is_a_token_every_kit_sets_and_the_dashboard_types_no_size():
    """#191b: the headline figure takes --text-display (DESIGN.md section 3), set by every kit; no size is a multiple of a token, no weight a number."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    for name, d in KITS.items():
        assert re.search(r"--text-display:\s*\d+px", (d / "theme.css").read_text(encoding="utf-8")), name
    assert "--text-display" in css and "var(--text-display)" in css and "--text-display" in (ROOT / "docs" / "DESIGN.md").read_text(encoding="utf-8")
    dash = css[css.index("The dashboard page (#dash-root.hl)"):]
    assert not re.search(r"font-size:\s*calc\(var\(--text", dash) and not re.search(r"font-weight:\s*\d", dash), "a size or weight of its own (DS-TYPE-1)"
    page = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    assert not re.search(r'class="glyph[ "]', page) and "key-mark" in page   # .glyph is the SVG set; a key's marks are .key-mark, hidden from assistive technology
    assert all('aria-hidden="true"' in tag for tag in re.findall(r'<span class="key-mark[^>]*>', page))


def test_chart_findings_are_read_into_the_text_alternative():
    """DS-CHART-5: a chart's one-line finding is drawn from its data and a11y.js adds it to the chart's aria-label."""
    page = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    for n in ("goal", "ef", "dti", "debts", "nw", "net", "lm-var", "lm-avg"):
        assert f'data-draw="fd-{n}"' in page and f"finding('{n}'" in page, n
    assert "querySelector('.finding')" in (WEB / "static" / "a11y.js").read_text(encoding="utf-8")


def test_every_figures_table_tells_its_own_chart_the_span():
    """DS-CHART-5: a table named apart from its chart (nw, ef, dti) passes the chart's name, so the chart's text alternative reads the
    data's range and not the axis ticks."""
    import re
    page = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
    charts = set(re.findall(r'class="chart[^"]*" data-draw="([^"]+)"', page))
    for m in re.finditer(r"^table\('([^']+)',.*$", page, re.M):
        named = re.search(r", '([a-z-]+)'\);", m.group(0))
        target = named.group(1) if named else m.group(1)
        assert target in charts or m.group(1) == "radar", (m.group(1), target)


def test_every_table_scroller_is_a_named_focusable_region():
    """DS-FOCUS-1, DS-A11Y-1: a .tablewrap scrolls sideways on a phone, so a keyboard has to reach it and a screen reader has to name it."""
    import re
    bad = []
    for path in sorted((WEB / "templates").rglob("*.html")):
        for tag in re.findall(r'<div class="tablewrap"[^>]*>', path.read_text(encoding="utf-8")):
            if 'role="region"' not in tag or 'tabindex="0"' not in tag or not re.search(r'aria-label(ledby)?="', tag):
                bad.append(f"{path.name}: {tag}")
    assert not bad, bad


def test_no_line_comment_swallows_code_on_the_dashboard():
    """A `//` comment runs to the end of the line, so it must not sit in front of more code on the same line (it hid the gauges once)."""
    import re
    page = (ROOT / "app" / "web" / "templates" / "dashboard.html").read_text()
    bad = [ln for ln in page.splitlines() if re.search(r";\s+//[^\n]*;\s*(const|let|var|el\.|track\.)\s", ln)]
    assert not bad, bad[:3]


def test_nothing_the_shell_runs_on_load_scrolls_the_page_away_from_its_fragment():
    """DS-NAV-6 (#207): the shell brings the current header tab into view by scrolling the tab row sideways, never with
    scrollIntoView, which also moved the page back to the top bar on a phone and lost every #fragment link."""
    base = (WEB / "templates" / "base.html").read_text(encoding="utf-8")
    shell = base[base.index("const showCurrent"):base.index("// a form that returns where it was sent from")]
    assert "scrollIntoView" not in shell and "nav.scrollLeft +=" in shell
    # it runs on load and again when the width changes (a rotation), not on a height-only resize (DS-NAV-1)
    load, resize = shell[shell.index("addEventListener('load'"):], shell[shell.index("addEventListener('resize'"):]
    assert "showCurrent()" in load.splitlines()[0] and "innerWidth !== lastWidth" in resize and "showCurrent()" in resize


def test_every_title_block_is_text_only():
    """A script put in the title block never runs, and shows its source in the window's title (#207)."""
    bad = [p.name for p in sorted((WEB / "templates").rglob("*.html"))
           if any("<" in m for m in re.findall(r"\{% block title %\}(.*?)\{% endblock %\}", p.read_text(encoding="utf-8"), re.S))]
    assert not bad, bad


def test_the_review_instructions_preview_lands_on_its_result_and_names_its_object(client, reset_db):
    """DS-NAV-6: the preview form is sent to #preview, and both outcomes (the context, or why there is none) carry that id.
    DS-BTN-2: a button outside a table names its object."""
    page = client.get("/reviews/prompt?month=bad").text
    assert 'action="/reviews/prompt#preview"' in page and ">Preview the context</button>" in page and ">Preview</button>" not in page
    # the landing panel takes focus and opens with a heading, for a keyboard or screen-reader user
    assert '<div class="panel mt-4" id="preview" tabindex="-1"><h2 id="preview-h">This month cannot be previewed</h2><p>Pick a budget month' in page
    assert re.search(r"<title>[^<]*</title>", page)
    assert page.index('id="preview-btn"') < page.index("const first = ta.value")   # the unsaved-edits guard runs after the button exists


def test_hover_dims_only_while_a_mark_is_the_target():
    """A chart dims its other marks only while the pointer is on a mark, never on the gap, a label or the axis, and never
    on a touch screen, where :hover sticks after a tap (DS-MOTION-1: hover feedback shows what will answer the pointer)."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    assert not re.search(r"svg:hover\s+(?:rect|path)", css), "a dim keyed on the whole svg lights no mark over a row gap"
    blocks = "".join(re.findall(r"@media\s*\(hover:\s*hover\)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}", css))   # each (hover: hover) block
    assert blocks, "the dim sits inside @media (hover: hover)"
    assert "svg:has(rect.b:hover) rect.b:not(:hover)" in blocks
    assert "svg:has(path.ring:hover) path.ring:not(:hover)" in blocks


def test_edit_row_answers_fast_and_saved_sticky_cell_stays_opaque():
    """Opening a row for editing takes the quick ease, not the slow exit kept for the saved tint's fade-out; on the phone
    the sticky Edit/Delete cell of a saved row keeps an opaque tint, so scrolled cells never show through it."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    assert re.search(r"table\.edit tbody :is\(tr\.saved, tr\.editing\) td\s*\{\s*transition-duration:\s*var\(--t-fast\);\s*transition-timing-function:\s*var\(--ease\)", css)
    assert re.search(r"table\.edit tr\.saved td\.acts\s*\{\s*background:\s*color-mix\(in srgb, var\(--success\) 14%, var\(--surface-200\)\)", css)


def _css_blocks(css):
    """(media, selector, declarations) for every rule, with the @media it sits in ('' for none); comments stripped."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, stack, buf = [], [], ""
    for ch in css:
        if ch == "{":
            stack.append(buf.strip()); buf = ""
        elif ch == "}":
            if stack and not stack[-1].startswith("@"):
                out.append((" ".join(m for m in stack[:-1] if m.startswith("@media")), stack[-1], buf.strip()))
            stack.pop(); buf = ""
        else:
            buf += ch
    return out


# hover effects that answer no focus, each with its reason (DS-MOTION-4)
_HOVER_ONLY = {
    ".hl .chart svg:has(rect.b:hover) rect.b:not(:hover)": "a chart's marks are not in the tab order; its figures table is the keyboard's way (DS-CHART-5)",
    ".hl .chart.radar svg:has(path.ring:hover) path.ring:not(:hover)": "as above: the radar's rings",
    ".hl .chart svg rect.b:hover": "as above: the bar under the pointer",
    ".hl .chart.radar svg path.ring:hover": "as above: the ring under the pointer",
}


def test_hover_has_focus_parity_and_lifts_only_where_a_pointer_hovers():
    """DS-MOTION-4: every hover effect also answers the keyboard (:focus-visible, a row :focus-within), but for the allow-listed
    chart marks; a :hover that moves something (a lift, a tab's rule, a chevron's nudge) sits inside @media (hover: hover), so a
    touch screen never keeps it; the lift is lively's alone, and the focus ring never animates."""
    css = (WEB / "static" / "app.css").read_text(encoding="utf-8")
    blocks = _css_blocks(css)
    seen = set()
    for media, sel, decls in blocks:
        for part in _top_level(sel):
            if ":hover" not in part:
                continue
            if part in _HOVER_ONLY:
                seen.add(part); continue
            assert re.search(r":focus-(?:visible|within)", part), f"a hover with no focus twin: {part}"
            if re.search(r"(?:^|;)\s*transform\s*:", decls):
                assert "(hover: hover)" in media, f"a hover that moves, outside @media (hover: hover): {part}"
    assert seen == set(_HOVER_ONLY), f"allow-listed hover rules that no longer exist: {set(_HOVER_ONLY) - seen}"
    lifts = [(m, s) for m, s, d in blocks if "var(--hover-lift)" in d]
    assert lifts and all("(hover: hover)" in m and s.startswith(':root[data-motion="lively"]') for m, s in lifts), lifts
    presses = [s for m, s, d in blocks if "var(--press-scale)" in d]
    assert presses and all(":active" in s and s.startswith(':root:not([data-motion="still"])') and ":not(:disabled" in s for s in presses), presses
    # a glow is a box-shadow on its own layer, shown by opacity; nothing transitions the outline (the focus ring) or 'all'
    assert any("box-shadow: var(--hover-glow)" in d and s.endswith("::after") for m, s, d in blocks)
    for s, p, v in _motion_decls(css):
        if p in ("transition", "transition-property"):
            assert not re.search(r"(?:^|,)\s*(?:all|outline[\w-]*)\b", v), f"{s}: {v}"
    # the hover tint is the token everywhere, never a typed share of ink
    assert not re.search(r"color-mix\(in srgb, var\(--ink\) \d+%, transparent\)\s*;\s*\}", "".join(d + "}" for m, s, d in blocks if ":hover" in s))
    assert css.count("var(--hover-tint)") >= 6


def test_an_edit_grid_row_answers_a_hover_at_once():
    """DS-MOTION-4: a hovered edit-grid row is tinted on the row, so its cells' slow saved-tint fade never runs on a hover (hundreds of
    rows); the tables that read (the dashboard's, table.plain) fade the tint over --dur-hover."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    assert re.search(r"(?m)^table\.edit tbody tr:is\(:hover, :focus-within\) \{ background:", css)
    # a cell's hover tint, where one is needed (the opaque sticky Actions cell on a phone), is a background-image layer, which never
    # transitions; never the cell's background-color, which fades over --t-slow
    cell_hovers = [(s, d) for m, s, d in _css_blocks(css) if re.search(r"table\.edit tbody tr[^ ]*:hover[^ ]* td\b", s)]
    assert all(not re.search(r"(?:^|;)\s*background(?:-color)?\s*:", d) for s, d in cell_hovers), cell_hovers
    assert ".hl tbody tr:is(:hover, :focus-within) td" in css and "table.plain:not(.edit) tbody tr:is(:hover, :focus-within) > *" in css


def test_tips_and_popovers_fade_out_stay_while_hovered_and_esc_closes_them():
    """DS-MOTION-4 (WCAG 1.4.13): a chart's tip and a definition rise in and fade out (display waits for the fade where the browser
    can); a marker's tip and the definition popover can be hovered; Esc closes both, wherever focus is."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    assert ':root:not([data-motion="still"]) :is(.hl .tip, .dfn-pop) { transition: opacity var(--t-fast) var(--ease-exit), display var(--t-fast) allow-discrete; }' in css
    assert ":is(.hl .tip, .dfn-pop)[hidden] { opacity: 0; }" in css
    assert re.search(r"\.hl \.tip:has\(\.tip-ev\) \{[^}]*pointer-events: auto", css)
    a11y = (WEB / "static" / "a11y.js").read_text(encoding="utf-8")
    esc = re.search(r"document\.addEventListener\('keydown', \(e\) => \{\s*if \(e\.key !== 'Escape'\) return;(.*?)\n  \}\);", a11y, re.S)
    assert esc and "hide();" in esc.group(1) and "querySelectorAll('.tip:not([hidden])')" in esc.group(1) and "t.hidden = true" in esc.group(1)
    assert "pop.contains(to)" in a11y and "pop.addEventListener('pointerleave'" in a11y
    dash = (WEB / "templates" / "dashboard.html").read_text(encoding="utf-8")
    assert "!t.el.contains(pe.relatedTarget)" in dash and "el.onpointerleave" in dash


def _feedback_page() -> str:
    """A page with one of each control the feedback rules name, a dashboard's definition and a chart's tip, on the app's own CSS and a11y.js."""
    return """<!doctype html><html lang="en" data-theme="dark"><head><meta charset="utf-8">
<script>try { var m = localStorage.getItem('motion'); if (m) document.documentElement.dataset.motion = m; else document.documentElement.dataset.motion = 'lively'; } catch (e) {}</script>
<link rel="stylesheet" href="/brand/theme.css"><link rel="stylesheet" href="/static/app.css"></head><body><main class="shell">
<p><a id="link" href="#x">a link</a> <button type="button" class="btn" id="btn">Save</button> <button type="button" class="btn" id="off" disabled>Off</button> <a class="btn" id="abtn" href="#z">Go</a></p>
<div class="subtabs" role="tablist"><button type="button" role="tab" id="tab" aria-selected="false">Mapping</button><button type="button" role="tab" aria-selected="true">Goals</button></div>
<table class="plain"><tbody><tr><td id="cell">one</td><td><a href="#y" id="rowlink">open</a></td></tr></tbody></table>
<div id="dash-root" class="hl"><p class="intro">What a <dfn title="The share of income kept." id="dfn">savings rate</dfn> is.</p>
<div class="chart" id="chart"><div class="tip" id="tip" hidden>a tip</div></div>
<div class="chart" id="evchart"><div class="ev-marks"><button type="button" class="ev-mark" id="m1" style="--x: 20px" aria-label="one"></button><button type="button" class="ev-mark" id="m2" style="--x: 80px" aria-label="two"></button></div>
<div class="tip" id="evtip" style="left: 44px; top: 8px"><div class="tip-ev"><div class="t">May 2024</div><div>a long enough event to reach past the next marker</div></div></div></div></div>
</main><script src="/static/a11y.js"></script></body></html>"""


@pytest.mark.skipif(not _node_playwright(), reason="node with playwright is not installed")
def test_feedback_answers_hover_and_focus_and_esc_closes_tips_in_a_browser(tmp_path):
    """DS-MOTION-4 in a real browser: a button lifts --hover-lift under the pointer in lively, not in calm or still, and a press sinks;
    keyboard focus gets the hover colours; a disabled button never lifts; a row is tinted while it holds focus; the definition popover
    stays while the pointer moves onto it, Esc closes it and a chart's tip, and the tip fades out in lively but goes at once in still."""
    import subprocess
    page = tmp_path / "feedback.html"; page.write_text(_feedback_page(), encoding="utf-8")
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "feedback_harness.js"), json.dumps({"page": str(page), "static": str(WEB / "static")})],
                       capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [], out["errors"]
    lively, calm, still = out["lively"], out["calm"], out["still"]
    assert lively["lift"] == -1 and calm["lift"] == 0 and still["lift"] == 0, (lively, calm, still)   # Bearings' --hover-lift is 1px
    assert lively["linkBtnLift"] == -1 and lively["linkBtnPressScale"] < 1, lively   # a link drawn as a button lifts and presses too
    assert lively["pressScale"] < 1 and still["pressScale"] == 1
    assert lively["disabledLift"] == 0
    for r in (lively, calm, still):
        assert r["focusBg"] == r["hoverBg"] != r["restBg"], r          # the keyboard sees what the pointer sees
        assert r["tabFocusBg"] == r["tabHoverBg"] != r["tabRestBg"], r
        assert r["rowFocusBg"] != r["rowRestBg"], r                    # a row holding focus is tinted
        assert r["linkHoverThickness"] == r["linkFocusThickness"] != r["linkRestThickness"], r
        assert r["outlineTransition"] is False, r                      # the focus ring appears at once
        assert r["popShown"] and r["popOnItself"], r                   # the popover stays while the pointer is on it (WCAG 1.4.13)
        assert r["popAfterEsc"] is False and r["tipAfterEsc"] is False, r
        assert r["nextMarkerUnderTip"] == "m2", r                      # an open, hoverable tip never covers the next marker
        assert r["evTipAfterTapOnIt"] and r["evTipAfterTapOnMarker"], r   # a tap on the tip or a marker keeps it
        assert r["evTipAfterTapElsewhere"] is False, r                 # a tap anywhere else dismisses it (WCAG 1.4.13)
    assert lively["tipDisplayJustAfterHide"] == "block" and lively["tipDisplayLater"] == "none"   # it fades out, then goes
    assert still["tipDisplayJustAfterHide"] == "none"                                             # still: at once


def test_ambient_motion_runs_only_where_ds_motion_3_says():
    """DS-MOTION-3: the sign-in backdrop is a layer of its own under a still overlay; it drifts and the seal sways in lively only, by
    the kit's named keyframes, for --ambient-count cycles; a running job's bar sweeps in calm and lively until its state changes; the
    header's mark sways once under the pointer or focus; every ambient keyframe starts and ends at rest, so it stops without a jump."""
    css = re.sub(r"/\*.*?\*/", "", (WEB / "static" / "app.css").read_text(encoding="utf-8"), flags=re.S)
    rules = _css_rules(css)
    login = [d for s, d in rules if s == ".login"]
    assert login and "var(--login-backdrop)" not in login[0] and "isolation: isolate" in login[0]
    assert any(s == ".login::before" and "var(--login-backdrop)" in d and "z-index: -2" in d and "position: fixed" in d for s, d in rules)
    assert any(s == ".login::after" and "var(--login-overlay)" in d and "z-index: -1" in d for s, d in rules)
    ambient = [(s, v) for s, p, v in _motion_decls(css) if "var(--ambient-" in v]
    assert {v.split()[0] for s, v in ambient} == {"var(--ambient-backdrop)", "var(--ambient-mark)", "var(--ambient-busy)"}
    for s, v in ambient:
        if v.startswith(("var(--ambient-backdrop)", "var(--ambient-mark) var(--t-ambient)")):
            assert s.startswith(':root[data-motion="lively"]') and v.endswith("var(--ambient-count)"), (s, v)   # loops: lively, then rest
        elif v.startswith("var(--ambient-mark)"):
            assert ".wordmark:is(:hover, :focus-visible)" in s and v.endswith(" 1"), (s, v)                    # the header's: once, never by itself
        else:
            assert s.startswith(':root:not([data-motion="still"])') and v.endswith("infinite"), (s, v)         # a job's bar: until it is done
            assert all(x in s for x in ('#build-panel[data-state="running"]', '#review-job:is([data-state="queued"], [data-state="running"])',
                                        'form[aria-busy="true"] #gen-wait')), s
    assert any(s.endswith(":is(.login .card .mark, .hl .masthead .mark)") for s, v in ambient)
    frames = dict(re.findall(r"@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}", css))
    for name in ("bl-drift", "bl-sway"):
        assert re.match(r"\s*0%, 100% \{ transform: none; \}", frames[name]), name
    assert "bl-sweep" in frames
    login_html = (WEB / "templates" / "login.html").read_text(encoding="utf-8")
    assert '<img class="mark mark-day" src="/brand/mark.svg"' in login_html and '<img class="mark mark-night" src="/brand/mark-dark.svg"' in login_html
    # the rebuild banner nudges when a save on this page shows it, not on every page it is already on
    assert 'b.classList.add("nudge"); b.hidden = false;' in (WEB / "static" / "settings.js").read_text(encoding="utf-8")
    # one animation, no delay, no longer than --t-slow: the rise and the nudge are one keyframe set (DS-MOTION-1)
    assert ':root[data-motion="lively"] #rebuild-banner.nudge:not([hidden]) { animation: app-nudge var(--t-slow) var(--ease) backwards; }' in css
    assert re.match(r"\s*0% \{ opacity: 0; transform: translateY\(var\(--rise\)\); \}", frames["app-nudge"])
    assert frames["app-nudge"].rstrip().endswith("100% { transform: none; }")


_BUSY_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<script>try { if (localStorage.getItem('theme') === 'light') document.documentElement.dataset.theme = 'light';
  document.documentElement.dataset.motion = localStorage.getItem('motion') || (matchMedia('(prefers-reduced-motion: reduce)').matches ? 'still' : 'lively'); } catch (e) {}</script>
<link rel="stylesheet" href="/brand/theme.css"><link rel="stylesheet" href="/static/app.css"><link rel="stylesheet" href="/brand/custom.css"></head><body>
<div class="shell"><header class="topbar"><a class="wordmark" href="#x"><img class="mark-day" src="/brand/mark-small.svg" alt=""><img class="mark-night" src="/brand/mark-small-dark.svg" alt=""> Bearings</a></header>
<main id="main"><div id="dash-root" class="hl"><div class="masthead"><img class="mark mark-day" src="/brand/mark.svg" alt=""><img class="mark mark-night" src="/brand/mark-dark.svg" alt=""><h1>The ledger</h1></div></div>
<div class="panel mt-4" id="build-panel" data-state="running"><p><span class="status-chip info">Rebuilding</span> Started 10:02.</p></div>
<div id="review-job" class="review-job" data-state="queued"><p><span class="status-chip">Writing</span> The review is being written.</p></div>
<form id="gen-form" aria-busy="true"><p class="muted" id="gen-wait"><span role="status">Starting the review…</span> <span class="mono">0:03</span></p></form>
<div class="review-job" data-state="stored"><p><span class="status-chip ok">Stored</span> Done.</p></div>
</main></div></body></html>"""


@pytest.mark.skipif(not _node_playwright(), reason="node with playwright is not installed")
def test_ambient_motion_in_a_browser(client, monkeypatch, tmp_path):
    """DS-MOTION-3 in a real browser, for Bearings and War of the Ring (whose backdrop and ambient tokens differ by mode): the sign-in
    backdrop drifts on its own layer, under the overlay and the card's sheets, without making the page scroll; the seal sways on the
    sign-in card and the masthead in lively, for the kit's count of cycles; no page runs more than two decorative loops; a running
    job's bar sweeps in calm and lively; the header's mark sways once on hover; and under still, or reduced motion with nothing
    stored, nothing runs at all."""
    import subprocess
    pages = {"/login": _sign_in_page(monkeypatch), "/busy": _BUSY_PAGE}
    files = {}
    for path, html in pages.items():
        f = tmp_path / path.strip("/"); f.write_text(html, encoding="utf-8"); files[path] = str(f)
    kits = {"bearings": str(KITS["bearings"]), "war-of-the-ring": str(KITS["war-of-the-ring"])}
    p = subprocess.run(["node", str(ROOT / "tests" / "js" / "ambient_harness.js"), json.dumps({"pages": files, "static": str(WEB / "static"), "kits": kits})],
                       capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stderr
    out = json.loads(p.stdout)
    assert out["errors"] == [], out["errors"]
    names = lambda lst, *n: sorted((a["on"], a["iterations"], a["duration"]) for a in lst if a["name"] in n)   # noqa: E731
    sweep = lambda dur: sorted((on, "infinite", dur) for on in ("#build-panel span::after", "#review-job span::after", "#gen-wait p::after"))   # noqa: E731
    for kit, modes in out["kits"].items():
        smoulders = kit == "war-of-the-ring"
        for key, r in modes.items():
            theme, motion = key.split()
            assert r["motion"] == ("still" if motion == "reduce" else motion), (kit, key)
            if motion in ("still", "reduce"):
                assert r["login"] == r["busy"] == r["wordmarkHover"] == [], (kit, key, r)
                continue
            assert r["loginDecorative"] <= 2 and r["busyDecorative"] <= 2, (kit, key, r)
            assert r["busyScrolls"] is False, (kit, key)   # a sweeping bar never widens the page (DS-LAYOUT-1)
            assert names(r["busy"], "bl-sweep") == sweep(1000 if smoulders else 1400), (kit, key, r["busy"])
            if motion == "lively":   # each mode keeps its own backdrop, on a layer under the overlay and the card's sheets
                backdrop = {"bearings": "backdrop.svg", "war-of-the-ring": f"backdrop-{theme}.svg"}[kit]
                assert backdrop in r["backdrop"] and "gradient" in r["overlay"] and r["ownBackground"] == "none", (kit, key, r)
                assert r["cardOnTop"] and r["sheetsShow"] and not r["scrolls"], (kit, key, r)
            still_day = smoulders and theme == "light"   # the West stands still: no backdrop, no seal
            assert [(a["iterations"], a["duration"]) for a in r["wordmarkHover"]] == ([] if still_day else [(1, 300)]), (kit, key, r["wordmarkHover"])
            loops = names(r["login"], "bl-drift", "bl-sway", "wr-ember") + names(r["busy"], "bl-sway")
            if motion == "calm" or still_day:
                assert loops == [], (kit, key, loops)
                continue
            if smoulders:
                assert loops == sorted([(".login::before", "infinite", 12000), (".login img", "infinite", 12000), (".masthead img", "infinite", 12000)]), (kit, key, loops)
                assert names(r["login"], "wr-ember") == [(".login::before", "infinite", 12000)]
            else:
                assert loops == sorted([(".login::before", 3, 24000), (".login img", 3, 24000), (".masthead img", 3, 24000)]), (kit, key, loops)
