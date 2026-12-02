# Brand kits

The app ships with its own brand kit, **Bearings**: a navigator's chart table, navy ink and brass on chart paper by day and on
deep ink by night; Libre Caslon Text for headings, Source Sans 3 for text, IBM Plex Mono for figures, all served from the app
itself. Its mark is a round seal cut from a portolan chart.

A kit supplies values; it does not change how the app is laid out or what its controls say. [`DESIGN.md`](DESIGN.md) holds the
rules every page keeps and the token contract a kit fills; this page is how to make and mount a kit.

Everything a kit supplies is replaceable without rebuilding the image: mount a directory at `BRAND_DIR` (default `/data/brand`)
and a file in it shadows the shipped one of the same name under `/brand/…`. (The household's name, title and currency are not
brand files: they come from `household.json` in the seed directory on first boot, and from the Settings page after that.)

| File in `BRAND_DIR` | Supplies | Notes |
|---|---|---|
| `theme.css` | every colour, typeface, size, radius and timing | must define the contract tokens for `:root` (night) and `:root[data-theme="light"]` (day). A directory with a `theme.css` is its own kit |
| `words.json` | the flourish words | any of `name`, `tagline`, `dashboard_eyebrow`, `checkin_eyebrow`, `login_line`, `footer`; the rest stay plain. Control labels cannot be changed |
| `glyphs.svg` | glyphs of its own | `<symbol id="…">` elements with the ids in `DESIGN.md`; each replaces the default glyph of that id, the rest fall back |
| `mark.svg` | the full mark, 48 px and up | square, any `viewBox`; give it its own ground |
| `mark-small.svg` | the mark under 48 px: header, browser tab | falls back to `mark.svg` |
| `mark-dark.svg`, `mark-small-dark.svg` | the night cuts of each | fall back to the day cuts |
| `backdrop.svg` or any image | the sign-in backdrop | reference it from `theme.css` via `--login-backdrop` |
| `custom.css` | nothing (loaded last, empty by default) | small overrides on top of a theme, and the kit's own `@keyframes` ("Motion: tune, replace or mute it") |

A kit that leaves out `words.json` or `glyphs.svg` gets the plain defaults, not Bearings' chart symbols and wording. A directory
with no `theme.css` (only a `custom.css`, say) is dressing on Bearings and keeps both.

## The token contract

[`DESIGN.md`](DESIGN.md), "Foundations", names every token and its role. In short:

