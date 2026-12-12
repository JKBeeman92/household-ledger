#!/usr/bin/env node
// The 0.9.0 release-wide UX review, dashboard and check-in half, in a real browser: what each fix looks like to a phone and a desk.
// Prints JSON for tests/test_release_ux_090.py. Read-only: it presses chips and the life-event picker, never a save.
//
//   node tests/js/release_090_harness.js http://127.0.0.1:8311 '{"width": 390, "theme": "dark", "checkin": "2026-06"}'
//
// width and theme as the other harnesses take them; checkin: a month whose check-in page to read as well.
const { chromium } = require('playwright')

const [base, raw] = process.argv.slice(2)
const o = JSON.parse(raw || '{}')
const HYPHEN_MINUS = /-[$\d]/   // a hyphen-minus before a figure: the page's minus is U+2212, as the server writes it (DS-WORD-6)

const sideways = () => document.documentElement.scrollWidth - document.documentElement.clientWidth

;(async () => {
  const browser = await chromium.launch()
  const errors = [], out = {}
  try {
    const ctx = await browser.newContext({ viewport: { width: o.width || 1280, height: 900 } })
    const page = await ctx.newPage()
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
    page.on('pageerror', (e) => errors.push(String(e)))
    await page.goto(base + '/api/status')
    await page.evaluate((t) => { localStorage.setItem('theme', t); localStorage.removeItem('dash.params') }, o.theme || 'light')
    await page.goto(base + '/', { waitUntil: 'load' })
    await page.waitForFunction(() => window.dash && dash.data('monthly').status === 'ok', null, { timeout: 20000 })
    out.sideways = {}

    // Overview: Before and after a life event (the move, which has no 12-month comparison), and a chip filter that matches nothing
    await page.click('#tab-overview'); await page.waitForTimeout(150)
    out.sideways.overview = await page.evaluate(sideways)
    await page.selectOption('#ba-event', { label: 'Oct 2025: Moved to a bigger hole, rent goes up (move)' }); await page.waitForTimeout(150)
    // the sample has a budget month in every window, so take the 12-month rows out of what the page reads, as a household with a gap sees it
    await page.evaluate(() => { const read = dash.data.bind(dash); dash.data = (id) => { const g = read(id); return id === 'before_after' ? { ...g, data: g.data.filter((r) => r.n !== 12) } : g }; dash.setParams({ ba_n: 3 }) })
    await page.waitForTimeout(150)
    out.ba = await page.evaluate(() => {
      const gone = document.getElementById('ba-gone')
      return {
        seg: [...document.querySelectorAll('#ba-n button')].map((b) => ({ n: b.dataset.n, ariaDisabled: b.getAttribute('aria-disabled'), describedby: b.getAttribute('aria-describedby') })),
        gone: gone ? gone.textContent : null,
        finding: document.querySelector('[data-draw="fd-ba"]').textContent,
        key: [...document.querySelectorAll('#ba-card .key li')].map((li) => li.textContent),
        savings: [...document.querySelectorAll('[data-draw="ba-compare"] tr')].map((tr) => [...tr.children].map((c) => c.textContent)).find((r) => r[0] === 'Savings rate'),
      }
    })
    await page.evaluate(() => { document.querySelector('#ba-n button[data-n="12"]').focus() })
    out.ba.focused = await page.evaluate(() => { const b = document.activeElement; return { n: b.dataset.n, description: (document.getElementById(b.getAttribute('aria-describedby')) || {}).textContent || null } })
    await page.evaluate(() => { dash.setParams({ ba_n: null }) }); await page.reload({ waitUntil: 'load' })   // the page as it was, the stub gone
    await page.waitForFunction(() => window.dash && dash.data('monthly').status === 'ok', null, { timeout: 20000 })
    await page.click('#tab-overview'); await page.waitForTimeout(150)
    await page.evaluate(() => dash.setParams({ evf: { kind: 'health', person: 'Rosie' } })); await page.waitForTimeout(150)
    out.noMatch = await page.evaluate(() => { const ul = document.querySelector('[data-draw="event-list"]'), d = ul.closest('details')
      return { shown: d.style.display !== 'none', summary: d.querySelector('summary').textContent, items: [...ul.children].map((li) => li.textContent) } })
    // Coming up with only its life-event rows (the sample's has bills and targets too, which no chip hides), and then every life event moved past
    // the period, so it has none: neither list goes quiet, and "to see them" is said only when there is one to see (review findings 5, 6)
    const listed = (draw) => page.evaluate((draw) => { const ul = document.querySelector(`[data-draw="${draw}"]`), d = ul.closest('details')
      return { shown: d.style.display !== 'none', summary: d.querySelector('summary').textContent, items: [...ul.children].map((li) => li.textContent) } }, draw)
    await page.evaluate(() => { const cu = HL.comingUp; HL.comingUp = () => { const c = cu(); return c && { ...c, rows: c.rows.filter((r) => r.event) } }; dash.setParams({ evf: { kind: 'health', person: 'Rosie', n: 1 } }) })
    await page.waitForTimeout(150)
    out.comingNoMatch = await listed('coming-list')
    await page.evaluate(() => { const read = dash.data.bind(dash); dash.data = (id) => { const g = read(id); return id === 'events' && g.status === 'ok' ? { ...g, data: g.data.map((e) => ({ ...e, m: '2099-01' })) } : g }; dash.setParams({ evf: { kind: 'health', person: 'Rosie', n: 2 } }) })
    await page.waitForTimeout(150)
    out.noneInPeriod = await listed('event-list')
    await page.evaluate(() => dash.setParams({ evf: null })); await page.reload({ waitUntil: 'load' })   // the stubs gone
    await page.waitForFunction(() => window.dash && dash.data('monthly').status === 'ok', null, { timeout: 20000 })

    // Last month: the figures behind the two bar charts and the axes, and the By person key
    await page.click('#tab-lastmonth'); await page.waitForTimeout(150)
    out.sideways.lastmonth = await page.evaluate(sideways)
    out.lastmonth = await page.evaluate(() => ({
      avg: [...document.querySelectorAll('[data-draw="dt-lm-avg"] tr')].map((tr) => tr.lastElementChild.textContent),
      plan: [...document.querySelectorAll('[data-draw="dt-lm-var"] tr')].map((tr) => tr.lastElementChild.textContent),
      cats: [...document.querySelectorAll('[data-draw="lm-cats"] tr')].map((tr) => [...tr.cells].map((c, i) => (i ? c : c.firstChild || c).textContent)),   // Detail, By category (a name's first line: its rows link sits under it, #331)
      ticks: [...document.querySelectorAll('.chart[data-draw="lm-var"] .tick text, .chart[data-draw="lm-avg"] .tick text')].map((t) => t.textContent),
      peopleKey: [...document.querySelectorAll('#lm-people-card .key li')].map((li) => li.textContent),
      // #300: the headline, its chips and Before setting next month say one thing about a savings envelope; the emergency fund card
      take: document.querySelector('[data-draw="lm-take"]').textContent,
      chips: [...document.querySelectorAll('[data-draw="lm-chips"] li')].map((li) => li.textContent),
      summary: [...document.querySelectorAll('[data-draw="lm-summary"] li')].map((li) => li.getAttribute('aria-label')),
      catsKey: [...document.querySelectorAll('[data-draw="lm-cats-key"] li')].map((li) => li.textContent),
      ef: document.querySelector('[data-draw="lm-ef"]').textContent,
      fdVar: document.querySelector('[data-draw="fd-lm-var"]').textContent,
    }))

    // Quarter: the two Change headers, one minus glyph through the table, and the key line that stays one line of words
    await page.click('#tab-quarter'); await page.waitForTimeout(150)
    out.sideways.quarter = await page.evaluate(sideways)
    out.quarter = await page.evaluate(() => {
      const li = [...document.querySelectorAll('#quarter .key li')].find((x) => x.textContent.startsWith('also a year before'))
      const kids = li ? [...li.children] : []
      return {
        heads: [...document.querySelector('[data-draw="q-compare"]').closest('table').querySelectorAll('thead th')].map((th) => th.textContent),
        compare: document.querySelector('[data-draw="q-compare"]').textContent,
        year: (document.querySelector('[data-draw="y-compare"]') || {}).textContent || '',
        movers: document.querySelector('[data-draw="q-movers-prev"]').textContent,
        alsoItems: kids.length, alsoTop: kids.map((k) => Math.round(k.getBoundingClientRect().top)),
        alsoFirstLine: li && !li.hidden ? li.firstElementChild.getClientRects()[0].width : 0,
        alsoHidden: li ? li.hidden : null,   // the key line shows only while a row carries the stamp (DS-WORD-3)
      }
    })

    if (o.checkin) {
      await page.goto(`${base}/checkin/${o.checkin}`, { waitUntil: 'load' }); await page.waitForTimeout(150)
      out.sideways.checkin = await page.evaluate(sideways)
      // every step opened, as a household working through it reads them (opening a read-only step marks it read, on a throwaway database)
      await page.evaluate(() => document.querySelectorAll('details.step').forEach((d) => { d.open = true })); await page.waitForTimeout(300)
      out.sideways.checkinOpen = await page.evaluate(sideways)
      out.checkin = await page.evaluate(() => Object.fromEntries([...document.querySelectorAll('details.step')].map((d) => [d.dataset.step, d.querySelector('.step-body').innerText])))
    }
  } catch (e) {
    errors.push(String(e))
  } finally {
    await browser.close()
  }
  out.errors = errors
  out.hyphen = HYPHEN_MINUS.source
  process.stdout.write(JSON.stringify(out))
})()
