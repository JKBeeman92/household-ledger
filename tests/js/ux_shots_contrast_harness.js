#!/usr/bin/env node
// The ux-critique workflow's contrast check (.claude/workflows/ux-shots.js, checks()) on known colour pairs, in a real browser.
// Chromium computes some colours as color(srgb 0..1) or oklch(), not rgb(); the check must judge them as the browser draws them.
// Prints JSON {ratio by case id} for tests/test_ux_tooling.py.
//
//   node tests/js/ux_shots_contrast_harness.js '{"shots": ".claude/workflows/ux-shots.js", "cases": [["id", "fg", "bg"], ...]}'
const fs = require('fs'), { chromium } = require('playwright')
const { shots, cases } = JSON.parse(process.argv[2])
const src = fs.readFileSync(shots, 'utf8'), at = src.indexOf('function checks(')
const fn = src.slice(at, src.indexOf('\n}\n', at) + 2)
;(async () => {
  const b = await chromium.launch(), p = await b.newPage()
  await p.setContent('<body style="background:#fff;margin:0">' + cases.map(([id, fg, bg]) =>
    `<div style="background:${bg};color:${fg};font-size:16px">${id}</div>`).join('') + '</body>')
  const out = await p.evaluate(`(${fn})(false)`)
  await b.close()
  const ratio = {}
  for (const [id] of cases) { const hit = out.low_contrast.find((l) => l.includes(`"${id}"`)); ratio[id] = hit ? +hit.match(/ ([\d.]+):1/)[1] : null }
  process.stdout.write(JSON.stringify({ ratio }))
})().catch((e) => { console.error(e); process.exit(1) })
