#!/usr/bin/env node
// The browser half of docs/img/capture.py: opens the sample household and writes the README's screenshots.
//   node docs/img/capture.js <url> <out dir>
// Read-only: it opens pages and chooses a tab; it never submits a form.
const { chromium } = require('playwright')
const path = require('path')
const [url, out] = [process.argv[2] || 'http://localhost:8019', process.argv[3] || __dirname]

const SHOTS = [
  // name, path, viewport, colour scheme, tab to choose, height to keep (the top of the page: a README picture, not a full scroll)
  { name: 'overview', at: '/', w: 1280, h: 1180, mode: 'light' },
  { name: 'last-month', at: '/', w: 1280, h: 1180, mode: 'light', tab: 'lastmonth' },
  { name: 'overview-night', at: '/', w: 1280, h: 1180, mode: 'dark' },
  { name: 'check-in-phone', at: '/checkin/2026-06', w: 390, h: 844, mode: 'light' },
]

;(async () => {
  const browser = await chromium.launch()
  for (const s of SHOTS) {
    const ctx = await browser.newContext({ viewport: { width: s.w, height: s.h }, colorScheme: s.mode, deviceScaleFactor: s.w > 600 ? 1.5 : 2, reducedMotion: 'reduce' })
    const page = await ctx.newPage()
    await page.goto(url + s.at, { waitUntil: 'networkidle' })
    if (s.tab) await page.click(`#tab-${s.tab}`)
    await page.waitForTimeout(600)   // charts draw after the data arrives
    await page.screenshot({ path: path.join(out, `${s.name}.png`) })
    await ctx.close()
    console.log(`${s.name}.png`)
  }
  await browser.close()
})().catch(e => { console.error(e); process.exit(1) })