Surfaces and text: `--surface-000 --surface-100 --surface-200 --surface-300 --line --line-strong --ink --ink-muted --ink-faint`
Brand: `--accent --accent-hover --accent-soft --on-accent --accent-2 --accent-2-deep --on-accent-2 --accent-2-text --focus` (`--accent-2-text` is the secondary colour for small text; it must reach 4.5:1 on the panel surfaces, `--accent-2` itself only 3:1; if missing, `--accent-2` is used)
Status: `--success --warning --danger --info --on-status`
Charts: `--series-1 … --series-8` (categorical order used by every chart), `--chart-grid --chart-axis --chart-reference`
Sign-in: `--login-backdrop` (an `url()`), `--login-overlay` (a gradient laid over it)
Type: `--font-display --font-sans --font-mono`, `--text-caption --text-small --text-body --text-heading --text-title --text-display`, `--weight-heading --weight-strong --tracking-caps`
Rhythm, shape, motion: `--space-1 2 3 4 6 8 12 16`, `--radius-sm md lg full`, `--shadow-sm md glow`, `--dur-fast --dur --dur-slow --ease --ease-exit --motion-scale --stagger --rise` (`--motion-scale: 0` makes the whole kit still; `--rise: 0px` makes entrances fade only)
Hover and press: `--dur-hover` (hover and colour feedback), `--hover-lift` (how far a button rises under the pointer, in lively only; `0px` keeps it still), `--press-scale` (a pressed control's scale; `1` turns the press off), `--hover-tint` (the share of ink mixed into a hovered tab, row or summary; keep it at 12% or less so text keeps its contrast), `--hover-glow` (a `box-shadow` that fades in round a hovered button or header tab, on a layer of its own; `none` for no glow, `var(--shadow-glow)` to reuse the kit's glow), `--hover-dim` (the opacity of a chart's other marks while one is inspected)
Ambient: `--ambient-backdrop --ambient-mark --ambient-busy` (the names of the keyframes for the sign-in backdrop, the seal, and a running job's bar; `none` mutes one), `--dur-ambient` (one slow cycle, 8 s or more), `--ambient-count` (cycles before it rests, or `infinite`), `--ease-ambient`, `--dur-busy` (one sweep of a job's bar). See "Motion: tune, replace or mute it" below
Page and glyphs: `--graticule` (the page's grid; `transparent` for plain paper), `--glyph-weight`

The type, motion (all of it), `--graticule` and `--glyph-weight` tokens have defaults in `app.css`, so a kit written before them still works.

Fonts: the shipped kit serves its own font files from the brand directory, so the app calls no outside host and works offline.
A kit may do the same (put the files in `BRAND_DIR` and name them in `@font-face`), or `@import` a font service at the top of
`theme.css`.
The Content-Security-Policy allows Google Fonts by default; fonts, stylesheets or images from any other host must be listed in
`CSP_FONT_SRC` / `CSP_STYLE_SRC` / `CSP_IMG_SRC` (`.env.example`), or the browser blocks them.

Day and night: the header's switch toggles `data-theme="light"` on `<html>` and remembers the choice in the browser; with no
stored choice the OS preference is used. A theme must therefore define both blocks.

## Installing a kit

Put your files (a `theme.css`, and optionally a mark and images) in the brand directory:

```sh
cp my-brand/* "$LEDGER_DATA"/brand/
```

and restart nothing — the files are read on each request. The built-in theme, `app/web/static/brand/theme.css`, is the reference
for every token a kit has to define.

## Building a kit from an existing design system

A design system's palette was not chosen for this app's surfaces, so mapping its tokens straight onto the contract often fails a
few of the pairs the app draws. The ones that fail most often:

- `--line-strong` on `--surface-300`: input borders (3:1);
- a dark or slate series colour (`--series-N`) on the dark panel surface (`--surface-200`, 3:1);
- a pale series colour on the light panel surface (3:1).
- a pale grey `--chart-axis` (zero lines, hover rules) on the light panel surface (3:1).
- a `--success` only just over 4.5:1 on the light panel surface. The "Saved" message in a Settings row is drawn on a 14% tint of
  `--success` over that surface, which takes about a fifth off the ratio, so it needs about 5.5:1 on the bare surface (4.5:1 on the tint).

Keep the design system's file as it is and do the fixing in the kit's own `theme.css`: define each contract token from the design
system (`--accent: var(--brand-green-600);`), then, for each failing pair, override that contract token in the mode that fails,
with a darker or lighter step of the same hue from the design system. A series colour that cannot reach 3:1 in one mode can be
swapped for another step in that mode only; keep the order of hues so a series keeps its colour family across modes.

**The app checks a mounted kit for you.** At start, and whenever `theme.css` or `custom.css` in `BRAND_DIR` changes (no restart
needed), it logs one `WARNING` per problem and lists them on the Settings page for editors ("Your theme fails N checks"). It never
refuses to start. A contrast line names the mode, the pair, its ratio and where the pair is drawn; a motion line names the token or
the keyframe and what is wrong with it (motion tokens a kit leaves out are never reported: `app.css` has them):

```
brand: theme.css light: line-strong on surface-300 = 2.41 (< 3.0) for input borders
brand: theme.css dark: --accent-2-text is not defined
brand: theme.css dark: --series-3: could not evaluate color-mix(in srgb, var(--a), var(--b))
brand: theme.css dark: --dur = 220: a time needs ms or s
brand: theme.css dark: --dur-ambient = 4s (outside at least 8s)
brand: theme.css light: --ambient-mark = wr-glow: no @keyframes wr-glow in theme.css or custom.css
brand: theme.css: @keyframes glow in custom.css moves filter; a kit's keyframes move only transform and opacity
```

Values may be `#rgb`, `#rrggbb`, `rgb()`, `hsl()`, `oklab()`, `oklch()`, or `var()` chains of them. `color-mix()`, keywords and
translucent colours cannot be judged on their own and are reported as such: give those tokens a final opaque value. Local
`@import`s inside `BRAND_DIR` are followed, so a design system's own token file can sit beside `theme.css`; remote imports (fonts)
are not. The same check (`app/brand_check.py`) runs in the test suite for the shipped theme and the example kits; to run it on a
kit locally, add it to `THEMES` in `tests/test_contrast.py`.

## Motion: tune, replace or mute it

The app decides *where* things move (a panel rising in, a button answering the pointer, the sign-in backdrop, a running job's
bar); the kit decides *how it looks*; the viewer decides *how much*, with the Lively, Calm and Still switch in the header and on
the sign-in card ([`DESIGN.md`](DESIGN.md), DS-MOTION-1 to DS-MOTION-6). **The viewer's Still always wins**: under it nothing
animates or transitions, whatever `theme.css` or `custom.css` says, `!important` included.

What each token does:

- **Speed and feel.** `--dur-fast`, `--dur`, `--dur-slow` (an entrance or feedback never outlasts it; at most 500 ms), `--ease`,
  `--ease-exit`; `--motion-scale` multiplies every one of them (`.8` is a little quicker, `0` makes the whole kit still).
  `--stagger` (0 to 50 ms) is the step between parts that arrive in turn; `--rise` (0 to 12 px) is how far an entrance travels.
- **Hover and press.** `--dur-hover`, `--hover-lift` (0 to 4 px; lively only, and only where a pointer hovers), `--press-scale`
  (.94 to 1), `--hover-tint` (0 to 12%), `--hover-glow`, `--hover-dim` (.3 to 1).
- **Ambient** (DS-MOTION-3). `--ambient-backdrop` drifts the sign-in backdrop, `--ambient-mark` sways the seal on the sign-in card
  and the dashboard's masthead (and once on the header's mark under the pointer), both in Lively only; `--ambient-busy` sweeps a
  bar under a running job's stamp, in Calm and Lively. Each is the *name* of a `@keyframes`. `--dur-ambient` (8 s or more, and still 8 s
  or more once `--motion-scale` has scaled it) is one cycle, `--ambient-count` how many cycles run before it rests (`3` in Bearings; `infinite` is allowed, since the viewer's switch
  is the pause), `--ease-ambient` its easing, `--dur-busy` (0.8 to 3 s) one sweep of the job's bar.

