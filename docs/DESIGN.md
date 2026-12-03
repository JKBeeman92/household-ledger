# The Bearings design system

Bearings is a monthly check-in for household money. A household sits down once a month, sees where it stands, decides what to
change, and keeps in view where it is heading. The brand says the same thing in the language of old navigation: a fix on a
chart, and a course drawn from it.

This file is the law the app's pages are judged by. It has three layers, and it matters which layer a rule belongs to:

| Layer | What it holds | Who may change it |
|---|---|---|
| **The rules** | Layout, components, patterns, plain control words, accessibility | This file, by a pull request |
| **The kit contract** | The tokens and files a brand kit must or may supply | This file; every kit must satisfy it |
| **A kit** | Values: colours, typefaces, marks, glyphs, flourish words | Whoever mounts a `BRAND_DIR` (`docs/BRANDING.md`) |

Bearings is the kit that ships. A page is never judged against Bearings' colours or its chart symbols, only against the rules
and the contract, so that The Red Book or any household's own kit is as lawful as the default.

Every rule has an id (`DS-SHEET-1`). The UX critique (`AGENTS.md`, "UX review") cites the id of the rule a finding breaks; a
finding that breaks no rule is a judgement, and is marked as one. Examples use the Gamgees of Bagshot Row.

## 1. The brand

- **DS-BRAND-1** The product is **Bearings**. The household's own name is shown beside it, never in place of it. On a phone
  the header leaves the name out (DS-NAV-2) and the dashboard's eyebrow names the household.
- **DS-BRAND-2** One idea runs through everything: *a fix and a course*. Where the household stands is a fix; where it is
  heading is a course; a goal is a waypoint. Nothing is added to a page that this idea cannot explain.
- **DS-BRAND-3** The feeling is a navigator's chart table: paper, ruled lines, measured marks. It is calm and exact. It is not
  playful, and it is not a pirate's map: no rope, no anchors as ornament, no parchment stains.

### The mark

The mark is a round seal cut from a portolan chart: a fix, rhumb lines fanning from it, the chosen bearing as a brass needle
reaching a waypoint, and a chart border.

| File | What | Use |
|---|---|---|
| `mark.svg`, `mark-dark.svg` | The Portolan seal, day and night | 48 px and up: sign-in card, dashboard masthead |
| `mark-small.svg`, `mark-small-dark.svg` | The small cut: ring, fix, needle, waypoint | Under 48 px: header, browser tab |
| `backdrop.svg` | The wind lattice | Backgrounds only |

- **DS-MARK-1** The full seal is never drawn under 48 px; below that the small cut is used.
- **DS-MARK-2** The lattice is a background and never stands as a logo.
- **DS-MARK-3** A mark carries its own ground, so it reads on any surface. Nothing is laid over it and it is not recoloured.

## 2. Words

- **DS-WORD-1** A control says plainly what it does: *Check-in*, *Close a month*, *Rebuild*, *Reconciled*. No kit may change
  the words a person acts on, and no nautical term replaces a plain one on a control, a heading or an error.
- **DS-WORD-2** Flourish belongs to the kit and lives in `words.json`. The keys are `name`, `tagline`, `dashboard_eyebrow`,
  `checkin_eyebrow`, `login_line` and `footer`, and there are no others: the eyebrows of working pages (Close a month, Settings,
  Reviews) are plain and typed. A page reads the six from `words`; it never types them. An eyebrow does not repeat the heading
  under it: on Close a month it names the latest budget month loaded (*Latest budget month: November 2026*).
