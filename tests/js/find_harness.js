#!/usr/bin/env node
// Close a month's "Money held for someone else?" panel and the Item mapping row its item links open (#107, UX review of #224), in a
// real browser: prints as JSON each item link's height, href and computed display and min-height, whether the page scrolls sideways,
// then (after clicking the first link) what #rowstatus says once written (a moment after load), which mapping rows the filter left
// showing and whether the item's row is in view, and what #rowstatus says after the filter is cleared; then the same for a ?find=
// that matches no row. Console errors are collected throughout.
//
//   node tests/js/find_harness.js http://127.0.0.1:8224 '{"width": 390, "theme": "dark"}'
const { chromium } = require('playwright')

const [base, raw] = process.argv.slice(2)
const o = JSON.parse(raw || '{}')
const sideways = () => document.documentElement.scrollWidth > document.documentElement.clientWidth
const shown = 'table.edit[data-kind=mapping] tbody tr:not([hidden])'

;(async () => {
  const browser = await chromium.launch()
  const errors = []
  try {
    const ctx = await browser.newContext({ viewport: { width: o.width || 1280, height: 900 }, colorScheme: o.theme || 'light' })
    const page = await ctx.newPage()
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
    page.on('pageerror', (e) => errors.push(String(e)))
    await page.goto(base + '/upload')
    const links = await page.locator('#pass-through-panel td a').evaluateAll((as) => as.map((a) => { const c = getComputedStyle(a); return { text: a.textContent, href: a.getAttribute('href'), height: a.getBoundingClientRect().height, display: c.display, minHeight: c.minHeight } }))
    const out = { errors, links, sideways: await page.evaluate(sideways) }
    await Promise.all([page.waitForURL(/\/settings/), page.locator('#pass-through-panel td a').first().click()])
    await page.waitForLoadState('load')
    await page.waitForFunction(() => document.getElementById('rowstatus').textContent !== '')
    out.found = {
      status: await page.locator('#rowstatus').textContent(), cls: await page.locator('#rowstatus').getAttribute('class'),
      filter: await page.locator('#mapping-filter').inputValue(),
      rows: await page.locator(shown).evaluateAll((trs) => trs.map((t) => t.cells[0].textContent)),
      inView: await page.locator(shown).first().evaluate((t) => { const r = t.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight }),
      sideways: await page.evaluate(sideways),
    }
    await page.fill('#mapping-filter', '')
    out.cleared = { status: await page.locator('#rowstatus').textContent(), cls: await page.locator('#rowstatus').getAttribute('class'), rows: await page.locator(shown).count(),
                    all: await page.locator('table.edit[data-kind=mapping] tbody tr').count() }
    await page.goto(base + '/settings?find=' + encodeURIComponent('No such item') + '#mapping')
    await page.waitForFunction(() => document.getElementById('rowstatus').textContent !== '')
    out.missing = { status: await page.locator('#rowstatus').textContent(), cls: await page.locator('#rowstatus').getAttribute('class'), rows: await page.locator(shown).count(),
                    filterInView: await page.locator('#mapping-filter').evaluate((f) => { const r = f.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight }) }
    console.log(JSON.stringify(out))
  } finally {
    await browser.close()
  }
})().catch((e) => { console.error(e); process.exit(1) })
