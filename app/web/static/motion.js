/* motion.js — the Lively, Calm and Still switch (docs/DESIGN.md, DS-MOTION-2, DS-NAV-2, DS-NAV-3), in the header and on the sign-in
   page. The head script has already set <html data-motion> before paint, and the label follows it in CSS; this names the switch
   after it and cycles it on a click, storing the choice in this browser (localStorage.motion), where it wins over the OS's
   reduced-motion setting. A script file, because the CSP blocks inline handlers. */
(() => {
  const btn = document.getElementById('motion-toggle'); if (!btn) return;
  const order = ['lively', 'calm', 'still'], words = { lively: 'Lively', calm: 'Calm', still: 'Still' };
  const html = document.documentElement;
  const now = () => (order.includes(html.dataset.motion) ? html.dataset.motion : 'lively');
  const after = (m) => order[(order.indexOf(m) + 1) % order.length];
  // the glyph and the label (CSS, from data-motion) show the setting it is on; the name says that and what a press changes it to
  const name = () => { const m = now(); btn.setAttribute('aria-label', `Motion: ${words[m]}. Switch to ${words[after(m)]}`); };
  // a screen reader does not read out a new name on the button that keeps focus, so a press is said once in a status region
  // (DS-A11Y-6), there before the first press so the change is heard
  const said = document.createElement('span'); said.className = 'motion-said'; said.setAttribute('role', 'status');
  btn.after(said);
  btn.addEventListener('click', () => {
    const next = after(now());
    html.dataset.motion = next;
    try { localStorage.setItem('motion', next); } catch (e) {}
    name();
    said.textContent = `Motion: ${words[next]}`;
  });
  // while nothing is stored the head script follows the OS; the name follows it too
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', name);
  name();
})();