- **DS-WORD-3** The same thing has the same name on every page. *Budget month*, *check-in*, *close a month*, *review*,
  *rebuild* and *reconciled* are fixed terms. The act of having the model read a month back is **Write review** (a second
  time, **Write review again**), and the page that chooses the model is **Review provider**, everywhere: never "generate",
  "provider settings" or "write one". How another budget tool's columns are read is its **source profile** (the **Sources** page, linked from Settings),
  set up on upload; **Item mapping** is only the rows that give each item a canonical name, a category and a flow (Settings →
  Item mapping). Neither is called a "mapping" alone. The row of per-person figures that no rule gives one person is **Joint** (DS-WORD-7)
  in its heading and in the words under it; an average's window (#236) is counted one way: the budget months averaged, the latest one included, so the pace, the
  emergency fund and the suggested plan say one count. Because the latest month is in its own average, a gap to that average reads
  smaller by 1/N than one to the other months alone; the Average card's How to read says so. The Last month headline's net is not
  this window: it is set against the twelve months before, the month left out, and says so (*the average of the 12 budget months
  before*); on the Last month tab an average, in a figure or a key, is never called *usual*: it says *average* (a decision's *usual payment* is a median, not an average). A window cut at a life event is written *the N budget months since {label}
  ({Nov 2026}), the household's new normal*, the bracket being the first month averaged (the event's own month, or the first loaded
  after it when that month is missing), the plain one *the last N budget months*, and one still to move *From {Aug 2026} averages
  move to the new normal: {label} ({Feb 2026})*, after the window it still uses, on the dashboard and in the check-in alike; a
  table header names it short: *(since Feb 2026)*, *(last 12 budget months)*. One average has one label: *Average* and *vs average*.
- **DS-WORD-4** Sentences are short and say what happened and what to do next. An error names the cause and the remedy; it
  does not apologise. No exclamation marks.
