/* filter-table.js — the filter box over a long list (AGENTS.md, "Long lists"), shared by Close a month and the batch check.
   An <input data-filter-table="TABLE-ID"> hides the table's body rows that do not contain its text. When the input has
   aria-describedby, that element says what the filter left, aloud and on screen: a filter that matches nothing must not look like an
   empty list. data-filter-one / data-filter-many name what a row is ("file" / "files"); the default is "row" / "rows". */
(() => {
  document.querySelectorAll('[data-filter-table]').forEach((inp) => {
    const table = document.getElementById(inp.dataset.filterTable); if (!table || !table.tBodies[0]) return;
    const tb = table.tBodies[0], say = document.getElementById(inp.getAttribute('aria-describedby'));
    const one = inp.dataset.filterOne || 'row', many = inp.dataset.filterMany || 'rows';
    inp.addEventListener('input', () => {
      const q = inp.value.toLowerCase(); let shown = 0;
      for (const tr of tb.rows) { tr.hidden = !!q && !tr.textContent.toLowerCase().includes(q); shown += tr.hidden ? 0 : 1; }
      if (say) say.textContent = !q ? '' : shown ? `Showing ${shown} of ${tb.rows.length} ${many}.` : `No ${one} matches “${inp.value}”.`;
    });
  });
})();
