// Runs the inline script of the mapping draft page (read from stdin) against a minimal fake DOM, types each value given as
// JSON in argv[2] into the CSV box, and prints the Add button's state and the lock line's after each one, as JSON.
// usage: node draft_lock_harness.js '["Item,...\nA,...", ""]' < script.js
const fs = require('fs')
const el = (attrs = {}) => ({ hidden: false, disabled: false, textContent: '', value: '', attrs: { ...attrs }, listeners: {},
  setAttribute (k, v) { this.attrs[k] = String(v) }, removeAttribute (k) { delete this.attrs[k] }, getAttribute (k) { return k in this.attrs ? this.attrs[k] : null },
  addEventListener (t, f) { (this.listeners[t] ||= []).push(f) }, focus () {} })
const els = { 'draft-body': el(), 'draft-add': el(), 'draft-edited': el(), 'draft-locked': el() }
els['draft-body'].value = 'Item,CanonicalItem,Category,Flow,Note\nA,A,Food,expense,x'
els['draft-edited'].hidden = true; els['draft-locked'].hidden = true
global.document = { getElementById: (id) => els[id] || null }
new Function(fs.readFileSync(0, 'utf8'))()
const out = JSON.parse(process.argv[2]).map((v) => {
  const ta = els['draft-body']; ta.value = v; (ta.listeners.input || []).forEach((f) => f())
  const b = els['draft-add']
  return { label: b.textContent, disabled: b.disabled, describedby: b.getAttribute('aria-describedby'), lock_hidden: els['draft-locked'].hidden }
})
console.log(JSON.stringify(out))
