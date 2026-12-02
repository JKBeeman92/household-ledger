var FMT = (function () {   // the household's locale and currency, as the server's formatters use them (DS-WORD-6)
  var meta = function (n, d) { var e = document.querySelector('meta[name="ledger-' + n + '"]'); return (e && e.content) || d; };
  var loc = meta("locale", "en-US"), cur = meta("currency", "USD");
  var nf = function (o) { try { return new Intl.NumberFormat(loc, o); } catch (e) { return new Intl.NumberFormat("en-US", o); } };
  var cf = function (d) { try { return nf({ style: "currency", currency: cur, minimumFractionDigits: d, maximumFractionDigits: d }); } catch (e) { return nf({ style: "currency", currency: "USD", minimumFractionDigits: d, maximumFractionDigits: d }); } };
  var m0 = cf(0), m2 = cf(2), pc = nf({ style: "percent", minimumFractionDigits: 0, maximumFractionDigits: 2 });
  var mo; try { mo = new Intl.DateTimeFormat(loc, { month: "short", year: "numeric", timeZone: "UTC" }); } catch (e) { mo = new Intl.DateTimeFormat("en-US", { month: "short", year: "numeric", timeZone: "UTC" }); }
  var minus = function (t) { return t.replace(/-/g, "\u2212"); };
  return { money0: function (n) { return minus(m0.format(n)); }, money2: function (n) { return minus(m2.format(n)); }, share: function (n) { return minus(pc.format(n)); },
           month: function (m) { var p = m.split("-"); return mo.format(new Date(Date.UTC(+p[0], +p[1] - 1, 1))); } };
})();
/* Settings page: inline row editors for mapping, goals, events and accounts. Plain JS; the tables are server-rendered and work read-only without it. */
(function () {
  var csrf = document.getElementById("csrf-form");
  function post(url, fields) {
    var fd = new FormData();
    if (csrf) new FormData(csrf).forEach(function (v, k) { fd.append(k, v); });
    Object.keys(fields).forEach(function (k) { fd.append(k, fields[k] == null ? "" : fields[k]); });
    return fetch(url, { method: "POST", body: fd, credentials: "same-origin" }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (body) {
        if (r.status === 401) { location.href = "/login?next=" + encodeURIComponent("/settings"); return { ok: false, errors: { _: "you are signed out; sending you to sign in." } }; }
        if (!r.ok && !body.errors && body.deleted === undefined) return { ok: false, errors: { _: body.detail || "server error " + r.status } };
        return body;
      });
    });
  }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text != null) e.textContent = text;
    return e;
  }
  var flowHelp = {}; try { var fh = document.getElementById && document.getElementById("flow-help"); if (fh) flowHelp = JSON.parse(fh.textContent); } catch (e) {}
  var cats = {}; (function () { var dl = document.getElementById && document.getElementById("settings-categories"); if (dl) Array.prototype.forEach.call(dl.querySelectorAll("option"), function (o) { cats[o.value.toLowerCase()] = 1; }); })();
  function needRebuild(res) {   // shown by this save, not already there: it nudges once (app.css, lively)
    var b = document.getElementById("rebuild-banner"); if (b && res.rebuild_needed && b.hidden) { b.classList.add("nudge"); b.hidden = false; } }
  function status(msg, bad) {   // bad: true (Row not …), false (ok), or "warn" (saved with a caveat)
    var s = document.getElementById("rowstatus"); s.textContent = msg; s.className = "rowstatus " + (bad === "warn" ? "warn" : bad ? "bad" : "ok");
  }

  document.querySelectorAll("table.edit").forEach(function (table) {
    var kind = table.dataset.kind, fields = table.dataset.fields.split(","), flows = (table.dataset.flows || "").split(",");
    var choices = {}; try { choices = JSON.parse(table.dataset.choices || "{}"); } catch (e) { choices = {}; }   // fields picked from a fixed list (#109)
    var origKeys = kind === "events" ? ["original_m", "original_label"] : ["original"];
    var origFields = kind === "events" ? ["m", "label"] : kind === "goals" ? ["key"] : [fields[0]];   // a goal is found by its key, shown last
    var tbody = table.tBodies[0];
    var sayBox = document.querySelector('[data-say="' + kind + '"]');   // the grid's own status line, above its table (DS-FLASH-3)
    function gridStatus(msg, bad, rebuild) {   // bad as for status(); falls back to the page's #rowstatus where a grid has no line of its own
      var s = sayBox && sayBox.querySelector(".rowstatus"); if (!s) { status(msg, bad); return; }
      s.textContent = msg; s.className = "rowstatus " + (bad === "warn" ? "warn" : bad ? "bad" : "ok"); sayBox.className = "gridsay on";
      var f = sayBox.querySelector("form"); if (f) f.hidden = !rebuild;   // Rebuild now beside a message that asks for it, never beside an error
    }

    function heading(f) { var th = table.querySelector && table.querySelector('th[data-sort="' + f + '"]'); return th ? th.textContent.trim() : f; }
    function flash(tr, msg) {   // say it where the eye is: on the row that was saved
      tr.className = "saved"; var acts = tr.querySelector(".acts"); if (acts) acts.appendChild(el("span", { "class": "rowmsg" }, msg));
      setTimeout(function () { if (tr.className === "saved") tr.className = ""; var m = tr.querySelector(".rowmsg"); if (m && m.remove) m.remove(); }, 2600);
    }
    function origOf(tr) { var o = {}; origKeys.forEach(function (k, i) { o[k] = tr.dataset["o" + i] || ""; }); return o; }
    function setOrig(tr, row) { origFields.forEach(function (f, i) { tr.dataset["o" + i] = row[f] == null ? "" : row[f]; }); }
    function whatOf(row) {   // the name a row's buttons carry (DS-A11Y-2); the grid macro in settings.html says the same
      var v = function (f) { return row[f] == null ? "" : String(row[f]); };
      return kind === "events" ? (v(fields[0]) + " " + v(fields[1])).trim() || "this row" : v(fields[0]) || (kind === "goals" && v("key")) || "this row";
    }
    function named(row) { var w = whatOf(row); return w === "this row" ? w : "\u201c" + w + "\u201d"; }   // the row a grid message is about (DS-FLASH-3)
    function shown(f, row) {   // the figure as the grid macro in settings.html formats it (DS-WORD-6), or null to show the value as stored
      var v = row[f], n = Number(v), u = String(row.unit || "");
      if (kind === "goals" && f === "value" && isFinite(n)) { if (u.indexOf("share") === 0) return FMT.share(n); if (u.indexOf("usd") === 0) return FMT.money0(n); }
      if (kind === "accounts" && f === "escrow" && isFinite(n)) return FMT.money2(n);
      if (kind === "events" && f === "m" && /^\d{4}-\d{2}$/.test(String(v))) return FMT.month(String(v));
      return null;
    }
    function dropOffer(tr) { if (tr.offerRow) { tr.offerRow.remove(); tr.offerRow = null; } }   // the new-normal offer's row (#236)
    function show(tr, row) {
      dropOffer(tr); tr.className = ""; tr.textContent = "";
      fields.forEach(function (f) { var th = table.querySelector('th[data-sort="' + f + '"]'), at = { "data-f": f }, empty = row[f] == null || row[f] === "", s = empty ? null : shown(f, row); if (th && th.classList.contains("num")) at["class"] = "num"; if (empty) at["data-v"] = ""; else if (s != null) at["data-v"] = String(row[f]); tr.appendChild(el("td", at, empty ? "\u2014" : s != null ? s : String(row[f]))); });   // the stored value stays in data-v for the editor and the sort   // a missing figure is a dash, the stored value kept in data-v (DS-WORD-6)   // a figure column stays right-aligned (DS-TYPE-3)
      var td = el("td", { "class": "acts" });
      var what = whatOf(row);   // a button names its row to a screen reader (DS-A11Y-2)
      var eb = el("button", { type: "button", "class": "btn", "data-act": "edit", "aria-label": "Edit " + what }, "Edit"), db = el("button", { type: "button", "class": "btn", "data-act": "del", "aria-label": "Delete " + what }, "Delete");
      td.appendChild(eb); td.appendChild(db); tr.appendChild(td);
      eb.onclick = function () { edit(tr); }; db.onclick = function () { del(tr); };
    }
    function rowOf(tr) { var r = {}; fields.forEach(function (f) { var td = tr.querySelector('td[data-f="' + f + '"]'); r[f] = td.hasAttribute("data-v") ? td.getAttribute("data-v") : td.textContent; }); return r; }   // data-v: the stored value behind a formatted figure
    function edit(tr, blank) {
      Array.prototype.forEach.call(document.querySelectorAll("tr.editing"), function (o) { if (o !== tr && o.cancelEdit) o.cancelEdit(); });   // one editor open at a time, so one primary Save (DS-BTN-1)
      var row = blank ? {} : rowOf(tr); dropOffer(tr); tr.className = "editing"; tr.textContent = "";
      fields.forEach(function (f) {
        var td = el("td", { "data-f": f }), inp;
        if (f === "flow") {
          inp = el("select", { name: f, "aria-label": heading(f) });
          flows.forEach(function (o) { var op = el("option", { value: o }, o); if (o === row[f]) op.selected = true; inp.appendChild(op); });
          if (blank) inp.value = "expense";
          var hint = el("div", { "class": "hint" }, flowHelp[inp.value] || ""); inp.onchange = function () { hint.textContent = flowHelp[inp.value] || ""; };
          td.appendChild(inp); td.appendChild(hint); td.appendChild(el("div", { "class": "err", role: "alert" })); tr.appendChild(td); return;
        } else if (choices[f]) {
          inp = el("select", { name: f, "aria-label": heading(f) });
          var opts = choices[f].slice(); if (row[f] && opts.indexOf(row[f]) < 0) opts.push(row[f]);   // keep a value the list no longer has
          opts.forEach(function (o) { var op = el("option", { value: o }, o === "" ? "(none)" : o); if (o === (row[f] || "")) op.selected = true; inp.appendChild(op); });
        } else {
          inp = el("input", { type: "text", name: f, "aria-label": heading(f), value: row[f] == null ? "" : row[f] });
          if (f === "category" && kind === "mapping") inp.setAttribute("list", "settings-categories");
          if (f === "person" && (kind === "events" || kind === "accounts")) inp.setAttribute("list", "settings-people");   // suggested, not required: an unknown person is a warning (#109)
          if (f === "debt_item" && kind === "accounts") inp.setAttribute("list", "settings-debt-items");   // #143
          if (f === "apr" || f === "escrow") inp.setAttribute("inputmode", "decimal");
          if (f === "canonical_item" && kind === "mapping") inp.setAttribute("list", "settings-canonicals");
          if (f === "value") inp.setAttribute("inputmode", "decimal");
          if (f === "m") inp.setAttribute("placeholder", "YYYY-MM");
        }
        td.appendChild(inp); td.appendChild(el("div", { "class": "err", role: "alert" })); tr.appendChild(td);
      });
      var named = blank ? "the new row" : whatOf(row);
      var acts = el("td", { "class": "acts" }), sv = el("button", { type: "button", "class": "btn primary", "aria-label": "Save " + named }, "Save"), cn = el("button", { type: "button", "class": "btn", "aria-label": "Cancel " + named }, "Cancel");
      acts.appendChild(sv); acts.appendChild(cn); tr.appendChild(acts);
      if (kind === "mapping") {   // #133: a canonical item has one category, so picking a known one fills it in
        var canonIn = tr.querySelector('input[name="canonical_item"]'), catIn = tr.querySelector('input[name="category"]');
        var known = {}; try { known = JSON.parse((document.getElementById("canonical-category") || {}).textContent || "{}"); } catch (e) { known = {}; }
        var fill = function () { var k = canonIn.value.trim(), c = Object.prototype.hasOwnProperty.call(known, k) ? known[k] : null; if (typeof c === "string" && c) catIn.value = c; };
        if (canonIn && catIn) { canonIn.onchange = fill; canonIn.oninput = fill; tr.fillCategory = fill; }
      }
      if (blank && kind === "mapping") {   // #106: a new item whose name drifted from one already mapped ("X 2", "X Fund") gets that row's values
        var itemIn = tr.querySelector('input[name="item"]'), like = el("div", { "class": "hint", id: "suggest-hint" });
        itemIn.parentNode.appendChild(like);
        itemIn.onchange = function () {
          var v = itemIn.value.trim(); like.textContent = ""; if (!v) return;
          fetch("/settings/mapping/suggest?item=" + encodeURIComponent(v), { credentials: "same-origin" }).then(function (r) { return r.ok ? r.json() : {}; }).then(function (res) {
            var s = res && res.suggestion; if (!s || itemIn.value.trim() !== v) return;
            [["canonical_item", s.canonical_item], ["category", s.category]].forEach(function (p) { var i = tr.querySelector('input[name="' + p[0] + '"]'); if (i && !i.value) i.value = p[1]; });
            var fl = tr.querySelector('select[name="flow"]'); if (fl) { fl.value = s.flow; if (fl.onchange) fl.onchange(); }
            like.textContent = "Filled in like " + s.like + ". Change anything that differs.";
          }).catch(function () {});
        };
      }
      if (kind === "events") {   // #159: a move or a new family member is offered as the new normal, never chosen for the household; new or edited
        var kindSel = tr.querySelector('select[name="kind"]'), nnSel = tr.querySelector('select[name="new_normal"]');
        if (kindSel && nnSel) {   // a polite live region, described by the select from the start, so the offer is heard when it appears
          // in a full-width row of its own under the edit row (#236 review): New normal is the last column, off-screen on a phone
          var offer = el("div", { "class": "hint", id: "new-normal-hint", role: "status", "aria-live": "polite" }), cell = el("td", { colspan: String(fields.length + 1) });
          var offerTr = el("tr", { "class": "editing offer" }); cell.appendChild(offer); offerTr.appendChild(cell); offerTr.owner = tr;
          tr.parentNode.insertBefore(offerTr, tr.nextSibling); tr.offerRow = offerTr;
          nnSel.setAttribute("aria-describedby", "new-normal-hint");
          var offerNow = function () { var on = (kindSel.value === "family" || kindSel.value === "move") && nnSel.value !== "yes"; offer.textContent = "";
            if (!on) return;
            var why = el("a", { href: "#events" }, "What New normal does");   // #events keeps this tab; the click opens the help under the table
            why.onclick = function (e) { var d = document.getElementById("events-columns"); if (!d) return; e.preventDefault(); d.open = true; d.scrollIntoView({ block: "nearest" }); var su = d.querySelector("summary"); if (su) su.focus(); };
            offer.appendChild(document.createTextNode("Did this change what a normal month costs? Set New normal to yes. ")); offer.appendChild(why); };
          kindSel.onchange = offerNow; nnSel.onchange = offerNow; offerNow();
        }
      }
      tr.cancelEdit = function () { cn.click(); };
      sv.onclick = function () { save(tr); };
      cn.onclick = function () { if (tr.dataset.new) { var a = tr.closest("section, .panel, body").querySelector("[data-act=add]"); dropOffer(tr); tr.remove(); if (a) a.focus(); } else { show(tr, row); back(tr); } };
      tr.onkeydown = function (e) { if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); save(tr); } else if (e.key === "Escape") cn.click(); };
      var first = tr.querySelector("input,select"); if (first) first.focus();
    }
    function back(tr) { var e = tr.querySelector("[data-act=edit]"); if (e) e.focus(); }   // focus returns to the row, not to the top of the page (DS-A11Y-1)
    function save(tr) {
      var body = origOf(tr);
      if (tr.fillCategory) tr.fillCategory();   // Enter saves before the canonical field's change event (#133)
      tr.querySelectorAll("input,select").forEach(function (i) { body[i.name] = i.value; });
      if (kind === "mapping" && body.category && !cats[body.category.toLowerCase()] &&
          !confirm('"' + body.category + '" is a new category. Charts and goals will show it on its own. Create it?')) return;
      tr.querySelectorAll(".err").forEach(function (e) { e.textContent = ""; });
      tr.querySelectorAll("[aria-invalid]").forEach(function (i) { i.removeAttribute("aria-invalid"); });
      post("/settings/" + kind + "/row", body).then(function (res) {
        if (res.ok) { delete tr.dataset.new; setOrig(tr, res.row); show(tr, res.row); back(tr); flash(tr, "Saved"); if (kind === "mapping" && res.row && res.row.category) cats[String(res.row.category).toLowerCase()] = 1; gridStatus("Saved " + named(res.row) + (res.warning ? ", but check: " + res.warning : "") + "." + (res.rebuild_needed ? " The dashboard shows it after a rebuild." : ""), res.warning ? "warn" : false, res.rebuild_needed);   /* saved with a caveat is warn, never ok (DS-FLASH-2) */ needRebuild(res); return; }
        var errs = res.errors || {}, first = true, fieldErr = false, causes = [];
        Object.keys(errs).forEach(function (f) {
          var td = tr.querySelector('td[data-f="' + f + '"]');
          if (!td) { causes.push(errs[f]); return; }   // a row-level cause (no cell to show it in): said in the status line
          fieldErr = true; td.querySelector(".err").textContent = errs[f]; var i = td.querySelector("input,select"); i.setAttribute("aria-invalid", "true");
          if (first) { i.focus(); first = false; }
        });
        /* the row-level cause is never replaced by the generic line (DS-WORD-4); with field errors too, both are said */
        gridStatus("Row not saved: " + (causes.length ? causes.join("; ") + (fieldErr ? "; also fix the highlighted field." : "") : "fix the highlighted field."), true);
      }).catch(function () { gridStatus("Row not saved: could not reach the server.", true); });
    }
    function del(tr) {
      if (!confirm("Delete this row?")) return;
      var gone = named(rowOf(tr));
      post("/settings/" + kind + "/row/delete", origOf(tr)).then(function (res) {
        if (res.ok) { var nx = tr.nextElementSibling || tr.previousElementSibling, add = tr.closest("section, .panel, body").querySelector("[data-act=add]"); tr.remove();
          /* focus stays with the list (DS-A11Y-5): the neighbour's Edit, else its first field when it is being edited, else Add */
          var to = nx && (nx.querySelector("[data-act=edit]") || nx.querySelector("input,select,button")); if (to) to.focus(); else if (add) add.focus(); gridStatus("Row deleted: " + gone + "." + (res.rebuild_needed ? " The dashboard shows it after a rebuild." : ""), false, res.rebuild_needed); needRebuild(res); } else gridStatus("Row not deleted: " + ((res.errors && res.errors._) || "it may already be gone; reload the page."), true);
      }).catch(function () { gridStatus("Row not deleted: could not reach the server.", true); });
    }
    Array.prototype.forEach.call(tbody.rows, function (tr) {
      var r = rowOf(tr); setOrig(tr, r);
      tr.querySelector('[data-act="edit"]').onclick = function () { edit(tr); };
      tr.querySelector('[data-act="del"]').onclick = function () { del(tr); };
    });
    var add = document.querySelector('[data-add="' + kind + '"]');
    if (add) add.onclick = function () { var tr = el("tr"); tr.dataset.new = "1"; tbody.insertBefore(tr, tbody.firstChild); edit(tr, true); };

    // sorting: click a header; numeric when every non-empty cell parses as a number
    table.querySelectorAll("th[data-sort]").forEach(function (th) {
      var btn = th.querySelector && th.querySelector("button.sortbtn");   // a real button inside the header keeps its column-header role
      function go() {
        var idx = fields.indexOf(th.dataset.sort), dir = th.getAttribute("aria-sort") === "ascending" ? -1 : 1;
        table.querySelectorAll("th").forEach(function (o) { o.removeAttribute("aria-sort"); });
        th.setAttribute("aria-sort", dir === 1 ? "ascending" : "descending");
        var trs = Array.prototype.slice.call(tbody.rows).filter(function (tr) { return !tr.owner; }), val = function (tr) { var c = tr.cells[idx]; var i = c.querySelector("input,select"); return (i ? i.value : c.hasAttribute("data-v") ? c.getAttribute("data-v") : c.textContent).trim(); };   // data-v: the stored figure behind a formatted one
        var num = trs.every(function (tr) { var v = val(tr); return v === "" || !isNaN(parseFloat(v)) && isFinite(v); });
        trs.sort(function (a, b) {
          var x = val(a), y = val(b);
          if (num) return dir * ((x === "" ? Infinity : parseFloat(x)) - (y === "" ? Infinity : parseFloat(y)) || 0);
          return dir * x.localeCompare(y, undefined, { sensitivity: "base" });
        });
        trs.forEach(function (tr) { tbody.appendChild(tr); if (tr.offerRow) tbody.appendChild(tr.offerRow); });   // an offer row stays under its edit row
      }
      if (btn) btn.onclick = go; else th.onclick = go;
    });
    var filter = document.querySelector('[data-filter="' + kind + '"]');
    if (filter) filter.oninput = function () {
      var q = filter.value.toLowerCase();
      Array.prototype.forEach.call(tbody.rows, function (tr) { tr.hidden = !!q && tr.textContent.toLowerCase().indexOf(q) < 0 && !tr.classList.contains("editing"); });
      // once the filter is no longer the ?find= value, its count no longer holds: clear it, quietly (no count on each keystroke)
      if (found && filter.value !== found.find) {
        var s = document.getElementById("rowstatus"); if (s && s.textContent === found.msg) { s.textContent = ""; s.className = "rowstatus"; }
        found = null;
      }
    };
    // ?find=<item> (Close a month links a flagged item here, #107): open with the list filtered to it, say in #rowstatus what the filter
    // shows (the filter box itself says nothing), and bring the item's own row into view, or the filter when no row matches. The
    // count is written a moment after load: screen readers can skip a live region that changes while the page is still loading.
    var found = null, find = kind === "mapping" && filter && new URLSearchParams(location.search).get("find");
    if (find) {
      filter.value = find; filter.oninput();
      var all = Array.prototype.slice.call(tbody.rows), seen = all.filter(function (tr) { return !tr.hidden; }), q = find.trim().toLowerCase();
      var rows = all.length + " Item mapping row" + (all.length === 1 ? "" : "s");
      found = seen.length ? { find: find, msg: "Showing " + seen.length + " of " + rows + " matching “" + find + "”. Clear the filter to see them all." }
                          : { find: find, msg: "No Item mapping row matches “" + find + "”. Clear the filter to see all " + rows + ".", bad: true };
      var own = seen.filter(function (tr) { return tr.cells[0] && tr.cells[0].textContent.trim().toLowerCase() === q; })[0] || seen[0] || filter;
      var reveal = function () { if (own.scrollIntoView) own.scrollIntoView({ block: "nearest" }); }, say = found;
      reveal();   // and again once the status line has pushed the list down
      window.addEventListener("load", function () { setTimeout(function () { if (found === say) { status(say.msg, say.bad); reveal(); } }, 400); });
    }
    // On a phone a wide table scrolls in its own box under the sticky Edit and Delete: a line above it names the columns out of
    // sight, so a cut-off cell reads as an edge to scroll past, not as clipped data. It follows the scroll and any resize (a tab
    // shown). Screen readers read the whole table, so the line is for the eye only.
    var wrap = table.closest && table.closest(".tablewrap");
    if (wrap && window.ResizeObserver) {
      var cue = el("p", { "class": "muted scrollcue", "aria-hidden": "true" }); cue.hidden = true; wrap.parentNode.insertBefore(cue, wrap);
      var update = function () {
        var box = wrap.getBoundingClientRect(), acts = table.querySelector("th.acts"), edge = box.right;
        if (!box.width || wrap.scrollWidth <= wrap.clientWidth + 1) { cue.hidden = true; return; }
        if (acts && getComputedStyle(acts).position === "sticky") edge = acts.getBoundingClientRect().left;
        var left = [], right = [];
        fields.forEach(function (f) {
          var th = table.querySelector('th[data-sort="' + f + '"]'); if (!th) return; var r = th.getBoundingClientRect();
          if (r.right > edge + 2) right.push(heading(f)); else if (r.left < box.left - 2) left.push(heading(f));
        });
        var list = function (a) { return a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1]; };
        var parts = []; if (right.length) parts.push("to the right: " + list(right)); if (left.length) parts.push("to the left: " + list(left));
        cue.hidden = !parts.length; cue.textContent = parts.length ? "Scroll the table sideways for more columns " + parts.join("; ") + "." : "";
      };
      wrap.addEventListener("scroll", update, { passive: true }); new ResizeObserver(update).observe(wrap);
    }
  });
})();
/* Settings → Chart appearance → Not in the data: Delete without reloading the page, so focus stays with the list (DS-A11Y-5), as del()
   above keeps it for the other lists: on the next row's Delete, else the one before, else (the list now empty, so its tab goes) the
   first Chart appearance tab. While the request is in flight the button is aria-disabled, not disabled: a disabled button drops focus
   to <body>. Without JavaScript the form posts and the page comes back on the tab. */
