"""Contrast of the token pairs the app draws (issue #15), and the kit's motion tokens and keyframes (check_motion), for any theme.css: the shipped theme and the example kits in the tests, and a
household's own kit in BRAND_DIR at start and whenever its theme.css changes (issue #110). Text pairs need 4.5:1 (small text); borders,
focus rings and chart marks need 3:1. Text on a tint that app.css mixes from a token (TINTS) is checked against the blended colour.
Add a pair here when app.css or the dashboard starts using a new combination.

Values may be #rgb, #rrggbb, #rrggbbaa, rgb(), hsl(), oklab() or oklch(), or var() chains of them. A value that is none of those (a
color-mix(), a translucent colour, a keyword) is reported as "could not evaluate", never raised. Local @imports inside the kit's own
directory are followed; remote ones (fonts) are not."""
from __future__ import annotations
import logging, math, re
from pathlib import Path

log = logging.getLogger("ledger.brand")

TEXT = 4.5
GRAPHIC = 3.0
# (foreground token, background token, minimum ratio, where it is used)
PAIRS = [
    ("ink", "surface-100", TEXT, "body text"), ("ink", "surface-200", TEXT, "panel text"), ("ink", "surface-300", TEXT, "inputs, popovers"),
    ("ink-muted", "surface-100", TEXT, "secondary text"), ("ink-muted", "surface-200", TEXT, "notes, labels"), ("ink-muted", "surface-300", TEXT, "popover labels"),
    ("ink-faint", "surface-100", TEXT, "footer"),
    ("accent", "surface-100", TEXT, "links"), ("accent", "surface-200", TEXT, "links in panels"),
    ("on-accent", "accent", TEXT, "primary button, selected tab, current nav"), ("on-accent", "accent-hover", TEXT, "primary button hover"),
    ("accent-2-text", "surface-100", TEXT, "eyebrow"), ("accent-2-text", "surface-200", TEXT, "eyebrow, 'how to read this' in panels"),
    ("success", "surface-200", TEXT, "tile deltas"), ("warning", "surface-200", TEXT, "filled rows"), ("danger", "surface-200", TEXT, "negative amounts"),
    ("success", "surface-100", TEXT, "status stamps and flashes on the page"), ("warning", "surface-100", TEXT, "status stamps on the page"),
    ("danger", "surface-100", TEXT, "errors under a field, failed flashes"), ("danger", "surface-300", TEXT, "errors in a row being edited"),
    ("info", "surface-200", TEXT, "status stamps"),
    ("focus", "surface-100", GRAPHIC, "focus ring"), ("focus", "surface-200", GRAPHIC, "focus ring in panels"), ("focus", "surface-300", GRAPHIC, "focus ring on inputs"),
    ("line-strong", "surface-100", GRAPHIC, "button borders"), ("line-strong", "surface-200", GRAPHIC, "sheet inner rule, buttons in panels"),
    ("line-strong", "surface-300", GRAPHIC, "input borders"),
    ("accent-2", "surface-200", GRAPHIC, "dotted <dfn> underline"),
    # --chart-grid is a faint guide behind the marks and is not held to 3:1
    ("chart-axis", "surface-200", GRAPHIC, "zero lines, axis lines, hover rules"), ("chart-reference", "surface-200", GRAPHIC, "reference lines"),
] + [(f"series-{i}", "surface-200", GRAPHIC, "chart marks") for i in range(1, 9)]
# Text drawn on a tint: (foreground token, tint token, share of the tint, ground token, minimum ratio, where it is used). The tint is
# app.css's `color-mix(in srgb, var(--tint) N%, transparent)` laid over the opaque ground, which is the plain blend N% tint + (100-N)%
# ground per sRGB channel; the foreground is checked against that blend. Keep N in step with app.css.
TINTS = [
    ("success", "success", 14, "surface-200", TEXT, "'Saved' in a row"),   # table.edit tr.saved td, .rowmsg
]
# Text on a hovered or focused row (#317, DS-COLOR-3): app.css lays `color-mix(in srgb, var(--ink) var(--hover-tint), transparent)` over
# the panel, so status and danger text in a table row is checked against ink at the kit's --hover-tint (app.css's 6% when unset) over it.
HOVER_TINT_DEFAULT = 6.0
HOVERED = [(fg, "surface-200", TEXT, f"{fg} text in a hovered table row") for fg in ("danger", "success", "warning", "info")]
MODES = ("dark", "light")