- **DS-WORD-5** Sentence case everywhere. Capitals with letter-spacing are for eyebrows and stamps only.
- **DS-WORD-6** Money is written with the household's currency and locale (`fmt`); dates as `1 Nov 2026`; a month as
  `November 2026` in a heading and `Nov 2026` in a table or on a chart. A missing figure is an em dash with the reason nearby,
  never a zero. What a person types into a field stays a plain number; what the page shows them is formatted. A field that takes
  money shows the household's currency mark inside its left edge (`.money-in`, `currency_symbol()`), which is not part of the value.
  On the server the filters do it (`app/formatting.py`): `|money` (`money(2)` for cents, `money(signed=True)` for a change),
  `|date`, `|datetime`, `|month`, `|month_short`, `|share`, `|number`, and `|plain` for a field's value; a flash uses
  `month_text()`. In script, `dash.fmt` and `HL.mo`. Both read the same CLDR data, so a figure reads alike on either side.
  A stored moment (a token's last use, a delivery, a build) is shown in UTC and says so: `|datetime` and `|clock` convert to UTC
  and end with "UTC" in a sentence (`1 Nov 2026, 14:05 UTC`); in a table the column head says "(UTC)" and the cells pass
  `zone=False`. `|date` on a stored moment gives its UTC day, so it agrees with `|datetime`. No page shows a server-local
  time, and nothing else says which zone a time is in. A duration is not a time: its column is *Took*.
- **DS-WORD-7** Between people in the household, figures only. A per-person figure (the By person card, the check-in's By person
  lines) has no verdict, stamp or verdict colour, and no word that ranks one person against another: never *over*, *under*, *more
  than their share*. The shared part is *Joint*, listed last.

## 3. Foundations (the kit contract)

A kit's `theme.css` defines every token below for night (`:root`) and day (`:root[data-theme="light"]`). `app.css` and the
pages use tokens only.

- **DS-TOKEN-1** No page, stylesheet or script names a colour, a typeface or a font size of its own. (`tests/test_design_system.py`.)
- **DS-TOKEN-2** One vocabulary. The names below are the only token names; no page keeps aliases for them.

### Colour roles

| Token | Role |
|---|---|
| `--surface-100` | Chart paper: the page |
| `--surface-200` | A sheet: panels, cards |
| `--surface-300` | Shoal: inputs, resting tabs, hover, popovers |
| `--surface-000` | The deepest ground: print |
| `--line`, `--line-strong` | A ruled line inside a sheet; a border that must be seen (3:1) |
| `--ink`, `--ink-muted`, `--ink-faint` | Text, secondary text, footer text; sheet borders are `--ink` |
| `--accent`, `--accent-hover`, `--accent-soft`, `--on-accent` | Actions, links, the current page, plotted data |
| `--accent-2`, `--accent-2-deep`, `--accent-2-text`, `--on-accent-2` | Destinations only: goals, waypoints, reference lines, eyebrows |
| `--success`, `--warning`, `--danger`, `--info`, `--on-status` | Verdicts |
| `--series-1` … `--series-8` | Chart series, in this order on every chart, unless the household gives a name a slot (DS-CHART-4) |
| `--chart-grid`, `--chart-axis`, `--chart-reference`, `--graticule` | Chart furniture, and the page's grid. Axis and reference lines are chart marks (3:1 on a sheet); the grid and graticule are faint guides and are not |
| `--focus` | The focus ring |

- **DS-COLOR-1** The accent is never a verdict. A kit's `--accent` and `--accent-2` should stand clear of its `--success`,
  `--warning` and `--danger`, so that a selected tab does not read as good news.
- **DS-COLOR-2** `--accent-2` marks a destination and nothing else. It is not used for emphasis.
- **DS-COLOR-3** Every pair the app draws meets WCAG 2.1 AA: 4.5:1 for text, 3:1 for borders, focus rings and chart marks.
  The pairs are listed once, in `app/brand_check.py`; a new combination is added there.
- **DS-COLOR-4** Nothing is told by colour alone. A verdict has a word or a sign beside its colour.

### Type

Three roles: `--font-display` (headings, large figures), `--font-sans` (text and controls), `--font-mono` (dates, amounts in
tables, code). One scale: `--text-caption` 13, `--text-small` 14, `--text-body` 16, `--text-heading` 19, `--text-title` 28, and one display step for the page's headline figure, `--text-display` 48 (a kit sets its own).
Weights: `--weight-heading`, `--weight-strong`. Capitals: `--tracking-caps`. A kit written before these tokens gets the
fallbacks at the top of `app.css`, which are this scale and the shipped kit's tracking. Labels, definition terms and other
strong text use `--weight-strong`, not a typed weight. The wordmark, the current nav tab, `.eyebrow`, `.login h1` and
`.status-chip` still type 700; they move to tokens in a later change.

- **DS-TYPE-1** Sizes come from the scale. Nothing is set below `--text-caption`.
- **DS-TYPE-2** Headings and headline figures are in the display face; nothing else is.
- **DS-TYPE-3** Figures that are compared down a column are tabular and right-aligned. A mark on some rows (an estimate) sits in
  a slot every row keeps, explained once under the table, so it never pushes one row's digits out of line.
- **DS-TYPE-4** Running text is no wider than 75 characters.
- **DS-TYPE-5** The shipped kit serves its own font files. The app calls no outside host for type.
- **DS-TYPE-6** A titled section inside a check-in step is a heading, `h2.sub` (a step's title is its summary, not a heading),
  never a strong paragraph: every one is in a screen reader's list of headings, and they all look alike.

### Space, shape, motion

Spacing `--space-1 2 3 4 6 8 12 16` (4 to 64 px). Radius `--radius-sm md lg full`. Breakpoints: phone at 600 px, small at 820 px.

Motion `--dur-fast` 120 ms, `--dur` 220 ms, `--dur-slow` 300 ms, `--ease`, `--ease-exit`, scaled by `--motion-scale` (1);
sequences step by `--stagger` (40 ms), entrances travel `--rise` (4 px). Hover and press: `--dur-hover` (`--dur-fast`),
`--hover-lift` (0 px; Bearings 1 px, how far a button rises under the pointer), `--press-scale` (.98, `1` turns the press off),
`--hover-tint` (6%, the ink mixed into a hovered tab, row or summary), `--hover-glow` (`none`, a shadow that fades in on a layer
of its own), `--hover-dim` (.45, the opacity of a chart's other marks while one is inspected). Ambient: `--ambient-backdrop`,
`--ambient-mark`, `--ambient-busy` (keyframe names; `none` mutes), `--dur-ambient` 24 s, `--ambient-count` 3 (or `infinite`),
`--ease-ambient`, `--dur-busy` 1.4 s. A kit written before these gets the fallbacks at the top of `app.css`.
A kit sets how motion looks (the tokens, and in `custom.css` the keyframes it names or redefines: `app-in`, `bl-drift`, `bl-sway`,
`bl-sweep`); the app sets where motion happens, and the viewer sets how much.

- **DS-SPACE-1** Gaps and padding come from the spacing scale. A page spaces itself with the classes in `app.css` built from it (`.mt-3`, `.mb-2`, `.measure`, `.page-title`), never an inline `style`; only a custom property that carries data (`style="--edge: var(--success)"`) may be set inline. Buttons and links set side by side sit in a row that spaces them from the scale and keeps the gap when it wraps (`.linkrow`), never apart by a bare space.
- **DS-SHAPE-1** Sheets and controls are square-cornered, within what the kit's radius allows; only a count or a person is round.
- **DS-MOTION-1** Motion has a job: it shows where something came from, what changed, what will answer the pointer, or that the
  app is at work. An entrance, exit or piece of feedback lasts no longer than `--dur-slow`. A sequence steps by `--stagger` at
  most six times.
- **DS-MOTION-2** One switch: `<html data-motion>` is `lively`, `calm` or `still`, and is set before the page paints. A choice
  stored in this browser wins; with none stored, a system that asks for reduced motion gets `still`, and any other gets `lively`.
  Under `still` nothing animates or transitions. `calm` keeps feedback, entrances and a running job's bar but has no other loops,
  and no lifts, staggers or per-mark chart motion. No kit and no `custom.css` can make anything move under `still`. The switch is in the header of every
  page and in a corner of the sign-in card; it cycles Lively, Calm, Still and keeps the choice in this browser.
- **DS-MOTION-3** Ambient motion runs only on the sign-in backdrop and mark and the dashboard masthead's mark (in `lively`), and
  on a running job's bar (in `calm` and `lively`: the build, a review being written). It moves by transform or opacity, never
  flashes, and never runs on the graticule, a table, a figure or a chart. A decorative cycle takes at least 8 s and rests after
  `--ambient-count` cycles (a kit may choose `infinite`; the motion switch is the pause), and no page has more than two decorative
  loops. A job's bar sweeps every `--dur-busy` until the job's state changes; the stamp beside it says the same in words. The
  header's mark sways once under the pointer or focus, never by itself, since it is on every page.
- **DS-MOTION-4** Hover is decoration. Every hover effect also answers `:focus-visible` (a row: `:focus-within`), so the
  keyboard sees what the pointer sees; a chart's marks are the one exception, because the keyboard reads their figures in the
  table after the chart (DS-CHART-5). Only something that acts lifts or presses, and a lift needs `(hover: hover)`, so a touch
  screen never keeps one. What hover or focus reveals (a chart's tip, a definition) rises in, stays while the pointer is over it,
  fades out, and Esc dismisses it; a tap anywhere else dismisses one a tap opened. The focus ring appears at once and never
  animates. An edit grid's row is tinted at once.
- **DS-MOTION-5** Durations, delays, distances and easing come from the tokens, in CSS and in script. A per-item delay is `--i`
  times `--stagger`. Only transform and opacity travel; a control's or a row's colours and a link's underline may fade as feedback, and a chart's
  entrance may wipe once with `clip-path`. Nothing animates `filter`, `box-shadow` (a glow fades in on its own layer) or a size.
  A table row never has an entrance.
- **DS-MOTION-6** A redraw is not an arrival. A chart plays its entrance on its first draw with data and when its data changes,
  never on a resize, a change of day and night, or a tab shown again.
- **DS-LAYOUT-1** Every page works at 390 px with no sideways scroll of the page; a wide table scrolls inside its own box.
- **DS-LAYOUT-2** Every control is at least 44 px tall on a phone. A link inside a sentence is exempt; a link that stands alone is not.

### Glyphs

`/static/glyphs.svg` is the default set: plain, with no theme. A kit's `glyphs.svg` replaces any of them by id; what it leaves
out falls back. Ids: `dashboard check-in close-month reviews settings day night motion motion-calm motion-still sign-out savings-rate net-worth emergency-fund`.

- **DS-GLYPH-1** A glyph is drawn on a 24 px grid in one line weight (`--glyph-weight`), in the colour of the text beside it.
- **DS-GLYPH-2** A glyph always sits beside its label and is hidden from assistive technology. It is never the only name a
  control has. One exception, on a phone: the header's administration buttons and the sign-in card's motion switch show the
  glyph alone (DS-NAV-2), and the label stays in the button as screen-reader text (`.lbl`), so it is still the control's name.
  The little marks in a chart's key (a ring, a dot, a dash, a symbol) are not glyphs: they are `.key-mark`, hidden from
  assistive technology, and the words beside them say the same.
- **DS-GLYPH-3** A kit replaces glyphs; it does not add destinations. A new glyph id is added here first.

## 4. Components

### Sheets

- **DS-SHEET-1** A page's content lies on sheets (`.panel`): the sheet surface, an ink border, and a second rule just inside
  it, as a chart has.
- **DS-SHEET-2** A card inside a sheet or a grid of figures (`.card`) has one rule, not two. Rules are not nested three deep.
- **DS-SHEET-3** A set piece may lie on a stack of earlier sheets (`.sheet-stack`): the sign-in card, and the one sheet a
  page is about. Working pages (Settings, the editors, long tables) stay flat.
- **DS-SHEET-4** A month is a page. Where a page shows one month, the way to its neighbours is at the foot of the sheet,
  earlier at the left and later at the right. They are links that name the month (*← May 2026*, *July 2026 →*), and an end of
  the loaded months has no link. The check-in is that page; on the dashboard the Last month tab is the one month it shows, so it
  turns back to the month before (an editor's link to that month's check-in) and has no later month to turn to.

### Header and navigation

- **DS-NAV-1** The monthly pages are index tabs at the left, standing on a ruled line: Dashboard, Check-in, Close a month,
  Reviews. The current tab is cut from the page and joins it.
- **DS-NAV-2** Administration sits apart at the right: Settings, the day and night switch, the motion switch, Sign out. Each
  is a bordered button, so that it does not melt into the paper. On a phone they show their glyph alone and share the
  wordmark's row, so the header is two rows (the wordmark and administration, then the tabs) and the household's name is left
  out of it. A kit's longer name wraps at a word inside the wordmark rather than push administration onto a row of its own.
- **DS-NAV-3** The day and night switch names the mode it will change to. The motion switch shows the setting it is on and
  names that and the one it will change to (*Motion: Lively. Switch to Calm*). It shows it in its glyph as well as its label
  (`motion`, `motion-calm`, `motion-still`), so a phone, which shows the glyph alone, still shows it; a press is said once in a
  status region (*Motion: Calm*).
- **DS-NAV-4** Tabs within a page keep their place in the URL hash, and follow the ARIA tab pattern.
- **DS-NAV-5** A selected tab looks the same wherever tabs appear: the accent ground with `--on-accent` text for tabs inside
  a page; the cut tab for the header.
- **DS-NAV-6** A link or a form sent to a `#fragment` lands there, at a phone's width as at a desk's. Nothing the shell runs
  on load moves the page (bringing the current header tab into view scrolls only the tab row, sideways). A page scrolls on
  load only to what its URL names: the `#fragment`, or the `?focus` row or rejected field a save returned to. A form sent to a
  fragment gives every outcome it can show that id, the result and the reason there is none; that element opens with a
  heading and takes focus (`tabindex="-1"`), so a keyboard or screen-reader user lands there too. The current header tab is
  brought back into view when the window's width changes (a rotation), not only on load.
- **DS-NAV-7** The header names the app and, wider than a phone, the household; the footer does not repeat them. It carries the kit's
  `footer` words and, when `FEEDBACK_REPO` is set, the **Suggest a feature** link, nothing else; a page with a footnote of its own (the
  dashboard's, on where its figures come from) leaves it out and ends its footnote with that link instead.
- **DS-NAV-8** On a phone a strip of tabs is one row that scrolls sideways; it never wraps into rows that push the panel below
  the fold. The selected tab is scrolled into view, and a tab's name is its words alone: a count is read after a comma, and a
  state such as *not saved* is its description, not part of its name (DS-A11Y-2). A tab whose sub-tab holds an edit not
  saved carries the same mark, so leaving for another tab never hides it.

### Controls

- **DS-BTN-1** A button has a visible border and a ground. One primary button (`.btn.primary`, the accent) to a view; the
  rest are plain.
- **DS-BTN-2** A button's label is a verb and its object: *Close the month*, not *Submit*. In a table, where the row is the
  object, a bare verb (*Edit*, *Delete*) is allowed if the button's accessible name adds the row (*Edit Groceries*). A button
  never shares its word with a status: the stamp says *Done*, the button says *Finish the check-in*.
- **DS-BTN-3** A control that is locked says why beside it, in visible words that also say when it unlocks (*A rebuild is
  running; this unlocks when it finishes.*), and points at them with `aria-describedby`. A `title` alone is not a reason: touch
  never shows it. Several locked controls in one panel may share one line, if that line is in view beside them: controls inside a
  `<details>` get their own line inside it, since a closed `<details>` hides them from a line outside it.
- **DS-FORM-1** A field has a visible label above it, a shoal ground and a strong border. An error sits under its field in
  words, and the field is marked `aria-invalid`. A form whose fields are all required says so in one line above them
  (*All four fields are required.*) rather than with a marker on each label.
- **DS-FORM-2** A form that cannot be saved as it stands (an uploaded file that could not be read) does not show its fields or
  its save button. Its message names the cause and the remedy, and the one action that works (*Discard these files*) sits
  directly under that message, not at the foot of the page.
- **DS-FORM-3** A form that repeats a group of fields (a review's sections) puts each group in a `<fieldset>` whose legend
  names it (*Section 2*); the labels inside say only what the field is (*Heading*, *Text*). A blank group offered for adding
  one more says so in its legend (*Add a section (optional)*) and in a line under it, so it never reads as one left unfilled.
  A group the person cleared that comes back after a refused save says it will go (*Section 2 (will be removed)*) the same way.
- **DS-FORM-4** A page that is a question (*Write the November 2026 review?*) asks it only when the page can answer it. When
  it cannot (the month is not built), the heading says so as a statement, the words say why and what to do, and the remedy
  is the one primary button.
- **DS-FOCUS-1** Keyboard focus is a 2 px `--focus` ring, 2 px off the control, on every control without exception: buttons,
  fields, links, the wordmark and disclosure summaries. A box that scrolls keeps room for the ring of what is inside it.

### Figures, tables, status

- **DS-TILE-1** A headline figure is a label, the figure in the display face, and one line saying what it is compared with.
- **DS-TABLE-1** A table has a strong rule under its head and light rules between rows; numbers right, words left.
- **DS-TABLE-2** A short table (four columns or fewer) fits at 390 px without scrolling: its name column and heads wrap, and a
  row's notes (*new this quarter*, a stamp) sit on a second line under the name, never under a figure, so the column the table
  is for is in view at first sight.
- **DS-STATUS-1** A status is a stamp (`.status-chip`): a word in spaced capitals inside a double rule, in the verdict's colour.
  The word is fixed (DS-WORD-1): on the dashboard a gauge or a month against its plan says *On track*, *Needs a look* or
  *No goal set*, and the amount beside it (*$630 short*, *over the cap*) is plain text, not a second pill. A list does not stamp
  every row that is still waiting: what is left is counted once, above the list, with one stamp (*To confirm* 2 of 6 balances),
  and a row is stamped only once it is done or needs a look of its own.
- **DS-STATUS-2** A savings envelope (a category of the `goal_savings_groups` rule) is judged one way on every page: what it
  did not move out is still set aside, as the tax, yearly-bill and purchase figures count it. So it is never stamped against its plan
  and never called *short*: its chip says what it moved out and what is still set aside (*Savings $300 moved out · $630 still set
  aside*), its bars are in the neutral colour, it is left out of *Before setting next month*, its suggested plan is its plan, and a
  headline that beats its plan says how much of the gain is still set aside. What it did move out stays its *spent* (an Emergency
  Fund paid into a savings account).
- **DS-FLASH-1** After a save, a flash at the top of the page says what was saved, in the past tense, and the page returns to
  where the person was.
- **DS-FLASH-2** A flash a route sets with `flash()` opens with a stamp that gives its verdict in a word (DS-COLOR-4): *Done* for
  `ok`, *Check* for `warn`, *Not done* for `bad`. `base.html` adds the stamp from the kind, so a route writes only the sentence. An
  action that happened but wants a look (a rebuild already running, a rebuild that does not reconcile, a value saved with a caveat)
  is `warn`, never `bad` (nor `ok`). A `.flash` that a template or script writes itself has no stamp, so its first words carry the verdict:
  the sign-in page (*You are signed out.*, *Not signed in:*), the upload mapping page (*Not saved:*, *Not read:*), the check-in
  error (*Could not mark …*) and the messages a Settings grid writes in its own status line (DS-FLASH-3), or in `#rowstatus` where it has none (*Saved*, *Saved, but
  check:* in the warning colour, *Row not saved:*, *Row not deleted:*). The rebuild and stale-data banners give no verdict on an
  action; their first sentence states what is out of date. A flash's sentence is true on the page it lands on: a build summary
  that says *listed below* is not repeated on a page without that list; the flash names where the list is instead.
- **DS-FLASH-3** A save that stays on the page (a row of a Settings grid) is answered beside what was saved, not only at the
  top of the page: the row is marked *Saved* for a moment, and the grid's own status line, above its table, says what happened
  to which row (*Saved “Groceries”.*, *Row deleted: “Groceries”.*) and, only when the dashboard needs a rebuild to show it,
  says so and carries **Rebuild now**; never beside an error. Once written, the line stays in view while the grid scrolls.

### Charts

- **DS-CHART-1** Months that have happened are fixes: a ring with a dot, joined by a solid track.
- **DS-CHART-2** What has not happened is a dotted course.
- **DS-CHART-3** A goal is a filled waypoint in `--accent-2`, with its name and amount beside it. Where the plot has room, the words
  sit right of the dot, in a column the chart keeps past its last month, so no label covers a series' fix. A label moved off its own level
  so it does not overprint another gets a short leader to its dot. Where the plot is too narrow for the words (a phone), each dot
  carries a number instead, and a list under the plot gives each number's name and amount; a lone goal keeps its words. Goals
  whose dots would touch (levels closer than a dot's width, or a number's height on a phone) share one marker, a capsule spanning
  their levels, and on a phone one number in the column right of the markers, never over a series. A chart with waypoints passes over
  `--series-2`, which a kit may set to `--accent-2`'s colour (the shipped kit does), so no series reads as a goal.
- **DS-CHART-4** Series take `--series-1` to `--series-8` in order, on every chart. A chart coloured by a name (a category, an
  employer, a person, a debt, an account type, a catch-all item, a life-event kind) asks `dash.colorFor(dimension, name, i)`, never the
  palette by position: a name the household gave a colour (Settings → Chart appearance) keeps it on every chart, period and mode,
  and the rest take the palette in order, passing over the slots claimed in that dimension. A name's place counts hidden names, so
  hiding one recolours none.
- **DS-CHART-5** Every chart can be read without seeing it: a caption that states the finding, and its figures as a table.
- **DS-CHART-6** A chart that leaves out names the household hid says how many, under its plot: a plain button, *2 hidden · show*,
  which shows them on that chart for that viewer only (remembered like the period filter) and reads *2 hidden, shown here · hide*
  while they show. Hiding is display only: a total, a tooltip's total, a net line or a table never leaves a hidden name out, and a
  chart's finding (DS-CHART-5) that names one the chart leaves out says so: *Dining (hidden on the chart)*. A
  life-event kind is never hidden (a colour only, #235): an event leaves a timeline by its own switch (DS-CHART-7), so no note counts one.
- **DS-CHART-7** A life event is a marker at the top of a timeline: a dashed line down the plot and a dot in its kind's colour.
  Events within one month of each other are one marker, a ring round their count, so a crowded season is at most one marker a
  month. Every marker is a button over its dot (a keyboard reaches it, a tap opens it, its name lists every event it holds), 44 px
  tall and 24 px wide (DS-LAYOUT-2, WCAG 2.5.8); markers closer than 24 px merge, so no two buttons overlap at any width. An event
  switched off the chart (Settings → Life events, the household's one switch) is drawn nowhere and listed under the chart as *not on
  the chart*; it is not a hidden name, so *show* (DS-CHART-6) never brings it back. The kind and person chips are each viewer's filter,
  never a setting. The list says why any event has no marker (*not on the chart*, *before the chart's first month*). What is still to
  come sits in a *Coming up* strip after the last month, dotted (DS-CHART-2), never as a marker off the end of the axis; the strip
  draws 12 months, and its list keeps every later row too.

## 5. Patterns

- **DS-LIST-1** A list that grows with the household's data is the last thing in its panel, or sits behind a count
  (`AGENTS.md`, "Long lists").
- **DS-EMPTY-1** An empty state says what will appear and what to do first, with the button that does it.
- **DS-BACK-1** A page opened from Settings (Sources, API tokens, Webhooks, Review provider, CPI, Suggest a feature) has *Back to
  Settings* as a link of its own (`a.back`) right under its intro, never at the end of a paragraph, so it is in the same place and a
  full target on a phone. A sub-page does the same with its parent's name (*Back to Reviews*, *Back to Item mapping*).
- **DS-ONCE-1** A page that shows something once (a new API token) is the answer to a POST, and a reload or Back never repeats
  that POST: the page turns its own history entry into a GET of the list, so a reload lists what exists and creates nothing.
- **DS-FIRST-1** The first view of every page answers its question before it explains itself: the figure, then the method.
- **DS-MONTH-1** Budget month, not calendar month, everywhere; the term carries its definition.

## 6. Accessibility

WCAG 2.1 AA is the floor (DS-COLOR-3, DS-COLOR-4, DS-FOCUS-1, DS-LAYOUT-2, DS-GLYPH-2, DS-CHART-5, DS-MOTION-1, DS-MOTION-2, DS-MOTION-3, DS-MOTION-4), and:

- **DS-A11Y-1** Everything works from the keyboard, in an order that follows the page.
- **DS-A11Y-2** Every control has a name that says what it does, without its neighbours.
- **DS-A11Y-3** Both modes are designed. Night is not day inverted.
- **DS-A11Y-4** Every page has one `<main>`, and a skip link to it is the first thing the keyboard reaches.
- **DS-A11Y-5** After an action in a list (save, cancel, delete), focus stays with the row or its neighbour; it never falls
  to the top of the page.
- **DS-A11Y-6** A live region (`role="status"`, `aria-live`) holds only the sentence whose change is news. A count that ticks
  while it waits (the review's elapsed time) sits outside it, so a screen reader is not read a new number every second.
- **DS-ERROR-1** A page that cannot be shown (not found, not allowed, an expired form) keeps the header, says what happened
  in plain words, and offers the way back.

## 7. What a kit supplies

| File | Required | Falls back to |
|---|---|---|
| `theme.css` | yes, to be a kit | The contract tokens for both modes |
| `words.json` | no | The plain words in `app/brand_kit.py` |
| `glyphs.svg` | no | The default set, glyph by glyph |
| `mark.svg` | no | Bearings' seal |
| `mark-small.svg`, `mark-dark.svg`, `mark-small-dark.svg` | no | The kit's nearest mark |
| `backdrop.svg`, `custom.css`, font files | no | None needed |

A directory with a `theme.css` is its own kit: what it leaves out falls back to the plain defaults, not to Bearings' chart
symbols or wording. `docs/BRANDING.md` has the steps; `examples/brand-kits/` has two kits that follow them.

## 8. Not yet in keeping

The system was written after the app. These parts of the app break a rule today; a change that touches one of them mends it,
and the critique reports them only on the surfaces a change touches. Each row names the issue that will mend it.

Nothing is listed now: the dashboard was brought into keeping in #191. A part found out of keeping is added here as a row of
*Where, Rule, What is wrong, Issue*.
