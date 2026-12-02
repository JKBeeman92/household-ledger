#!/usr/bin/env node
// Ambient motion in a real browser (DS-MOTION-3): the sign-in page as the app rendered it and a page with a running job, the
// dashboard's masthead and the header's mark, served from memory with the app's own static files and a kit's brand directory,
// once per motion setting and mode. Prints JSON for tests/test_design_system.py.
//
//   node tests/js/ambient_harness.js '{"pages": {"/login": "/tmp/login.html", "/busy": "/tmp/busy.html"}, "static": "app/web/static",
//                                      "kits": {"bearings": "app/web/static/brand", "war-of-the-ring": "examples/brand-kits/war-of-the-ring"}}'
const fs = require('fs'), path = require('path')
const { chromium } = require('playwright')

const o = JSON.parse(process.argv[2])
const ORIGIN = 'http://ambient.test'
const TYPES = { '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml' }

;(async () => {
  const browser = await chromium.launch()
  const out = { errors: [], kits: {} }
  const open = async (kit, where, { motion = null, theme = 'dark', reducedMotion = 'no-preference' } = {}) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion })
    await ctx.route(ORIGIN + '/**', (route) => {
      const p = new URL(route.request().url()).pathname
      if (o.pages[p]) return route.fulfill({ status: 200, contentType: 'text/html', body: fs.readFileSync(o.pages[p], 'utf8') })
      let file = null
      if (p.startsWith('/brand/')) {   // the kit's file, else the shipped one (a kit without custom.css gets an empty one, as brand.py serves it)
        const name = p.slice('/brand/'.length)
        file = [path.join(o.kits[kit], name), path.join(o.static, 'brand', name)].find((f) => fs.existsSync(f))
        if (!file && name === 'custom.css') return route.fulfill({ status: 200, contentType: 'text/css', body: '' })
      } else if (p.startsWith('/static/')) file = path.join(o.static, p.slice('/static/'.length))
      if (file && fs.existsSync(file)) return route.fulfill({ status: 200, contentType: TYPES[path.extname(file)] || 'application/octet-stream', body: fs.readFileSync(file) })
      return route.fulfill({ status: 404, body: '' })
    })
    await ctx.addInitScript(([m, t]) => { try { if (m) localStorage.setItem('motion', m); localStorage.setItem('theme', t) } catch (e) {} }, [motion, theme])
    const page = await ctx.newPage()
    const tag = `${kit} ${where} ${motion || 'unset'} ${theme}`
    page.on('console', (m) => { if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) out.errors.push(`${tag}: ${m.text()}`) })
    page.on('pageerror', (e) => out.errors.push(`${tag}: ${e}`))
    await page.goto(ORIGIN + where, { waitUntil: 'load' })
    await page.waitForTimeout(150)
    return { ctx, page }
  }
  // every running animation (not a transition): its keyframes, what it runs on, how many cycles and how long one takes
  const anims = (page) => page.evaluate(() => document.getAnimations().filter((a) => a.animationName).map((a) => {
    const t = a.effect.target, timing = a.effect.getComputedTiming()
    const part = ['.wordmark', '.masthead', '#build-panel', '#review-job', '#gen-wait', '.login'].find((sel) => t.closest(sel)) || t.tagName.toLowerCase()
    return { name: a.animationName, on: part + (t.matches('.login') ? '' : ' ' + t.tagName.toLowerCase()) + (a.effect.pseudoElement || ''),
      iterations: timing.iterations === Infinity ? 'infinite' : timing.iterations, duration: timing.duration }
  }))
  const decorative = (list) => list.filter((a) => a.name !== 'bl-sweep' && (a.iterations === 'infinite' || a.duration * a.iterations >= 8000)).length
  try {
    for (const kit of Object.keys(o.kits)) {
      const k = out.kits[kit] = {}
      for (const theme of ['dark', 'light']) {
        for (const motion of ['lively', 'calm', 'still', null]) {
          const key = `${theme} ${motion || 'reduce'}`
          const r = k[key] = {}
          // the sign-in page (with nothing stored the OS asks for reduced motion)
          let { ctx, page } = await open(kit, '/login', { motion, theme, reducedMotion: motion ? 'no-preference' : 'reduce' })
          r.motion = await page.evaluate(() => document.documentElement.dataset.motion)
          r.login = await anims(page)
          r.loginDecorative = decorative(r.login)
          if (motion === 'lively') {
            Object.assign(r, await page.evaluate(() => {
              const login = document.querySelector('.login'), card = document.querySelector('.login .card').getBoundingClientRect()
              const hit = document.elementFromPoint(card.left + card.width / 2, card.top + card.height / 2)
              return { backdrop: getComputedStyle(login, '::before').backgroundImage, overlay: getComputedStyle(login, '::after').backgroundImage,
                ownBackground: getComputedStyle(login).backgroundImage, cardOnTop: !!hit.closest('.card'),
                scrolls: document.documentElement.scrollWidth > innerWidth || document.documentElement.scrollHeight > innerHeight,
                sheet: [card.right + 4, card.bottom + 6] }
            }))
            // the earlier sheets under the card still show above the backdrop: the pixels where only a sheet lies change without them
            const clip = { x: Math.round(r.sheet[0]) - 2, y: Math.round(r.sheet[1]) - 2, width: 4, height: 4 }
            await page.evaluate(() => { for (const a of document.getAnimations()) a.pause() })
            const withSheets = (await page.screenshot({ clip })).toString('base64')
            await page.addStyleTag({ content: '.sheet-stack::before, .sheet-stack::after { visibility: hidden; }' })
            r.sheetsShow = withSheets !== (await page.screenshot({ clip })).toString('base64')
          }
          await ctx.close()
          // a page with running jobs, the dashboard's masthead and the header's mark
          ;({ ctx, page } = await open(kit, '/busy', { motion, theme, reducedMotion: motion ? 'no-preference' : 'reduce' }))
          r.busy = await anims(page)
          r.busyDecorative = decorative(r.busy)
          // a job's bar sweeps inside its host: sampled through a sweep, the page never grows wider than the window
          r.busyScrolls = false
          for (let i = 0; i < 16; i++) {
            if (await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)) r.busyScrolls = true
            await page.waitForTimeout(90)
          }
          await page.hover('.topbar .wordmark')
          r.wordmarkHover = (await anims(page)).filter((a) => a.on.startsWith('.wordmark'))
          await ctx.close()
        }
      }
    }
  } catch (e) {
    out.errors.push(String(e && e.stack || e))
  }
  await browser.close()
  process.stdout.write(JSON.stringify(out))
})()
