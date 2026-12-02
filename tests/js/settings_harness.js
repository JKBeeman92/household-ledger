// Runs app/web/static/settings.js against a tiny fake DOM with a stubbed fetch; prints {status, href, rowstatus} as JSON.
// usage: node settings_harness.js <settings.js> <http status> <json body> [grid] [save|del <json body>]
// With "grid", the table has its own status line above it (settings.html, DS-FLASH-3); its text, class and Rebuild now form are printed too.
// A trailing "save" or "del" and a body make a second action on the same row after the first save, answered 200 with that body.
const fs = require("fs");
const [src, httpStatus, body, withGrid, then, body2] = process.argv.slice(2);
class El {
  constructor(tag) { this.tagName = tag.toUpperCase(); this.attrs = {}; this.kids = []; this.dataset = {}; this.className = ""; this._text = ""; this.value = ""; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "value") this.value = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  hasAttribute(k) { return k in this.attrs; }
  closest(sel) { return sel.includes("section") ? table : null; }   // the panel a row lives in, for its Add button
  getAttribute(k) { return this.attrs[k] === undefined ? null : this.attrs[k]; }
  appendChild(c) { this.kids.push(c); return c; }
  insertBefore(c) { this.kids.unshift(c); return c; }
  remove() { this.removed = true; }
  focus() {}
  get classList() { return { contains: () => false }; }
  set textContent(t) { this._text = String(t); this.kids = []; }
  get textContent() { return this._text + this.kids.map(k => k.textContent).join(""); }
  all() { return this.kids.flatMap(k => [k, ...k.all()]); }
  match(sel) {
    return sel.split(",").some(s => {
      s = s.trim(); let m;
      if ((m = s.match(/^(\w+)\[(.+?)="(.+?)"\]$/))) return this.tagName === m[1].toUpperCase() && this.attrs[m[2]] === m[3];
      if ((m = s.match(/^\[(.+?)\]$/))) return m[1] in this.attrs;
      if (s[0] === ".") return this.className.split(" ").includes(s.slice(1)) || this.attrs["class"] === s.slice(1);
      return this.tagName === s.toUpperCase();
    });
  }
  querySelectorAll(sel) { return this.all().filter(e => e.match(sel)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
const status = new El("div"), tbody = new El("tbody"), table = new El("table"), add = new El("button");
tbody.rows = []; table.tBodies = [tbody]; table.dataset = { kind: "goals", fields: "key,label", flows: "" };
table.querySelectorAll = (sel) => sel === "table.edit" ? [] : sel.startsWith("th") ? [] : El.prototype.querySelectorAll.call(table, sel);
const say = new El("div"), sayLine = new El("p"), rebuild = new El("form");
sayLine.className = "rowstatus"; rebuild.hidden = true; say.className = "gridsay"; say.appendChild(sayLine); say.appendChild(rebuild);
const doc = {
  getElementById: (id) => id === "rowstatus" ? status : null,
  createElement: (t) => new El(t),
  querySelectorAll: (sel) => sel === "table.edit" ? [table] : [],
  querySelector: (sel) => sel.startsWith("[data-add") ? add : withGrid && sel === '[data-say="goals"]' ? say : null,
};
const loc = { href: "" };
global.document = doc; global.location = loc; global.confirm = () => true; global.FormData = class { forEach() {} append() {} };
const answers = [[+httpStatus, body], [200, body2]];
global.fetch = () => { const [st, b] = answers.length > 1 ? answers.shift() : answers[0];
  return Promise.resolve({ status: st, ok: st < 400, json: () => b === "HTML" ? Promise.reject(new Error("x")) : Promise.resolve(JSON.parse(b)) }); };
eval(fs.readFileSync(src, "utf8"));
add.onclick();
const tr = tbody.kids[0];
tr.querySelectorAll("button").find(b => b.textContent === "Save").onclick();
if (then) setTimeout(() => {
  if (then === "del") tr.querySelectorAll("button").find(b => b.textContent === "Delete").onclick();
  else { tr.querySelectorAll("button").find(b => b.textContent === "Edit").onclick(); tr.querySelectorAll("button").find(b => b.textContent === "Save").onclick(); }
}, 10);
setTimeout(() => console.log(JSON.stringify({ href: loc.href, rowstatus: status.textContent, cls: status.className,
  grid: withGrid ? { text: sayLine.textContent, cls: sayLine.className, box: say.className, rebuild: !rebuild.hidden } : null })), then ? 40 : 20);