(function () {
  var table = document.getElementById("appearance-orphans-table"); if (!table) return;
  function say(msg, bad) { var s = document.getElementById("rowstatus"); if (s) { s.textContent = msg; s.className = "rowstatus " + (bad ? "bad" : "ok"); } }
  table.addEventListener("submit", function (e) {
    var f = e.target, tr = f.closest("tr"), btn = f.querySelector("button");
    if (!tr || !btn) return;
    e.preventDefault(); e.stopPropagation();   // the confirm is asked here, once, not again by the page-wide data-confirm handler
    if (f.dataset.busy) return;   // one request per row
    var ask = f.getAttribute("data-confirm"); if (ask && !confirm(ask)) return;
    f.dataset.busy = "1"; btn.setAttribute("aria-disabled", "true");
    function again() { delete f.dataset.busy; btn.removeAttribute("aria-disabled"); btn.focus(); }
    fetch(f.action, { method: "POST", body: new FormData(f), credentials: "same-origin", headers: { Accept: "application/json" } }).then(function (r) {
      if (r.status === 401) { location.href = "/login?next=" + encodeURIComponent("/settings#appearance/orphans"); return null; }
      return r.json().catch(function () { return {}; }).then(function (body) { return r.ok && body.ok ? body : { ok: false, message: body.detail || "server error " + r.status }; });
    }).then(function (res) {
      if (!res) return;
      if (!res.ok) { again(); say("Not deleted: " + String(res.message).replace(/\.$/, "") + ".", true); return; }
      var nx = tr.nextElementSibling || tr.previousElementSibling; tr.remove();
      var tab = document.getElementById("st-appearance-orphans"), count = tab && tab.querySelector(".count");
      if (count) count.textContent = String(table.tBodies[0].rows.length);
      if (nx) { nx.querySelector("button").focus(); say(res.message, !res.deleted); return; }   // already gone: the row still goes, the status says so as the no-JS flash does
      var strip = tab && tab.parentNode, panel = document.getElementById("sp-appearance-orphans");   // none left: the tab goes, as on a reload
      if (tab) tab.remove(); if (panel) panel.remove();
      var first = strip && strip.querySelector("[role=tab]");
      if (first) { first.click(); first.focus(); }
      say(res.message + " Nothing else is kept for names the data no longer has.", !res.deleted);
    }).catch(function () { again(); say("Not deleted: could not reach the server.", true); });
  });
})();
