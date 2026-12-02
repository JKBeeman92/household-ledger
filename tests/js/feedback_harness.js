#!/usr/bin/env node
// Hover, focus and press feedback in a real browser (DS-MOTION-4): one page with a control of each kind, on the app's own app.css,
// the shipped kit's theme.css and a11y.js, served from memory, once per motion setting. Prints JSON for tests/test_design_system.py.
//
//   node tests/js/feedback_harness.js '{"page": "/tmp/feedback.html", "static": "app/web/static"}'
const fs = require('fs'), path = require('path')
const { chromium } = require('playwright')

const o = JSON.parse(process.argv[2])
const ORIGIN = 'http://feedback.test'
const TYPES = { '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml' }
const settle = (page) => page.waitForTimeout(400)   // longer than any feedback transition (--dur-slow)

;(async () => {
  const browser = await chromium.launch()
  const out = { errors: [] }
  try {
    for (const motion of ['lively', 'calm', 'still']) {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } })
      await ctx.route(ORIGIN + '/**', (route) => {
        const p = new URL(route.request().url()).pathname
        if (p === '/') return route.fulfill({ status: 200, contentType: 'text/html', body: fs.readFileSync(o.page, 'utf8') })
        const m = p.match(/^\/(static|brand)\/(.+)$/)
        const file = m && path.join(o.static, m[1] === 'brand' ? 'brand' : '', m[2])
        if (file && fs.existsSync(file)) return route.fulfill({ status: 200, contentType: TYPES[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) })
        return route.fulfill({ status: 404, body: '' })
      })
      await ctx.addInitScript((m) => { try { localStorage.setItem('motion', m) } catch (e) {} }, motion)
      const page = await ctx.newPage()
      page.on('console', (msg) => { if (msg.type() === 'error' && !msg.text().startsWith('Failed to load resource')) out.errors.push(`${motion}: ${msg.text()}`) })
      page.on('pageerror', (e) => out.errors.push(`${motion}: ${e}`))
      await page.goto(ORIGIN + '/', { waitUntil: 'load' })
      const cs = (sel, prop) => page.$eval(sel, (el, p) => getComputedStyle(el)[p], prop)
      const ty = (sel) => page.$eval(sel, (el) => new DOMMatrixReadOnly(getComputedStyle(el).transform === 'none' ? undefined : getComputedStyle(el).transform).m42)
      const sx = (sel) => page.$eval(sel, (el) => new DOMMatrixReadOnly(getComputedStyle(el).transform === 'none' ? undefined : getComputedStyle(el).transform).a)
      const away = async () => { await page.mouse.move(5, 790); await page.evaluate(() => document.activeElement && document.activeElement.blur()); await settle(page) }
      const r = out[motion] = {}
      await page.waitForFunction((m) => document.documentElement.dataset.motion === m, motion)

      await away()
      r.restBg = await cs('#btn', 'backgroundColor'); r.tabRestBg = await cs('#tab', 'backgroundColor'); r.rowRestBg = await cs('#cell', 'backgroundColor')
      r.linkRestThickness = await cs('#link', 'textDecorationThickness')
      await page.hover('#btn'); await settle(page)
      r.hoverBg = await cs('#btn', 'backgroundColor'); r.lift = Math.round(await ty('#btn'))
      await page.mouse.down(); await settle(page)
      r.pressScale = Math.round((await sx('#btn')) * 100) / 100
      await page.mouse.up(); await away()
      await page.hover('#off', { force: true }); await settle(page)
      r.disabledLift = Math.round(await ty('#off')); await away()
      await page.hover('#abtn'); await settle(page); r.linkBtnLift = Math.round(await ty('#abtn'))
      await page.mouse.down(); await settle(page); r.linkBtnPressScale = Math.round((await sx('#abtn')) * 100) / 100
      await page.mouse.up(); await away()
      await page.hover('#tab'); await settle(page); r.tabHoverBg = await cs('#tab', 'backgroundColor'); await away()
      await page.hover('#link'); await settle(page); r.linkHoverThickness = await cs('#link', 'textDecorationThickness'); await away()
      // the keyboard: Shift+Tab from the button reaches the link, Tab from it the button; focus-visible gets the hover colours
      await page.focus('#btn'); await page.keyboard.press('Shift+Tab'); await settle(page); r.linkFocusThickness = await cs('#link', 'textDecorationThickness')
      await page.keyboard.press('Tab'); await settle(page); r.focusBg = await cs('#btn', 'backgroundColor')
      r.outlineTransition = await page.$eval('#btn', (el) => /outline|all/.test(getComputedStyle(el).transitionProperty))
      await page.focus('#tab'); await page.keyboard.press('Shift+Tab'); await page.keyboard.press('Tab'); await settle(page); r.tabFocusBg = await cs('#tab', 'backgroundColor')
      await page.focus('#rowlink'); await settle(page); r.rowFocusBg = await cs('#cell', 'backgroundColor')
      await away()
      // the definition: shown on hover, kept while the pointer moves down onto it, closed by Esc
      await page.hover('#dfn'); await settle(page)
      r.popShown = await page.$eval('.dfn-pop', (el) => !el.hidden)
      const d = await page.$eval('#dfn', (el) => el.getBoundingClientRect().toJSON()), pb = await page.$eval('.dfn-pop', (el) => el.getBoundingClientRect().toJSON())
      for (let y = d.bottom - 2; y <= pb.top + 6; y += 2) await page.mouse.move(d.left + 4, y)
      await settle(page)
      r.popOnItself = await page.$eval('.dfn-pop', (el) => !el.hidden)
      // a marker's tip can be hovered, so it lies under the markers: the next marker is still the one the pointer finds
      await page.$eval('#evtip', (el) => { el.hidden = false })   // the presses above were taps outside it, which close it
      r.nextMarkerUnderTip = await page.$eval('#m2', (b) => { const q = b.getBoundingClientRect(), t = document.getElementById('evtip').getBoundingClientRect()
        const x = q.left + q.width / 2, y = Math.max(q.top, t.top) + 4; const hit = document.elementFromPoint(x, y); return t.bottom > q.top + 4 && t.right > x ? hit && hit.id : 'tip does not overlap' })
      // a marker's tip stays for a tap on itself or on a marker, and goes for a tap anywhere else (a tapped button may never blur)
      const evOpen = () => page.$eval('#evtip', (el) => !el.hidden)
      const eb = await page.$eval('#evtip', (el) => el.getBoundingClientRect().toJSON())
      await page.mouse.click(eb.right - 4, eb.bottom - 4); r.evTipAfterTapOnIt = await evOpen()
      await page.click('#m1'); r.evTipAfterTapOnMarker = await evOpen()
      await page.mouse.click(5, 790); r.evTipAfterTapElsewhere = await evOpen()
      await away()
      // a chart's tip, shown as a chart shows it; Esc closes it and the popover together
      await page.$eval('#tip', (el) => { el.hidden = false })
      await settle(page)
      await page.keyboard.press('Escape')
      r.popAfterEsc = await page.$eval('.dfn-pop', (el) => !el.hidden); r.tipAfterEsc = await page.$eval('#tip', (el) => !el.hidden)
      // the tip's way out: still in the page for the length of its fade, then gone
      await page.$eval('#tip', (el) => { el.hidden = false })
      await settle(page)
      r.tipDisplayJustAfterHide = await page.$eval('#tip', (el) => { el.hidden = true; return getComputedStyle(el).display })
      await settle(page)
      r.tipDisplayLater = await cs('#tip', 'display')
      await ctx.close()
    }
  } catch (e) {
    out.errors.push(String(e && e.stack || e))
  } finally {
    await browser.close()
  }
  process.stdout.write(JSON.stringify(out))
})()