To mute, set a value, never a rule:

| To stop | Set |
|---|---|
| everything the kit can move | `--motion-scale: 0` |
| the backdrop, the seal, or a job's bar | `--ambient-backdrop: none`, `--ambient-mark: none`, `--ambient-busy: none` |
| the lift and the press | `--hover-lift: 0px; --press-scale: 1` |
| the rise of an entrance (it still fades) | `--rise: 0px` |

A distance needs its unit (`0px`, not `0`). Motion may differ per mode: set the tokens in `:root` (night) and
`:root[data-theme="light"]` (day), the same as `--login-backdrop`.

To replace a movement, put a `@keyframes` in `custom.css`, which loads last. Redefine one of the app's own names (`app-in` for
entrances, `bl-drift`, `bl-sway`, `bl-sweep`) and the last definition wins, or add a name of your own and give it to an ambient
token. A kit's keyframes move only `transform` and `opacity` (nothing that repaints, such as `filter`, `box-shadow` or a colour),
and an ambient one should start and end at rest (`0%, 100% { transform: none }`), so it stops without a jump. The chart entrances
(`hl-*`) stay the app's. The caps hold for every kit: an ambient cycle of 8 s or more, two decorative loops on a page at most, none
on the graticule, a table or a chart.

The two example kits show it: **The Red Book** mutes the backdrop and the seal, drops the lift and the press, runs at `.8` and
redefines `app-in` in its `custom.css` so a panel settles like ink; **War of the Ring** smoulders by night (its own `wr-ember`
keyframe, `infinite`, and a glow on hover) and stands still by day, setting the ambient tokens per mode.

## The palette and the household's colours

Two hands are on a chart's colours, and each has its own part. **The kit sets the palette**: what `--series-1` … `--series-8` are,
by day and by night, and so what every chart's colours look like. **The household chooses which name gets which slot**
(Settings → Chart appearance, README "Chart colours and hidden names"): Housing is `series-1`, Sam is `series-3`, so they keep those
slots whatever their rank. A slot follows the kit, so a new kit recolours an assigned name with the kit's own hue for that slot, in
both modes, and the assignment stays. A name with no slot takes the palette in order, skipping the slots claimed in its dimension.

A household may also give a name a fixed colour (`#2f7f9a`), which no kit changes. The kit still decides whether it reads: a fixed
colour is checked against the kit in force, at 3:1 on `--surface-200` and at least ΔE 10 (OKLab) from `--success` and `--danger`, in
both modes, and Settings warns, naming the mode, when it falls short. After changing kits, look over Settings → Chart appearance for
those warnings; a palette slot never needs it.

## The marks

`mark.svg` is the full mark, drawn at 48 px and up (the sign-in card, the dashboard masthead); `mark-small.svg` is the cut for
the header and the browser tab, where fine detail would be lost. Each may have a night cut (`mark-dark.svg`,
`mark-small-dark.svg`). A kit with only a `mark.svg` is complete: the others fall back to it. Keep a mark square (any `viewBox`)
and give it its own ground, as the shipped seal has, so it reads on both the day and the night surface.

## Example kit: The Red Book

`examples/brand-kits/red-book/` is a complete alternative kit (a theme, a mark, a backdrop, its own words and five glyphs) after the Red Book of Westmarch, the ledger of the Shire: red
leather and gold leaf by night, parchment and red ink by day, Cinzel / EB Garamond / Courier Prime, a gold-tooled book for the
mark and a hand-drawn map for the login backdrop. Its `README.md` has the copy command, and `tests/test_contrast.py` checks it
alongside the built-in theme.

## Example kit: War of the Ring

`examples/brand-kits/war-of-the-ring/` uses the two modes for two sides: day is the West (Gondor's white stone, Rohan's
green and gold), night the Shadow (Mordor's soot and fire, Isengard's iron). It shows that `--login-backdrop` may differ per
mode (`backdrop-light.svg`, `backdrop-dark.svg`), while `mark.svg` is shared by both, so its mark, the Ring, is drawn to read on
either surface.
