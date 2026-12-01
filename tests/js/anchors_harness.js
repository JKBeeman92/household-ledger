#!/usr/bin/env node
// #fragment links in a real browser (DS-NAV-6): where the page sits after load when the URL names a fragment.
// Prints JSON for tests/test_anchors.py. Read-only: it opens pages and presses the review-instructions preview, never a save.
//
//   node tests/js/anchors_harness.js http://127.0.0.1:8311 '{"width": 390, "month": "2026-06"}'
const { chromium } = require('playwright')

const [base, raw] = process.argv.slice(2)
const o = JSON.parse(raw || '{}')

;(async () => {
  const browser = await chromium.launch()
  const errors = [], out = {}
  try {
    const ctx = await browser.newContext({ viewport: { width: o.width || 1280, height: 800 } })
    const page = await ctx.newPage()
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
    page.on('pageerror', (e) => errors.push(String(e)))
    // where the fragment's element sits, and whether the current header tab is inside the tab row's visible part
    const where = (id) => page.evaluate((id) => {
      const el = document.getElementById(id), cur = document.querySelector('.topbar nav [aria-current=page]'), nav = cur && cur.closest('nav')
      const n = nav && nav.getBoundingClientRect(), c = cur && cur.getBoundingClientRect()
      return { scrollY: Math.round(scrollY), top: el ? Math.round(el.getBoundingClientRect().top) : null, viewport: innerHeight, hash: location.hash, atEnd: scrollY + innerHeight >= document.documentElement.scrollHeight - 2,
               tabShown: !nav || (c.left >= n.left - 1 && c.right <= n.right + 1) }
    }, id)
    const settle = () => page.waitForTimeout(300)

    await page.goto(base + '/upload#review', { waitUntil: 'load' }); await settle()
    out.upload = await where('review')
    await page.goto(base + '/reviews/prompt', { waitUntil: 'load' }); await settle()
    out.promptTitle = await page.evaluate(() => document.title)
    await page.selectOption('#month', o.month)
    await Promise.all([page.waitForNavigation({ waitUntil: 'load' }), page.click('#preview-btn')]); await settle()
    out.preview = await where('preview')
    out.previewFocused = await page.evaluate(() => document.activeElement && document.activeElement.id)
    out.previewHeading = await page.evaluate(() => { const h = document.querySelector('#preview h2'); return h && h.textContent })
    await page.goto(base + '/reviews/prompt?month=2001-01#preview', { waitUntil: 'load' }); await settle()
    out.error = await where('preview')
    out.errorFocused = await page.evaluate(() => document.activeElement && document.activeElement.id)
    out.errorHeading = await page.evaluate(() => { const h = document.querySelector('#preview h2'); return h && h.textContent })
    // the unsaved-edits guard runs: an edit holds the preview back and says why
    await page.fill('#instructions', 'Something new')
    out.dirty = await page.evaluate(() => ({ disabled: document.getElementById('preview-btn').disabled, note: document.getElementById('preview-note').textContent }))
    // a narrower window (a rotation) brings the current tab back into view, not only the first load (DS-NAV-1, DS-NAV-6)
    await page.goto(base + '/upload', { waitUntil: 'load' }); await settle()
    await page.evaluate(() => { document.querySelector('.topbar nav').scrollLeft = 0 })
    await page.setViewportSize({ width: (o.width || 1280) - 30, height: 800 }); await settle()
    out.resized = await where('review')
  } catch (e) {
    errors.push(String((e && e.stack) || e))
  } finally {
    await browser.close()
  }
  process.stdout.write(JSON.stringify({ ...out, errors }))
})()
