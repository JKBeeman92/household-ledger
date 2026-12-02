#!/usr/bin/env node
// The motion switch in a real browser (DS-MOTION-2, DS-NAV-3): the pages as the app rendered them, served from memory with the
// app's own static files, so the sign-in page needs no identity provider. Prints JSON for tests/test_design_system.py.
//
//   node tests/js/motion_harness.js '{"pages": {"/": "/tmp/home.html", "/login": "/tmp/login.html"}, "static": "app/web/static"}'
const fs = require('fs'), path = require('path')
const { chromium } = require('playwright')

const o = JSON.parse(process.argv[2])
const ORIGIN = 'http://motion.test'
const TYPES = { '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml' }

;(async () => {
  const browser = await chromium.launch()
  const out = { errors: [], pages: {} }
  const serve = async (ctx) => ctx.route(ORIGIN + '/**', (route) => {
    const p = new URL(route.request().url()).pathname
    if (o.pages[p]) return route.fulfill({ status: 200, contentType: 'text/html', body: fs.readFileSync(o.pages[p], 'utf8') })
    const m = p.match(/^\/(static|brand)\/(.+)$/)
    const file = m && path.join(o.static, m[1] === 'brand' ? 'brand' : '', m[2])
    if (file && fs.existsSync(file)) return route.fulfill({ status: 200, contentType: TYPES[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) })
    return route.fulfill({ status: 404, body: '' })
  })
  // the setting, the words and the glyph the eye sees on the switch (the glyph is all a phone shows), its name, what a screen
  // reader was last told in the status region beside it, and what is stored
  const state = (page) => page.evaluate(() => {
    const btn = document.getElementById('motion-toggle')
    let stored; try { stored = localStorage.getItem('motion') } catch (e) { stored = 'throws' }
    const glyphs = [...btn.querySelectorAll('svg.glyph')].filter((g) => getComputedStyle(g).display !== 'none' && g.getBoundingClientRect().width > 0)
    const said = btn.nextElementSibling && btn.nextElementSibling.matches('[role=status]') ? btn.nextElementSibling.textContent : null
    return { motion: document.documentElement.dataset.motion, shown: btn.querySelector('.lbl').innerText.trim(),
      glyph: glyphs.map((g) => g.querySelector('use').getAttribute('href').split('#')[1]).join(' '), name: btn.getAttribute('aria-label'), said, stored }
  })
  const open = async (where, { reducedMotion = 'no-preference', storageThrows = false, width = 1280 } = {}) => {
    const ctx = await browser.newContext({ viewport: { width, height: 800 }, reducedMotion })
    await serve(ctx)
    if (storageThrows) await ctx.addInitScript(() => { for (const k of ['getItem', 'setItem']) Storage.prototype[k] = () => { throw new DOMException('denied', 'SecurityError') } })
    const page = await ctx.newPage()
    // a file the app builds (the glyph sprite, the kit's words) is not served here; a missing motion.js shows in what the switch does
    page.on('console', (m) => { if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) out.errors.push(`${where}: ${m.text()}`) })
    page.on('pageerror', (e) => out.errors.push(`${where}: ${e}`))
    await page.goto(ORIGIN + where, { waitUntil: 'load' })
    return { ctx, page }
  }
  try {
    for (const where of Object.keys(o.pages)) {
      const r = out.pages[where] = {}
      // nothing stored: lively; each press moves one step on and is stored; a reload keeps it. At a phone's width, where the
      // switch shows its glyph alone, so the glyph must change with the setting
      let { ctx, page } = await open(where, { width: 390 })
      r.fresh = await state(page)
      r.presses = []
      for (let i = 0; i < 3; i++) { await page.click('#motion-toggle'); r.presses.push(await state(page)) }
      await page.click('#motion-toggle'); await page.reload({ waitUntil: 'load' })
      r.reloaded = await state(page)
      await ctx.close()
      // nothing stored and the OS asks for reduced motion: still; a press is a choice, and it wins over the OS after a reload
      ;({ ctx, page } = await open(where, { reducedMotion: 'reduce' }))
      r.reduce = await state(page)
      await page.click('#motion-toggle'); await page.reload({ waitUntil: 'load' })
      r.reduceChosen = await state(page)
      await ctx.close()
      // nothing stored and the OS setting changes while the page is open: the page and the switch follow it
      ;({ ctx, page } = await open(where))
      await page.emulateMedia({ reducedMotion: 'reduce' })
      await page.waitForFunction(() => document.documentElement.dataset.motion !== 'lively', null, { timeout: 2000 }).catch(() => {})   // the change event comes on the next frame
      r.osChanged = await state(page)
      await ctx.close()
      // storage that throws: the page still loads and the switch still works, for this page
      ;({ ctx, page } = await open(where, { storageThrows: true }))
      r.noStorage = await state(page)
      await page.click('#motion-toggle')
      r.noStoragePressed = await state(page)
      await ctx.close()
    }
  } catch (e) {
    out.errors.push(String(e && e.stack || e))
  } finally {
    await browser.close()
  }
  process.stdout.write(JSON.stringify(out))
})()