def hover_pct(toks: dict[str, str]) -> float:
    """The kit's --hover-tint as a number of percent; app.css's default when it is unset or not a plain percentage."""
    v = (toks.get("hover-tint") or "").strip()
    try:
        return float(v[:-1]) if v.endswith("%") else HOVER_TINT_DEFAULT
    except ValueError:
        return HOVER_TINT_DEFAULT


class Unreadable(ValueError):
    """A token whose value is not a colour this module can evaluate."""


# ------------------------------------------------------------------ parsing

# a quoted URL may itself hold ';' (Google Fonts: wght@400;600), so quotes are matched as a pair before the statement's own ';'
_IMPORT = re.compile(r"""@import\s+(?:url\(\s*(?:"([^"]*)"|'([^']*)'|([^)\s]*))\s*\)|"([^"]*)"|'([^']*)')[^;"']*;""")


def _ref(m: re.Match) -> str:
    return next(g for g in m.groups() if g is not None)


def read(path: Path, root: Path | None = None, _seen: set | None = None) -> str:
    """theme.css with its local @imports inlined first (as the browser applies them), staying inside `root` (default: its directory)."""
    root = (root or path.parent).resolve(); seen = _seen if _seen is not None else set()
    p = path.resolve()
    if p in seen:
        return ""
    seen.add(p)
    css = p.read_text(encoding="utf-8")
    out = []
    for m in _IMPORT.finditer(css):
        ref = _ref(m)
        if re.match(r"^[a-z]+:|^//", ref, re.I):
            continue   # remote (a font service): nothing to check
        q = (p.parent / ref).resolve()
        if q.is_file() and q.is_relative_to(root):
            out.append(read(q, root, seen))
    return "\n".join(out + [_IMPORT.sub("", css)])


def _blocks(css: str):
    css = _IMPORT.sub("", re.sub(r"/\*.*?\*/", "", css, flags=re.S))
    return [(sel.strip(), dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body))) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]


def tokens(css: str, mode: str) -> dict[str, str]:
    """The custom properties in force in `mode`: :root is the dark default, :root[data-theme="light"] adds the light overrides."""
    out: dict[str, str] = {}
    for sel, decls in _blocks(css):
        sels = [s.strip() for s in sel.split(",")]
        if ":root" in sels or (mode == "light" and ':root[data-theme="light"]' in sels):
            out.update({k: v.strip() for k, v in decls.items()})
    return out


def resolve(name: str, toks: dict[str, str]) -> str:
    """Follow var() to a value; KeyError names the missing token."""
    v, seen = toks[f"--{name}"], {f"--{name}"}
    while (m := re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*([^)]*))?\)", v)):
        if m.group(1) in seen:
            raise Unreadable(f"var() loop through {m.group(1)}")
        seen.add(m.group(1))
        if m.group(1) in toks:
            v = toks[m.group(1)]
        elif m.group(2):
            v = m.group(2).strip()
        else:
            raise KeyError(m.group(1))
    return v


# ------------------------------------------------------------------ colour

def _num(s: str, pct_of: float = 1.0) -> float:
    s = s.strip()
    return float(s[:-1]) / 100 * pct_of if s.endswith("%") else float(s)


def _args(body: str) -> tuple[list[str], str | None]:
    body = body.replace(",", " ")
    main, _, alpha = body.partition("/")
    return main.split(), (alpha.strip() or None)


def _opaque(alpha: str | None) -> None:
    if alpha is not None and abs(_num(alpha) - 1) > 1e-6:
        raise Unreadable("translucent: its contrast depends on what is behind it")


