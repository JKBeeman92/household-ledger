/* filter-table.js — the filter box over a long list (AGENTS.md, "Long lists"), shared by Close a month and the batch check.
   An <input data-filter-table="TABLE-ID"> hides the table's body rows that do not contain its text. When the input has
   aria-describedby, that element says what the filter left, aloud and on screen: a filter that matches nothing must not look like an
   empty list. data-filter-one / data-filter-many name what a row is ("file" / "files"); the default is "row" / "rows".
   Rows that share a data-group stay together: when one of them matches, all of them show, so a row that carries the group's
   action (Close a month draws a month's Delete on its first row only) is never hidden under a match. The count is of the
   rows that matched. */
(() => {
  document.querySelectorAll('[data-filter-table]').forEach((inp) => {
    const table = document.getElementById(inp.dataset.filterTable); if (!table || !table.tBodies[0]) return;
    const tb = table.tBodies[0], say = document.getElementById(inp.getAttribute('aria-describedby'));
    const one = inp.dataset.filterOne || 'row', many = inp.dataset.filterMany || 'rows';
    inp.addEventListener('input', () => {
      const q = inp.value.toLowerCase(), rows = Array.from(tb.rows), hit = new Set(); let shown = 0;
      const matches = rows.map((tr) => !q || tr.textContent.toLowerCase().includes(q));
      rows.forEach((tr, i) => { if (matches[i]) { shown += 1; if (tr.dataset && tr.dataset.group) hit.add(tr.dataset.group); } });
      rows.forEach((tr, i) => { tr.hidden = !matches[i] && !(tr.dataset && tr.dataset.group && hit.has(tr.dataset.group)); });
      if (say) say.textContent = !q ? '' : shown ? `Showing ${shown} of ${tb.rows.length} ${many}.` : `No ${one} matches “${inp.value}”.`;
    });
  });
})();
