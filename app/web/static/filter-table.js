/* filter-table.js — the filter box over a long list (AGENTS.md, "Long lists"), shared by Close a month and the batch check.
   An <input data-filter-table="TABLE-ID"> hides the table's body rows that do not contain its text. When the input has
   aria-describedby, that element says what the filter left, aloud and on screen: a filter that matches nothing must not look like an
   empty list. data-filter-one / data-filter-many name what a row is ("file" / "files"); the default is "row" / "rows".
   Rows that share a data-group stay together: when one of them matches, all of them show, so a row that carries the group's
   action (Close a month draws a month's Delete on its first row only) is never hidden under a match. The count is of the
   rows that matched. A table whose body is redrawn (the dashboard's, #332) keeps its filter: the new rows are filtered too.
   A row that is the table's whole message (one cell across every column) always shows and is never counted. With
   data-filter-hide the box is hidden while its table has no rows to filter (the dashboard's tables fill after load). */
(() => {
  document.querySelectorAll('[data-filter-table]').forEach((inp) => {
    const table = document.getElementById(inp.dataset.filterTable); if (!table || !table.tBodies[0]) return;
    const tb = table.tBodies[0], say = document.getElementById(inp.getAttribute('aria-describedby'));
    const one = inp.dataset.filterOne || 'row', many = inp.dataset.filterMany || 'rows';
    const apply = () => {
      const note = (tr) => !!tr.cells && tr.cells.length === 1 && tr.cells[0].colSpan > 1;   // the table's whole message, not a row of it
      const q = inp.value.toLowerCase(), rows = Array.from(tb.rows).filter((tr) => !note(tr)), hit = new Set(); let shown = 0;
      if (inp.dataset.filterHide !== undefined) { const box = inp.closest('.filterbox'); if (box) box.hidden = !rows.length; }   // nothing to filter
      const matches = rows.map((tr) => !q || tr.textContent.toLowerCase().includes(q));
      rows.forEach((tr, i) => { if (matches[i]) { shown += 1; if (tr.dataset && tr.dataset.group) hit.add(tr.dataset.group); } });
      rows.forEach((tr, i) => { tr.hidden = !matches[i] && !(tr.dataset && tr.dataset.group && hit.has(tr.dataset.group)); });
      if (say) say.textContent = !q ? '' : shown ? `Showing ${shown} of ${rows.length} ${many}.` : `No ${one} matches “${inp.value}”.`;
    };
    if (inp.dataset.filterHide !== undefined) apply();
    inp.addEventListener('input', apply);
    if (typeof MutationObserver !== 'undefined') new MutationObserver(() => { if (inp.value || inp.dataset.filterHide !== undefined) apply(); }).observe(tb, { childList: true });
  });
})();
