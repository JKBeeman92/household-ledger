/* dash-shim.js — a small stand-in for the Dashboard artifact runtime, so the chart code runs unchanged.
   dash.data(id) -> {status, data}; dash.draw(name, fn); dash.calc(id, {inputs, fn}); dash.onData(fn);
   dash.params()/setParams()/resetParams(); dash.colors; dash.colorFor(dimension, name, i, skip, order)/colorsFor()/assigned()/hidden() (#132); dash.setLink(name).
   Data comes from /api/datasets. */
(() => {
  const draws = new Map();      // name -> fn
  const calcs = new Map();      // id -> {inputs, fn, value, dirty}
  const onData = [];
  const datasets = {};          // id -> rows
  let status = 'loading';
  let params = {};
  try { params = JSON.parse(localStorage.getItem('dash.params') || '{}'); } catch (e) { params = {}; }
  const defaults = { dollars: 'nominal' };

  const tokens = ['--series-1', '--series-2', '--series-3', '--series-4', '--series-5', '--series-6', '--series-7', '--series-8'];
  const readColors = () => { const cs = getComputedStyle(document.documentElement); return tokens.map((t) => cs.getPropertyValue(t).trim() || '#888'); };

  // Chart appearance (#132): the household's colour and hide switch per name, delivered once in <script id="ledger-appearance"> as
  // {dimension: {name: {color, hidden}}}. A colour is a palette slot ('series-3', which follows the kit per mode) or a fixed CSS colour.
  let look = null;
  const appearance = () => { if (look) return look; try { look = JSON.parse((document.getElementById('ledger-appearance') || {}).textContent || '{}') || {}; } catch (e) { look = {}; } return look; };
  const slotOf = (c) => { const m = /^series-([1-8])$/.exec(c || ''); return m ? Number(m[1]) - 1 : null; };
  const entry = (dimension, name) => (appearance()[dimension] || {})[name] || null;
  const assigned = (dimension, name, pal = readColors()) => { const a = entry(dimension, name); if (!a || !a.color) return null; const s = slotOf(a.color); return s == null ? a.color : pal[s]; };
  // the assigned colour, else a palette colour (from `skip` on: people start later, off the good/bad hues) passing over the slots other
  // names in this dimension have claimed, so two names never share a colour by accident. `order` is the chart's full order of names
  // (hidden ones included, so hiding recolours none) and `i` this name's place in it: an unassigned name takes the free slot matching
  // its rank among the names in `order` with no colour of their own, not its rank in the whole order, or a claimed slot would leave
  // two unassigned names 8 - k apart sharing one (#132 review). With no rows that rank is i, so this is colors[(i + skip) % 8], the
  // positional colour every chart used before. Without `order` the rank is i itself (callers that colour a single name).
  const colorFor = (dimension, name, i, skip = 0, order = null) => {
    const pal = readColors(), own = assigned(dimension, name, pal); if (own) return own;
    const claimed = new Set(Object.values(appearance()[dimension] || {}).map((a) => slotOf(a && a.color)).filter((s) => s != null));
    const seq = pal.map((_, k) => (k + skip) % pal.length), free = seq.filter((k) => !claimed.has(k));
    const use = free.length ? free : seq;   // all eight claimed: positional again, rather than no colour
    const rank = order ? order.slice(0, i).filter((n) => !assigned(dimension, n, pal)).length : i;
    return pal[use[((rank % use.length) + use.length) % use.length]];
  };
  // every name's colour in one go, for a chart that colours a whole order: Map name -> colour
  const colorsFor = (dimension, names, skip = 0) => new Map(names.map((n, i) => [n, colorFor(dimension, n, i, skip, names)]));

  const calcValue = (id, seen = new Set()) => {
    const c = calcs.get(id); if (!c) return undefined;
    if (!c.dirty) return c.value;
    if (seen.has(id)) throw new Error('calc cycle at ' + id); seen.add(id);
    const args = c.inputs.map((i) => calcs.has(i) ? calcValue(i, seen) : datasets[i]);
    if (args.some((a) => a === undefined)) return undefined;
    c.value = c.fn(...args); c.dirty = false; return c.value;
  };
  const invalidate = () => { for (const c of calcs.values()) c.dirty = true; };

  // Currency and locale come from the household setting, delivered once in <meta name="ledger-currency|ledger-locale">.
  const meta = (n, d) => { const e = document.querySelector(`meta[name="ledger-${n}"]`); return (e && e.content) || d; };
  const currency = meta('currency', 'USD'), locale = meta('locale', 'en-US');
  const nf = (o) => { try { return new Intl.NumberFormat(locale, o); } catch (e) { return new Intl.NumberFormat('en-US', o); } };
  const cur = (o) => { try { return nf({ style: 'currency', currency, ...o }); } catch (e) { return nf({ style: 'currency', currency: 'USD', ...o }); } };
  // a minus is U+2212, as the server's filters write it (app/formatting.py), so a figure reads alike on either side (DS-WORD-6)
  const fixed = (f) => (v) => f.format(v).replace(/-/g, '\u2212');
  const dateFmt = (() => { try { return new Intl.DateTimeFormat(locale, { month: 'short', year: 'numeric', timeZone: 'UTC' }); } catch (e) { return new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' }); } })();
  const fmt = {
    money0: fixed(cur({ minimumFractionDigits: 0, maximumFractionDigits: 0 })),
    money2: fixed(cur({})),
    signed0: fixed(cur({ minimumFractionDigits: 0, maximumFractionDigits: 0, signDisplay: 'exceptZero' })),   // a change: +$12, −$12, $0
    signed2: fixed(cur({ signDisplay: 'exceptZero' })),   // a change in cents: +$0.12, −$0.12, $0.00
    compact: fixed(cur({ notation: 'compact', maximumFractionDigits: 1 })),
    num: fixed(nf({})),
    dec: (n, signed) => fixed(nf({ minimumFractionDigits: n, maximumFractionDigits: n, signDisplay: signed ? 'exceptZero' : 'auto' })),
    pct: (n, signed) => fixed(nf({ style: 'percent', minimumFractionDigits: n, maximumFractionDigits: n, signDisplay: signed ? 'exceptZero' : 'auto' })),   // a change: +5%, −5%, 0%
    month: (d) => dateFmt.format(d),
  };

  const dash = {
    currency, locale, fmt,
    get colors() { return readColors(); },
    colorFor, colorsFor, assigned: (dimension, name) => assigned(dimension, name),
    hidden(dimension, name) { const a = entry(dimension, name); return !!(a && a.hidden); },
    data(id) {
      if (status !== 'ok') return { status, data: [], columns: [], meta: [] };
      if (calcs.has(id)) { const v = calcValue(id); return v === undefined ? { status: 'loading', data: [] } : { status: 'ok', data: v, columns: v.length ? Object.keys(v[0]) : [], meta: [] }; }
      const d = datasets[id];
      return d ? { status: 'ok', data: d, columns: d.length ? Object.keys(d[0]) : [], meta: [] } : { status: 'missing', data: [] };
    },
    calc(id, spec) { calcs.set(id, { inputs: spec.inputs, fn: spec.fn, title: spec.title, description: spec.description, value: undefined, dirty: true }); },
    loader() {},
    draw(name, fn) {
      if (fn) draws.set(name, fn);
      for (const el of document.querySelectorAll(`[data-draw="${name}"]`)) if (!el.closest('[hidden]')) drawOne(name, el);
    },
    onData(fn) { onData.push(fn); if (status === 'ok') { try { fn(); } catch (e) { console.error(e); } } },
    params() { return { ...defaults, ...params }; },
    setParams(p) { for (const [k, v] of Object.entries(p)) { if (v == null) delete params[k]; else params[k] = v; } try { localStorage.setItem('dash.params', JSON.stringify(params)); } catch (e) {} fresh(); redraw(); },
    resetParams() { params = {}; try { localStorage.removeItem('dash.params'); } catch (e) {} fresh(); redraw(); },
    setLink(name) { if (name && location.hash !== '#' + name) history.replaceState(null, '', '#' + name); },
    refresh() { load(); },
    _redraw: null,
  };

  // A redraw is not an arrival (DS-MOTION-6): every drawing goes through drawOne, which plays a chart's entrance on its first draw
  // with data only. A later draw (a resize, day and night, a tab shown again) marks the element data-still in the same task, so
  // the new SVG is styled without its entrance. New data or new parameters clear data-drawn (fresh), and the entrance plays again.
  // An element that only now has a width (its tab was just shown) was drawn a moment ago by the tab's own redraw, so the resize
  // that follows keeps whatever that draw chose (keep): an entrance on its first showing, none on a later one.
  const drawOne = (name, el, keep) => {
    const again = el.dataset.drawn === '1';
    if (!keep) { if (again) el.dataset.still = ''; else delete el.dataset.still; }
    try { (draws.get(name) || (() => {}))(el); } catch (e) { console.error('draw', name, e); el.textContent = '—'; return; }
    if (!again && status === 'ok') el.dataset.drawn = '1';
  };
  const fresh = () => { for (const el of document.querySelectorAll('[data-draw][data-drawn]')) delete el.dataset.drawn; };
  const redraw = () => { for (const fn of onData) { try { fn(); } catch (e) { console.error(e); } } for (const name of draws.keys()) dash.draw(name); };
  dash._redraw = redraw;

  const load = async () => {
    status = 'loading';
    try {
      const r = await fetch('/api/datasets', { credentials: 'same-origin' });
      if (r.status === 401) { location.href = '/login?next=' + encodeURIComponent(location.pathname + location.hash); return; }
      const j = await r.json();
      for (const [k, v] of Object.entries(j)) datasets[k] = v;
      invalidate(); fresh(); status = 'ok';
    } catch (e) { console.error('load', e); status = 'error'; }
    redraw();
  };

  // redraw drawings whose element changed width (charts size from clientWidth); a change of height alone is the drawing itself
  const widths = new WeakMap();
  const ro = new ResizeObserver((entries) => {
    for (const en of entries) {
      const el = en.target, n = el.dataset.draw, w = en.contentRect.width, was = widths.get(el); widths.set(el, w);
      if (n && w !== was && !el.closest('[hidden]')) drawOne(n, el, !was);
    }
  });
  const observeAll = () => { for (const el of document.querySelectorAll('[data-draw]')) ro.observe(el); };

  window.dash = dash;
  window.addEventListener('DOMContentLoaded', () => {
    observeAll(); load();
    // when a section is un-hidden (tab switch), draw everything inside it — inline elements never trigger ResizeObserver
    new MutationObserver((muts) => {
      if (status !== 'ok') return;
      for (const m of muts) { if (!m.target.hidden) for (const el of m.target.querySelectorAll('[data-draw]')) if (!el.closest('[hidden]')) drawOne(el.dataset.draw, el); }
    }).observe(document.body, { attributes: true, attributeFilter: ['hidden'], subtree: true });
  });
  // theme switch: redraw so chart colors follow the tokens
  new MutationObserver(() => { if (status === 'ok') redraw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
})();
