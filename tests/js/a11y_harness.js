#!/usr/bin/env node
// The 1.0.0 pages at phone width (#167): opens each page of the running app in a real browser, 360 px wide, in day and night, with
// what scripts draw drawn (every check-in step open; the dashboard tab asked for selected), and prints, for each, the console errors,
// whether the page scrolls sideways, and what the markup checks in tests/test_a11y.py find in the drawn page. Read-only, apart from
// marking the check-in's read-only steps read, which opening them does.
//
//   node tests/js/a11y_harness.js http://127.0.0.1:8132 '[{"path": "/checkin/2026-06"}, {"path": "/", "tab": "quarter"}]'
const { chromium } = require('playwright')

const [base, raw] = process.argv.slice(2)
const pages = JSON.parse(raw)

// Runs in the page, after drawing: the problems a keyboard or screen reader user would meet in what the scripts added.
function probe() {
  const out = []
  const ids = {}
  for (const el of document.querySelectorAll('[id]')) ids[el.id] = (ids[el.id] || 0) + 1
  for (const [i, n] of Object.entries(ids)) if (n > 1) out.push(`duplicate id ${i} (${n}×)`)
  for (const a of ['aria-describedby', 'aria-labelledby', 'aria-controls']) {
    for (const el of document.querySelectorAll(`[${a}]`)) {
      for (const r of el.getAttribute(a).split(/\s+/)) if (r && !document.getElementById(r)) out.push(`${el.tagName.toLowerCase()} ${a}=${r}: no such id`)
    }
  }
  const shown = (el) => !el.closest('[hidden]') && el.getClientRects().length > 0 && (!el.checkVisibility || el.checkVisibility())   // not inside a closed <details>
  const name = (el) => (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title') || el.textContent || el.value || '').trim()
  for (const el of document.querySelectorAll('button, a[href], [role=button], [role=tab]')) {
    if (shown(el) && !name(el) && !el.querySelector('img[alt]:not([alt=""])')) out.push(`${el.tagName.toLowerCase()} ${el.id || el.className} has no name`)
  }
  for (const el of document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea')) {
    if (shown(el) && !(el.labels && el.labels.length) && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !el.title) out.push(`${el.tagName.toLowerCase()} ${el.id || el.name} has no label`)
  }
  for (const t of document.querySelectorAll('table')) if (shown(t) && !t.querySelector('th')) out.push(`table ${t.id || t.className} has no header cells`)
  // sideways scroll: the page itself, and any element (other than a named scrolling region) wider than the screen
  const sideways = document.documentElement.scrollWidth > window.innerWidth + 1
  const wide = [...document.querySelectorAll('main *')].filter((el) => shown(el) && el.getBoundingClientRect().right > window.innerWidth + 1
    && !el.closest('[role=region], .tablewrap, .tbl, .chart, svg, .tabs, nav, .subtabs')).slice(0, 5).map((el) => `${el.tagName.toLowerCase()}#${el.id}.${el.className}`)
  return { problems: out, sideways, wide }
}

async function main () {
  const browser = await chromium.launch()
  const results = []
  try {
    for (const theme of ['light', 'dark']) {
      const ctx = await browser.newContext({ viewport: { width: 360, height: 780 } })
      const first = await ctx.newPage()
      await first.goto(base + '/api/status')   // same origin, so the stored theme is in place before the page draws
      await first.evaluate((t) => localStorage.setItem('theme', t), theme)
      await first.close()
      for (const p of pages) {
        const page = await ctx.newPage()
        const errors = []
        page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
        page.on('pageerror', (e) => errors.push(String(e)))
        await page.goto(base + p.path, { waitUntil: 'load' })
        if (p.tab) {
          await page.waitForFunction(() => window.dash && dash.data('monthly').status === 'ok', null, { timeout: 20000 })
          await page.click(`#tab-${p.tab}`)
        }
        await page.evaluate(() => document.querySelectorAll('details.step').forEach((d) => { d.open = true }))
        await page.waitForTimeout(300)
        results.push({ theme, path: p.path, tab: p.tab || null, errors, ...(await page.evaluate(probe)) })
        await page.close()
      }
      await ctx.close()
    }
  } finally {
    await browser.close()
  }
  console.log(JSON.stringify(results))
}

main().catch((e) => { console.error(e); process.exit(1) })
