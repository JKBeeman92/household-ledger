// Suggest a feature (#256). Builds the link to GitHub's new-issue form, prefilled from what was typed, here in the browser: the
// household's words never reach this server or its access log, and nothing leaves the browser until the person presses Submit on
// github.com. Only the app's version is attached without being typed. The link opens in a new tab (the CSP's form-action 'self'
// stops a form that posts to GitHub; a link is not a form). It carries the form's field ids and nothing else: labels= or
// assignees= in it can make GitHub answer 404, and the form applies its own labels.
//
// build() is pure, so tests/js/suggest_harness.js runs it in node.
(function () {
  'use strict'
  const LIMIT = 2000
  const PREFIX = 'feat: '
  const NEAR = 0.15   // the room left is shown only once the link is within this share of its limit

  const enc = encodeURIComponent
  const chars = (s) => Array.from(s)   // code points, so a cut never splits an emoji or an accented letter in two

  // repo 'owner/name'; fields {title, question, today, where, household}; returns {url, trimmed: [{id, cut}], room, near}
  function build (repo, version, fields, limit) {
    limit = limit || LIMIT
    const ids = ['title', 'question', 'today', 'where', 'household']
    const text = {}
    for (const id of ids) {
      let t = String((fields && fields[id]) || '').trim()
      if (id === 'title') t = t.replace(/^feat\s*:\s*/i, '')   // the prefix is added once, whatever was typed
      text[id] = t
    }
    const url = (t) => {
      const q = [['template', 'feature_request.yml'], ['title', PREFIX + t.title]]
      for (const id of ids.slice(1)) if (t[id]) q.push([id, t[id]])
      q.push(['version', String(version || '')])
      return 'https://github.com/' + repo + '/issues/new?' + q.map(([k, v]) => k + '=' + enc(v)).join('&')
    }
    // the longest start of s whose encoded form is at most n characters (one typed character can take twelve)
    const upTo = (s, n) => {
      let out = ''; let used = 0
      for (const c of chars(s)) { used += enc(c).length; if (used > n) return out.trimEnd(); out += c }
      return out
    }
    const capped = (n) => { const t = {}; for (const id of ids) t[id] = upTo(text[id], n); return t }
    let kept = text
    if (url(text).length > limit) {
      // too long: give every field the same room and cut only what is longer, so the short fields stay whole and the long ones
      // keep as much as fits. The largest room per field that fits is found by halving.
      let lo = 0; let hi = Math.max(...ids.map((id) => enc(text[id]).length))
      while (lo < hi) { const mid = Math.ceil((lo + hi) / 2); if (url(capped(mid)).length <= limit) lo = mid; else hi = mid - 1 }
      kept = capped(lo)
    }
    const u = url(kept)
    const trimmed = ids.filter((id) => kept[id] !== text[id]).map((id) => ({ id, cut: chars(text[id]).length - chars(kept[id]).length }))
    const room = limit - u.length
    return { url: u, trimmed, room, near: room < limit * NEAR }
  }

  function wire () {
    const form = document.getElementById('suggest-form')   // a <div>, not a <form>: Enter must never send the words to this server
    const open = document.getElementById('suggest-open')
    if (!form || !open) return
    const repo = form.dataset.repo; const version = form.dataset.version
    const say = document.getElementById('suggest-trimmed'); const room = document.getElementById('suggest-room')
    const label = (id) => { const l = form.querySelector('label[for="f-' + id + '"]'); return l ? l.textContent.trim() : id }
    let last = ''
    const update = () => {
      const fields = {}
      form.querySelectorAll('[data-field]').forEach((el) => { fields[el.dataset.field] = el.value })
      const r = build(repo, version, fields)
      open.href = r.url
      // counted in the encoded link, not in what was typed (a space takes 3, an accented letter 6 or more), so it says so, and only
      // near the limit: before that it is noise, and past it the cut warning says what was lost
      room.textContent = r.near && !r.trimmed.length
        ? 'Nearly full: the link has room for about ' + r.room + ' more characters. Spaces and accented letters each use several.'
        : ''
      const msg = r.trimmed.length
        ? 'Too long for one link, so the end was cut from: ' + r.trimmed.map((t) => label(t.id) + ' (' + t.cut + ' character' + (t.cut === 1 ? '' : 's') + ')').join('; ') +
          '. Shorten it here, or paste the rest into the form on GitHub before you submit.'
        : ''
      if (msg !== last) { say.hidden = !msg; say.textContent = msg; last = msg }   // a live region: announced only when it changes
    }
    form.addEventListener('input', update)
    update()
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { build, LIMIT }
  if (typeof document !== 'undefined') wire()
})()
