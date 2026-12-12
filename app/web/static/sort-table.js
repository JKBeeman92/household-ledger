/* sort-table.js — sort buttons on the dashboard's longer tables (#332), as the Settings grids have them (settings.js).
   A <table data-sortable> gets a button.sortbtn in each head cell once it has two rows or more; pressing one sorts the body by
   that column, ascending, then descending, then back to the order the page drew; aria-sort says which. A column sorts as numbers
   when every filled cell reads as one ($1,234, −$12, 7%); otherwise as words. A cell's data-v, when it has one, is what it sorts
   by (a month's YYYY-MM behind "Jan 2025", a figure behind a mark); otherwise its first line, so a note under a figure (5 months)
   does not count. An empty cell (—) sorts last either way.
   The dashboard redraws a table's body (and a pivot its head) whenever a switch changes: the chosen sort is applied again to the
   new rows, and a head cell a draw has replaced gets its button back. A row that is the table's whole message (one cell across
   every column) is never sorted, and a table of fewer than two rows has no buttons: there is nothing to put in order. */
(() => {
  const NUM = /^[−\-+]?\s*[^\w\s−\-+]{0,3}\s*\d[\d.,]*\s*%?(?=\s|$)/;   // a sign, a currency symbol (never a letter: "Jun 2026" is words), digits, then a space or the end ("2025-01" is words)
  const firstLine = (cell) => {
    if (cell.hasAttribute('data-v')) return cell.getAttribute('data-v');
    let s = '';
    for (const n of cell.childNodes) { if (n.nodeName === 'BR') break; s += n.textContent; }
    return s.trim();
  };
  const number = (s) => {
    if (!s || s === '—') return null;
    const m = s.match(NUM); if (!m) return NaN;
    const t = m[0].replace(/[^\d.,]/g, ''), at = Math.max(t.lastIndexOf('.'), t.lastIndexOf(','));
    const dec = at >= 0 && t.length - at - 1 !== 3;   // the last mark is the decimal one unless three digits follow it (1,234 or 1.234)
    const v = parseFloat(dec ? t.slice(0, at).replace(/[.,]/g, '') + '.' + t.slice(at + 1) : t.replace(/[.,]/g, '')), neg = /^[−\-]/.test(m[0]);
    return Number.isFinite(v) ? (neg ? -v : v) : NaN;
  };
  const real = (tb) => Array.from(tb.rows).filter((tr) => !(tr.cells.length === 1 && tr.cells[0].colSpan > 1));

  const setUp = (table) => {
    const tb = table.tBodies[0], head = table.tHead && table.tHead.rows[0]; if (!tb || !head) return;
    let state = null, drawn = [], obs = null, hobs = null;   // state: { col, dir }; drawn: the rows in the order the page drew them
    const quiet = (o) => { if (o) o.takeRecords(); };   // our own moves are not a redraw: dropping their records keeps an observer from looping
    const marks = () => { for (const o of head.cells) o.removeAttribute('aria-sort');
      if (state && head.cells[state.col]) head.cells[state.col].setAttribute('aria-sort', state.dir === 1 ? 'ascending' : 'descending'); };
    const order = () => {
      const trs = real(tb); if (trs.length < 2) return;
      let idx = trs.map((_, i) => i);
      if (state) {
        const vals = trs.map((tr) => firstLine(tr.cells[state.col] || tr.cells[0]));
        const nums = vals.map(number), asNum = nums.every((v) => v === null || !Number.isNaN(v));
        idx.sort((a, b) => {
          const x = asNum ? nums[a] : vals[a] === '—' ? '' : vals[a], y = asNum ? nums[b] : vals[b] === '—' ? '' : vals[b];
          const ex = x === null || x === '', ey = y === null || y === '';
          if (ex || ey) return ex === ey ? a - b : ex ? 1 : -1;   // empty last, whichever way
          const c = asNum ? x - y : String(x).localeCompare(String(y), undefined, { sensitivity: 'base', numeric: true });
          return state.dir * c || a - b;
        });
      }
      tb.append(...idx.map((i) => trs[i])); quiet(obs);
    };
    const press = (col) => {
      if (!state) drawn = real(tb);
      state = !state || state.col !== col ? { col, dir: 1 } : state.dir === 1 ? { col, dir: -1 } : null;   // ascending, descending, as drawn
      marks();
      if (state) order(); else { tb.append(...drawn.filter((tr) => tr.parentNode === tb)); quiet(obs); }
    };
    const wrap = () => {
      if (state && state.col >= head.cells.length) state = null;   // a pivot lost the column it was sorted by
      const on = real(tb).length >= 2;
      Array.from(head.cells).forEach((th, col) => {
        const b = th.querySelector('button.sortbtn');
        if (!on) { if (b) { b.replaceWith(...b.childNodes); th.removeAttribute('aria-sort'); } return; }   // nothing to put in order
        if (b || !th.textContent.trim()) return;
        const nb = document.createElement('button'); nb.type = 'button'; nb.className = 'sortbtn';
        nb.append(...Array.from(th.childNodes)); th.append(nb);
        nb.addEventListener('click', () => press(col));
      });
      marks(); quiet(hobs);
    };
    obs = new MutationObserver(() => { drawn = real(tb); wrap(); if (state) order(); });
    obs.observe(tb, { childList: true });
    hobs = new MutationObserver(wrap); hobs.observe(table.tHead, { childList: true, subtree: true, characterData: true });
    wrap();
  };
  const start = () => document.querySelectorAll('table[data-sortable]').forEach(setUp);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