def _lin(c: float) -> float:   # sRGB 0..1 -> linear (WCAG 2 uses 0.03928)
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c: float) -> float:   # linear -> sRGB 0..1, clipped to the gamut
    c = min(1.0, max(0.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _oklab_to_srgb(L: float, a: float, b: float) -> tuple[float, float, float]:
    # Björn Ottosson's OKLab -> linear sRGB matrices (also those of CSS Color 4)
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    bl = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return _gamma(r), _gamma(g), _gamma(bl)


def rgb(value: str) -> tuple[float, float, float]:
    """A CSS colour as sRGB 0..1; Unreadable when it is not one of the supported forms or is translucent."""
    v = value.strip().lower()
    if (m := re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", v)):
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) == 8:
            _opaque(str(int(h[6:], 16) / 255) if h[6:] != "ff" else None)
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if (m := re.fullmatch(r"(rgba?|hsla?|oklch|oklab)\((.*)\)", v)):
        fn, (parts, alpha) = m.group(1), _args(m.group(2))
        if fn in ("rgb", "rgba", "hsl", "hsla") and alpha is None and len(parts) == 4:
            parts, alpha = parts[:3], parts[3]
        if len(parts) != 3 or any(p == "none" for p in parts):
            raise Unreadable(f"could not read {value}")
        _opaque(alpha)
        try:
            if fn.startswith("rgb"):
                return tuple(min(1.0, max(0.0, _num(p, 255) / 255)) for p in parts)
            if fn.startswith("hsl"):
                h = float(parts[0].removesuffix("deg")) % 360; s, l = _num(parts[1]), _num(parts[2])
                s, l = (s / 100, l / 100) if not parts[1].endswith("%") and s > 1 else (s, l)
                k = lambda n: (n + h / 30) % 12
                a = s * min(l, 1 - l)
                return tuple(l - a * max(-1, min(k(n) - 3, 9 - k(n), 1)) for n in (0, 8, 4))
            L = _num(parts[0])
            if fn == "oklab":
                return _oklab_to_srgb(L, _num(parts[1], 0.4), _num(parts[2], 0.4))
            C, H = _num(parts[1], 0.4), math.radians(float(parts[2].removesuffix("deg")))
            return _oklab_to_srgb(L, C * math.cos(H), C * math.sin(H))
        except ValueError as e:
            raise Unreadable(f"could not read {value}") from e
    raise Unreadable(f"could not evaluate {value}")


def oklab(value: str) -> tuple[float, float, float]:
    """A CSS colour in OKLab (L 0..1), from its sRGB: Björn Ottosson's forward matrices, the inverse of _oklab_to_srgb."""
    r, g, b = (_lin(c) for c in rgb(value))
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def delta_e(a: str, b: str) -> float:
    """How far apart two colours look: the OKLab distance on a 0..100 scale (×100, so 2 is about a just-noticeable difference and the
    appearance check's "within ΔE 10" is a distance under 0.1, #132)."""
    return 100 * math.dist(oklab(a), oklab(b))


def lum(value: str) -> float:
    r, g, b = (_lin(c) for c in rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def blend(tint: str, ground: str, pct: float) -> str:
    """`color-mix(in srgb, tint pct%, transparent)` over an opaque ground, as #rrggbb: pct% of the tint and the rest of the ground in each
    sRGB channel (mixing with transparent keeps the tint's colour at pct% alpha, and that alpha is composited over the ground)."""
    w = pct / 100
    return "#" + "".join(f"{round((w * t + (1 - w) * g) * 255):02x}" for t, g in zip(rgb(tint), rgb(ground)))


# ------------------------------------------------------------------ checking

def _values(names, toks: dict[str, str], missing: set, unreadable: set) -> list[str] | None:
    """The tokens' values, or None after noting the first one that is missing or unreadable."""
    vals = []
    for t in names:
        try:
            vals.append(resolve(t, toks)); rgb(vals[-1])
        except KeyError as e:
            missing.add(str(e).strip("'\"")); return None
        except Unreadable as e:
            unreadable.add(f"--{t}: {e}"); return None
    return vals


def check(css: str, label: str = "theme.css", custom_css: str = "") -> list[str]:
    """Every problem with a theme, one line each, e.g. `theme.css light: line-strong on surface-300 = 2.41 (< 3.0) for input borders`:
    its contrast, then its motion (check_motion, which also reads the kit's custom.css)."""
    out: list[str] = []
    for mode in MODES:
        toks, missing, unreadable = tokens(css, mode), set(), set()
        for fg, bg, need, use in PAIRS:
            if (vals := _values((fg, bg), toks, missing, unreadable)) and (r := ratio(*vals)) < need:
                out.append(f"{label} {mode}: {fg} on {bg} = {r:.2f} (< {need}) for {use}")
        for fg, tint, pct, bg, need, use in TINTS:
            if (vals := _values((fg, tint, bg), toks, missing, unreadable)) and (r := ratio(vals[0], blend(vals[1], vals[2], pct))) < need:
                out.append(f"{label} {mode}: {fg} on {pct}% {tint} over {bg} = {r:.2f} (< {need}) for {use}")
        pct = hover_pct(toks)
        for fg, bg, need, use in HOVERED:
            if (vals := _values((fg, "ink", bg), toks, missing, unreadable)) and (r := ratio(vals[0], blend(vals[1], vals[2], pct))) < need:
                out.append(f"{label} {mode}: {fg} on {pct:g}% ink over {bg} = {r:.2f} (< {need}) for {use}")
        out += [f"{label} {mode}: {m if m.startswith('--') else '--' + m} is not defined" for m in sorted(missing)]
        out += [f"{label} {mode}: {u}" for u in sorted(unreadable)]
    return out + check_motion(css, custom_css, label)


# ------------------------------------------------------------------ motion

# The motion tokens a kit may set (docs/DESIGN.md, "Space, shape, motion"; docs/BRANDING.md, "Motion: tune, replace or mute it"):
# token -> (unit, low, high, the range as a line says it). A time is held in ms. A token the kit leaves out is no problem: app.css
# has a fallback for every one.
_UNITS = {"time": ({"ms": 1, "s": 1000}, "a time needs ms or s"), "px": ({"px": 1}, "a distance needs px"),
          "number": ({"": 1}, "a plain number, with no unit"), "%": ({"%": 1}, "a share needs %")}
MOTION_TOKENS = {
    "dur-fast": ("time", 0, None, ""), "dur": ("time", 0, None, ""), "dur-hover": ("time", 0, None, ""),
    "dur-slow": ("time", 0, 500, "at most 500ms"), "stagger": ("time", 0, 50, "0–50ms"),
    "dur-ambient": ("time", 8000, None, "at least 8s"), "dur-busy": ("time", 800, 3000, "0.8s–3s"),
    "rise": ("px", 0, 12, "0–12px"), "hover-lift": ("px", 0, 4, "0–4px"),
    "motion-scale": ("number", 0, 1.5, "0–1.5"), "press-scale": ("number", .94, 1, ".94–1"), "hover-dim": ("number", .3, 1, ".3–1"),
    "hover-tint": ("%", 0, 12, "0–12%"),
}
KEYFRAME_TOKENS = ("ambient-backdrop", "ambient-mark", "ambient-busy")
# the keyframes app.css defines for a kit to name or redefine; hl-* stay the app's, since a chart's entrance says where its data came from
CONTRACT_KEYFRAMES = {"app-in", "bl-drift", "bl-sway", "bl-sweep"}
KEYFRAME_PROPS = {"transform", "opacity", "animation-timing-function"}
_KEYFRAMES = re.compile(r"@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})*)\s*\}")


def _measure(v: str, units: dict[str, float]) -> float | None:
    """A value in one of `units` (unit -> factor), as a number; None when it has no such unit (a bare 0 included: calc() needs one)."""
    m = re.fullmatch(r"(-?\d*\.?\d+)([a-z%]*)", v.strip().lower())
    return float(m.group(1)) * units[m.group(2)] if m and m.group(2) in units else None


def check_motion(css: str, custom_css: str = "", label: str = "theme.css") -> list[str]:
    """The kit's motion, one line per problem, in the same form as check(): a token with the wrong unit or outside its range, --dur-fast
    longer than --dur-slow, an ambient keyframe name that nothing defines, and a keyframe of the kit's own that moves anything but
    transform and opacity (DS-MOTION-5). Tokens are read from theme.css and then custom.css, which loads last; missing ones are silent."""
    out: list[str] = []
    both = css + "\n" + custom_css
    defined: set[str] = set()
    for name, src in (("theme.css", css), ("custom.css", custom_css)):
        for kf, body in _KEYFRAMES.findall(re.sub(r"/\*.*?\*/", "", src, flags=re.S)):
            defined.add(kf)
            moved = sorted(set(re.findall(r"([\w-]+)\s*:", body)) - KEYFRAME_PROPS)
            if moved:
                out.append(f"{label}: @keyframes {kf} in {name} moves {', '.join(moved)}; a kit's keyframes move only transform and opacity")
    for mode in MODES:
        toks = tokens(both, mode)
        val = {}
        for t in (*MOTION_TOKENS, *KEYFRAME_TOKENS, "ambient-count"):
            try:
                val[t] = resolve(t, toks).strip()
            except (KeyError, Unreadable):
                continue
        say = lambda msg: out.append(f"{label} {mode}: {msg}")   # noqa: E731
        got = {}
        for t, (kind, lo, hi, shown) in MOTION_TOKENS.items():
            if t not in val:
                continue
            units, what = _UNITS[kind]
            if (n := _measure(val[t], units)) is None:
                say(f"--{t} = {val[t]}: {what}"); continue
            got[t] = n
            if n < lo or (hi is not None and n > hi):
                say(f"--{t} = {val[t]} (outside {shown})" if shown else f"--{t} = {val[t]}: below 0")
        if "dur-fast" in got and "dur-slow" in got and got["dur-fast"] > got["dur-slow"]:
            say(f"--dur-fast {val['dur-fast']} is longer than --dur-slow {val['dur-slow']}")
        if "dur-hover" in got and "dur-slow" in got and got["dur-hover"] > got["dur-slow"]:
            say(f"--dur-hover {val['dur-hover']} is longer than --dur-slow {val['dur-slow']}")
        # DS-MOTION-3's floor is the cycle the viewer sees: --dur-ambient (24s unless set) times --motion-scale (1 unless set; 0 is still)
        scale = got.get("motion-scale", 1)
        if 0 < scale and "motion-scale" in got and (cycle := got.get("dur-ambient", 24000) * scale) < 8000:
            say(f"--dur-ambient {val.get('dur-ambient', '24s')} times --motion-scale {val['motion-scale']} = {cycle / 1000:g}s (a cycle needs at least 8s)")
        if "ambient-count" in val and not re.fullmatch(r"infinite|[1-9]\d*", val["ambient-count"]):
            say(f"--ambient-count = {val['ambient-count']}: a whole number of cycles, 1 or more, or infinite")
        for t in KEYFRAME_TOKENS:
            v = val.get(t)
            if v is None or v == "none":
                continue
            if not re.fullmatch(r"-?[a-zA-Z_][\w-]*", v):
                say(f"--{t} = {v}: the name of a @keyframes, or none"); continue
            if v not in CONTRACT_KEYFRAMES and v not in defined:
                say(f"--{t} = {v}: no @keyframes {v} in theme.css or custom.css")
    return out


_last: dict = {"key": None, "problems": []}


def check_dir(brand_dir: Path) -> list[str]:
    """Check BRAND_DIR/theme.css and its custom.css, logging one WARNING per problem when it is new or has changed since the last check.
    A missing theme.css is no problem (the shipped theme is used, and the tests check it); a custom.css on its own has its motion
    checked. Never raises: a theme is a reason to warn, not to stop."""
    p, c = brand_dir / "theme.css", brand_dir / "custom.css"
    stats = []
    for f in (p, c):
        try:
            st = f.stat(); stats.append((str(f), st.st_mtime_ns, st.st_size))
        except OSError:
            stats.append(None)
    if stats == [None, None]:
        _last.update(key=None, problems=[]); return []
    key = tuple(stats)
    if key == _last["key"]:
        return _last["problems"]
    name = "custom.css"
    try:
        custom = read(c, brand_dir) if stats[1] else ""
        name = "theme.css"
        problems = check(read(p, brand_dir), "brand: theme.css", custom) if stats[0] else check_motion("", custom, "brand: custom.css")
    except Exception as e:  # noqa: BLE001
        problems = [f"brand: {name} could not be checked: {e}"]
    for line in problems:
        log.warning("%s", line)
    if not problems:
        log.info("brand: the kit in %s passes every contrast and motion check", brand_dir)
    _last.update(key=key, problems=problems)
    return problems


def last_problems() -> list[str]:
    return list(_last["problems"])
