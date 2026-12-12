#!/usr/bin/env node
// The dashboard's sort buttons and filter boxes (#332), in a real browser on the sample household: prints as JSON, for the Last month
// tab's Items against their average, the head cells (each a button?), the vs average column after one and two presses with aria-sort,
// the names after an Item press, what the filter leaves and says, and both again after a redraw; the Leaks tab's Recurring costs by
// First (months by date, not name); the Category by year total, largest first; button heights on a phone; sideways scroll; errors.
//
//   node tests/js/sort_harness.js http://127.0.0.1:8224 '{"width": 390, "theme": "dark"}'
const { chromium } = require('playwright')

const [base, raw] = process.argv.slice(2)
const o = JSON.parse(raw || '{}')

;(async () => {
  const browser = await chromium.launch()
  const errors = []
  try {
    const page = await (await browser.newContext({ viewport: { width: o.width || 1280, height: 900 }, colorScheme: o.theme || 'light' })).newPage()
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
    page.on('pageerror', (e) => errors.push(String(e)))
    await page.goto(base + '/')
    await page.click('#tab-lastmonth'); await page.click('[data-show="lm-t-trend"]')
    await page.waitForFunction(() => document.querySelectorAll('#lm-trend-table tbody tr').length > 0)
    const T = '#lm-trend-table'
    const col = (sel, i) => page.$$eval(sel + ' tbody tr', (trs, i) => trs.filter((t) => !t.hidden).map((t) => (t.cells[i].childNodes[0] || {}).textContent), i)
    const out = { errors }
    out.heads = await page.$$eval(T + ' thead th', (ths) => ths.map((t) => !!t.querySelector('button.sortbtn')))
    out.heights = await page.$$eval(T + ' thead th button', (bs) => bs.map((b) => b.getBoundingClientRect().height))
    await page.click(T + ' th:nth-child(2) button'); out.asc = await col(T, 1); out.ascSort = await page.getAttribute(T + ' th:nth-child(2)', 'aria-sort')
    await page.click(T + ' th:nth-child(2) button'); out.desc = await col(T, 1); out.descSort = await page.getAttribute(T + ' th:nth-child(2)', 'aria-sort')
    await page.click(T + ' th:nth-child(2) button'); out.third = await col(T, 0); out.thirdSort = await page.getAttribute(T + ' th:nth-child(2)', 'aria-sort')
    await page.click(T + ' th:nth-child(1) button'); out.names = await col(T, 0)
    await page.fill('#lm-trend-filter', 'food'); out.filtered = await col(T, 0); out.said = await page.textContent('#lm-trend-filter-count')
    await page.evaluate(() => dash.setParams({ sortHarness: 1 })); await page.waitForTimeout(200)
    out.redrawn = await col(T, 0); out.headAfter = await page.$$eval(T + ' thead th', (ths) => ths.map((t) => !!t.querySelector('button.sortbtn')))
    await page.evaluate(() => dash.setParams({ sortHarness: null }))
    await page.fill('#lm-trend-filter', '')
    out.sideways = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)
    await page.click('#tab-leaks')
    await page.click('#recurring-rows th:nth-child(3) button')
    out.firsts = await page.$$eval('#recurring-rows tbody tr', (trs) => trs.map((t) => t.cells[2].dataset.v || ''))
    await page.click('#tab-method'); await page.waitForTimeout(200)
    out.emptyTable = await page.$$eval('table[data-source="reconciliation"] thead th', (ths) => ths.filter((t) => t.querySelector('button')).length)
    await page.click('#tab-where')
    const P = 'table[data-source="cat_pivot"]'
    await page.click(P + ' thead th:last-child button'); await page.click(P + ' thead th:last-child button')
    out.totals = await page.$$eval(P + ' tbody tr', (trs) => trs.map((t) => t.lastChild.textContent))
    process.stdout.write(JSON.stringify(out))
  } finally { await browser.close() }
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1) })
