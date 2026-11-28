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
  window.__footprintDots = []
  CanvasRenderingContext2D.prototype.fillText = function (...args) {
    if (this.font.includes('11px') && /^\d+$/.test(String(args[0]))) {
      window.__drawnPinRanks.add(Number(args[0]))
    }
    return fillText.apply(this, args)
  }
  const arc = CanvasRenderingContext2D.prototype.arc
  const fill = CanvasRenderingContext2D.prototype.fill
  const arcRadii = new WeakMap()
  CanvasRenderingContext2D.prototype.arc = function (...args) {
    arcRadii.set(this, Number(args[2]))
    return arc.apply(this, args)
  }
  CanvasRenderingContext2D.prototype.fill = function (...args) {
    const radius = arcRadii.get(this)
    if (radius > 0 && radius <= 2.2 && window.__footprintDots.length < 5000) {
      window.__footprintDots.push({ color: String(this.fillStyle), opacity: this.globalAlpha })
    }
    return fill.apply(this, args)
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
  assert.match(await page.getByRole('link', { name: 'Compare' }).getAttribute('href'), /^\/compare\?a=cloud9&b=[^&]+&map=[^&]+&side=attack$/)
  await page.getByRole('button', { name: 'Cloud9' }).click()
  await page.keyboard.press('Escape')
  assert.equal(await page.getByRole('button', { name: 'Cloud9' }).getAttribute('aria-expanded'), 'false')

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

  await page.setViewportSize({ width: 1920, height: 1080 })
  await page.locator('.habit-row').nth(2).click()
  const detail = page.locator('.detail-drawer')
  await detail.waitFor()
  const detailBounds = await detail.boundingBox()
  assert.ok(detailBounds && detailBounds.y >= 0 && detailBounds.y + detailBounds.height <= 1080,
    `Habit detail is outside the viewport: ${JSON.stringify(detailBounds)}`)
  assert.equal(await page.locator('.habit-row').count(), 0)
  assert.match(await page.locator('.detail-sentence').innerText(), /90% range \d+–\d+%/)
  assert.match(await page.locator('.detail-interval').innerText(), /90% Wilson range: \d+\.\d–\d+\.\d%/)
  assert.match(await page.locator('.detail-timing').innerText(), /^median .* after barrier drop \(middle half /)
  assert.ok(await page.locator('.detail-round-counts li').count() >= 4)
  await page.screenshot({ path: '../docs/screenshots/cloud9-habit-detail.png' })
  await page.getByRole('button', { name: 'Back to habits' }).click()
  assert.equal(await page.locator('.habit-row').nth(2).getAttribute('aria-pressed'), 'true')
  assert.equal(await page.evaluate(() => document.activeElement?.classList.contains('habit-row')), true)
  await page.locator('.habit-row').nth(2).click()
  await page.keyboard.press('Escape')
  assert.equal(await page.locator('.detail-drawer').count(), 0)
  assert.equal(await page.locator('.habit-row').nth(2).getAttribute('aria-pressed'), 'true')

  const firstHabit = page.locator('.habit-row').first()
  await firstHabit.focus()
  await page.keyboard.press('ArrowDown')
  assert.equal(await page.locator('.habit-row').nth(1).getAttribute('aria-pressed'), 'true')

  await page.setViewportSize({ width: 1440, height: 1000 })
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
  await waitForBoardDraw()
  const footprintDotStyles = await page.evaluate(() => ({
    ink: getComputedStyle(document.documentElement).getPropertyValue('--ink').trim().toLowerCase(),
    dots: window.__footprintDots,
  }))
  assert.ok(footprintDotStyles.dots.length > 0, 'No footprint dots were drawn.')
  assert.ok(footprintDotStyles.dots.every(dot => dot.color.toLowerCase() === footprintDotStyles.ink),
    `Footprint dots should use --ink: ${JSON.stringify([...new Set(footprintDotStyles.dots.map(dot => dot.color))])}`)
  assert.ok(footprintDotStyles.dots.every(dot => dot.opacity >= 0.18 && dot.opacity <= 0.55),
    'Footprint dot opacity should match intensity.')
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

  await page.evaluate(() => { window.__drawnPinRanks = new Set() })
  await page.goto(`${origin}/compare?a=cloud9&b=sentinels&map=lotus&side=attack`)
  await page.locator('.compare-column-header').first().waitFor()
  await page.locator('.compare-grid canvas').nth(1).waitFor()
  assert.equal(new URL(page.url()).searchParams.get('a'), 'cloud9')
  assert.equal(new URL(page.url()).searchParams.get('b'), 'sentinels')
  assert.equal(new URL(page.url()).searchParams.get('map'), 'lotus')
  assert.equal(await page.locator('.compare-column').count(), 2)
  assert.equal(await page.locator('.compare-grid canvas[role="img"]').count(), 2)
  assert.ok(await page.locator('.compare-column').nth(0).locator('.compare-habit-row').count() >= 5)
  assert.ok(await page.locator('.compare-column').nth(1).locator('.compare-habit-row').count() >= 5)
  assert.match(await page.locator('.compare-matchup').innerText(), /Cloud9 attack vs Sentinels defense on Lotus: \d+ and \d+ games in this data\./)
  await waitForBoardDraw()
  await Promise.all(await page.locator('.compare-grid canvas').evaluateAll(canvases => canvases.map(canvas => new Promise(resolve => {
    requestAnimationFrame(() => requestAnimationFrame(resolve))
  }))))
  assert.deepEqual(
    await page.evaluate(() => [...window.__drawnPinRanks].sort((left, right) => left - right)),
    [1, 2, 3, 4, 5],
  )
  assert.equal(await page.locator('.compare-column').nth(0).locator('.compare-sites').count(), 1)
  assert.equal(await page.locator('.compare-column').nth(1).locator('.compare-sites').count(), 0)
  assert.ok((await page.locator('.compare-sites .round-type-heading > span').allInnerTexts()).every(text => !/^0 rounds?,/.test(text)))
  assert.ok((await page.locator('.compare-sites .site-row > span:first-child').allInnerTexts()).every(site => site === site.toLocaleLowerCase()))
  assert.doesNotMatch(await page.locator('.compare-page').innerText(), / · /)
  const backButtonStyle = await page.getByRole('link', { name: 'Back to board' }).evaluate(link => ({
    borderColor: getComputedStyle(link).borderTopColor,
    color: getComputedStyle(link).color,
  }))
  const headerButtonStyle = await page.locator('.swap-button').evaluate(button => ({
    borderColor: getComputedStyle(button).borderTopColor,
    color: getComputedStyle(button).color,
  }))
  assert.deepEqual(backButtonStyle, headerButtonStyle)
  await page.getByRole('button', { name: 'Swap sides' }).click()
  assert.equal(new URL(page.url()).searchParams.get('side'), 'defense')
  assert.equal(await page.locator('.compare-column').nth(0).locator('.compare-column-header').innerText(), 'Team A: Cloud9\nDefense')
  assert.equal(await page.locator('.compare-column').nth(1).locator('.compare-column-header').innerText(), 'Team B: Sentinels\nAttack')
  await page.getByRole('button', { name: 'Swap sides' }).click()
  assert.equal(new URL(page.url()).searchParams.get('side'), 'attack')
  await page.screenshot({ path: '../docs/screenshots/compare-cloud9-sentinels-lotus.png', fullPage: true })
  await page.emulateMedia({ media: 'print' })
  await page.locator('.compare-grid').evaluate(grid => grid.getBoundingClientRect().height)
  const comparePdf = await page.pdf({ format: 'A4', landscape: true, printBackground: true, preferCSSPageSize: true })
  assert.equal(Buffer.from(comparePdf).toString('latin1').match(/\/Type\s*\/Page\b/g)?.length ?? 0, 1, 'Expected one landscape compare page.')
  await page.emulateMedia({ media: 'screen' })
  await page.setViewportSize({ width: 375, height: 812 })
  const mobileColumns = await page.locator('.compare-column').evaluateAll(columns => columns.map(column => column.getBoundingClientRect().top))
  assert.equal(mobileColumns.length, 2)
  assert.ok(mobileColumns[1] > mobileColumns[0], 'Expected compare columns to stack at mobile width.')
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth) <= 375, 'Compare page should not overflow horizontally on mobile.')
  const oneSidedMap = await page.evaluate(async () => {
    const data = await fetch('/data/index.json').then(response => response.json())
    for (const teamA of data.teams) {
      for (const teamB of data.teams) {
        if (teamA.slug === teamB.slug) continue
        const map = teamA.maps.find(candidate => !teamB.maps.some(other => other.slug === candidate.slug))
        if (map) return { teamA: teamA.slug, teamB: teamB.slug, map: map.slug, missingTeamName: teamB.name }
      }
    }
    return null
  })
  if (oneSidedMap) {
    await page.goto(`${origin}/compare?a=${oneSidedMap.teamA}&b=${oneSidedMap.teamB}&map=${oneSidedMap.map}&side=attack`)
    const emptyState = page.locator('.compare-empty').first()
    await emptyState.waitFor()
    assert.match(await emptyState.innerText(), new RegExp(`No games on .* for ${oneSidedMap.missingTeamName} in this data\\. Pick another map\\.`))
  }
  assert.deepEqual(pageErrors, [])
  console.log('Browser checks passed: board and compare URL state, habits, side swaps, five map pins, round-type filters, visible habit detail, footprint-dot ink, Operator scopes, responsive layouts, and one-page landscape sheets.')
} finally {
  await browser.close()
}