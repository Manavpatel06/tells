import assert from 'node:assert/strict'
import { chromium } from '@playwright/test'

const origin = 'http://127.0.0.1:5173'
const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const pageErrors = []
page.on('pageerror', error => pageErrors.push(error.message))
await page.emulateMedia({ reducedMotion: 'reduce' })
await page.addInitScript(() => {
  const fillText = CanvasRenderingContext2D.prototype.fillText
  window.__drawnPinRanks = new Set()
  CanvasRenderingContext2D.prototype.fillText = function (...args) {
    if (this.font.includes('11px') && /^\d+$/.test(String(args[0]))) {
      window.__drawnPinRanks.add(Number(args[0]))
    }
    return fillText.apply(this, args)
  }
})

async function waitForBoardDraw() {
  await page.locator('canvas').first().evaluate(canvas => new Promise(resolve => {
    requestAnimationFrame(() => requestAnimationFrame(resolve))
  }))
}

try {
  await page.route('**/data/index.json', async route => {
    await new Promise(resolve => setTimeout(resolve, 150))
    await route.continue()
  })
  await page.route('**/data/teams/cloud9/**', async route => {
    await new Promise(resolve => setTimeout(resolve, 150))
    await route.continue()
  })
  await page.goto(`${origin}/`)
  await page.locator('.header-placeholder-title').waitFor()
  assert.doesNotMatch(await page.locator('.page-header').innerText(), /Tells|No games/)
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  const defaultSelection = await page.evaluate(async () => {
    const data = await fetch('/data/index.json').then(response => response.json())
    const team = data.teams.find(item => item.slug === 'cloud9')
    return team.maps.reduce((best, map) => map.games > best.games ? map : best).slug
  })
  assert.equal(new URL(page.url()).searchParams.get('team'), 'cloud9')
  assert.equal(new URL(page.url()).searchParams.get('map'), defaultSelection)

  await page.goto(`${origin}/?team=cloud9&map=lotus&side=attack&view=utility`)
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  await waitForBoardDraw()
  assert.equal(new URL(page.url()).searchParams.get('team'), 'cloud9')
  assert.equal(await page.locator('canvas[role="img"]').count(), 1)
  assert.ok(await page.locator('.habit-row').count() >= 10)
  assert.equal(await page.evaluate(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches), true)
  assert.deepEqual(
    await page.evaluate(() => [...window.__drawnPinRanks].sort((left, right) => left - right)),
    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
  )
  assert.equal(await page.getByRole('button', { name: 'Cloud9' }).count(), 1)
  assert.equal(await page.locator('.picker-chevron').innerText(), '')
  await page.screenshot({ path: '../docs/screenshots/cloud9-lotus-attack-utility.png', fullPage: true })

  const roundFilters = page.getByRole('group', { name: 'Utility round type' })
  await roundFilters.getByRole('button', { name: 'Pistol', exact: true }).click()
  assert.equal(new URL(page.url()).searchParams.get('rounds'), 'pistol')
  assert.equal(await roundFilters.getByRole('button', { name: 'Pistol', exact: true }).getAttribute('aria-pressed'), 'true')
  await waitForBoardDraw()
  assert.ok(await page.locator('.habit-row').count() > 0)
  assert.match(await page.locator('.habit-row .frequency-line').first().innerText(), /^\d+ of \d+ attack pistols, \d+%$/)
  await page.screenshot({ path: '../docs/screenshots/cloud9-lotus-attack-pistol.png', fullPage: true })
  await roundFilters.getByRole('button', { name: 'Full buy', exact: true }).click()
  assert.equal(new URL(page.url()).searchParams.get('rounds'), 'full')
  await roundFilters.getByRole('button', { name: 'All rounds', exact: true }).click()
  assert.equal(new URL(page.url()).searchParams.has('rounds'), false)

  await page.locator('.habit-row').first().click()
  await page.getByRole('heading', { name: 'Omen, Dark Cover' }).waitFor()
  assert.match(await page.locator('.detail-sentence').innerText(), /of 155 attack rounds/)
  await page.keyboard.press('Escape')
  assert.equal(await page.locator('.detail-drawer').count(), 0)

  const firstHabit = page.locator('.habit-row').first()
  await firstHabit.focus()
  await page.keyboard.press('ArrowDown')
  assert.equal(await page.locator('.habit-row').nth(1).getAttribute('aria-pressed'), 'true')

  await page.getByRole('button', { name: 'Defense', exact: true }).click()
  await page.getByRole('button', { name: 'Operator', exact: true }).click()
  assert.equal(new URL(page.url()).searchParams.get('side'), 'defense')
  assert.equal(new URL(page.url()).searchParams.get('view'), 'operator')

  await page.goto(`${origin}/?team=sentinels&map=lotus&side=attack&view=operator`)
  await page.getByRole('heading', { name: 'Operator profile' }).waitFor()
  assert.equal(await page.getByRole('button', { name: 'All maps' }).getAttribute('aria-pressed'), 'true')
  assert.ok(await page.locator('.operator-list').count() > 0)
  await page.screenshot({ path: '../docs/screenshots/sentinels-lotus-attack-operator.png', fullPage: true })

  await page.goto(`${origin}/?team=cloud9&map=lotus&side=defense&view=operator`)
  await page.getByRole('heading', { name: 'Operator profile' }).waitFor()
  await page.getByRole('button', { name: 'All maps' }).click()
  assert.equal(await page.getByRole('button', { name: 'All maps' }).getAttribute('aria-pressed'), 'true')
  const selectedScopeColors = await page.getByRole('button', { name: 'All maps' }).evaluate(button => ({
    background: getComputedStyle(button).backgroundColor,
    color: getComputedStyle(button).color,
  }))
  assert.deepEqual(selectedScopeColors, { background: 'rgb(30, 106, 134)', color: 'rgb(255, 255, 255)' })
  assert.ok(await page.locator('.operator-maps').count() > 0)
  assert.match(await page.locator('.rail-note').innerText(), /^Across \d+ games on \d+ maps\.$/)
  await page.getByText('No Op spots on this map', { exact: true }).waitFor()
  await page.screenshot({ path: '../docs/screenshots/cloud9-all-maps-operator.png', fullPage: true })
  await page.getByRole('button', { name: 'This map' }).click()
  assert.equal(await page.getByRole('button', { name: 'This map' }).getAttribute('aria-pressed'), 'true')

  await page.goto(`${origin}/?team=cloud9&map=abyss&side=attack&view=utility`)
  await page.getByText('No games on Abyss for Cloud9 in this data. Pick another map.', { exact: true }).waitFor()

  await page.goto(`${origin}/?team=cloud9&map=lotus&side=attack&view=utility`)
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  await page.goto(`${origin}/?team=cloud9&map=lotus&side=defense&view=sites`)
  await page.getByText('Site hits are measured on attack.', { exact: true }).waitFor()
  assert.equal(await page.locator('.site-list').count(), 0)

  await page.goto(`${origin}/?team=cloud9&map=lotus&side=attack&view=utility`)
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  await page.setViewportSize({ width: 375, height: 900 })
  const mobileWidth = await page.evaluate(() => document.documentElement.scrollWidth)
  assert.ok(mobileWidth <= 375, `Mobile page overflows to ${mobileWidth}px.`)

  await page.setViewportSize({ width: 1440, height: 1100 })
  await page.goto(`${origin}/sheet?team=cloud9&map=lotus`)
  await page.locator('.print-sheet').waitFor()
  await waitForBoardDraw()
  assert.equal(await page.locator('.page-header').count(), 0)
  assert.equal(await page.locator('.map-control, .side-control').count(), 0)
  assert.equal(await page.locator('.sheet-toolbar button').count(), 2)
  await page.getByText('Site hits are measured on attack.', { exact: true }).waitFor()
  assert.match(await page.locator('.sheet-defense .sheet-players').innerText(), /3 of 3 Op kills, 2 first kills/)
  const captionIsBelowMap = await page.locator('.sheet-attack .map-caption').evaluate(caption => {
    const map = caption.closest('.map-figure')?.querySelector('.map-frame')
    if (!map) return false
    return caption.getBoundingClientRect().top >= map.getBoundingClientRect().bottom
  })
  assert.ok(captionIsBelowMap)
  await page.screenshot({ path: '../docs/screenshots/cloud9-lotus-sheet.png', fullPage: true })
  await page.emulateMedia({ media: 'print' })
  for (const format of ['A4', 'Letter']) {
    const pdf = await page.pdf({ format, landscape: true, printBackground: true, preferCSSPageSize: true })
    const pages = Buffer.from(pdf).toString('latin1').match(/\/Type\s*\/Page\b/g)?.length ?? 0
    assert.equal(pages, 1, `Expected one printed ${format} sheet page, got ${pages}.`)
  }
  await page.emulateMedia({ media: 'screen' })
  await page.getByRole('button', { name: 'Back to board' }).click()
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  assert.equal(new URL(page.url()).pathname, '/')
  assert.deepEqual(pageErrors, [])
  console.log('Browser checks passed: URL selections, round-type filters, habit detail/Escape, navigation, Operator scopes, 375px layout, and one-page A4/Letter sheets.')
} finally {
  await browser.close()
}