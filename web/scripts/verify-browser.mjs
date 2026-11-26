import assert from 'node:assert/strict'
import { chromium } from '@playwright/test'

const origin = 'http://127.0.0.1:5173'
const browser = await chromium.launch({ headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const pageErrors = []
page.on('pageerror', error => pageErrors.push(error.message))

try {
  await page.goto(`${origin}/`)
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
  assert.equal(new URL(page.url()).searchParams.get('team'), 'cloud9')
  assert.equal(await page.locator('canvas[role="img"]').count(), 1)

  await page.locator('.habit-row').first().click()
  await page.getByRole('heading', { name: 'Omen · Dark Cover' }).waitFor()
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
  assert.match(await page.locator('.operator-list').innerText(), /1 of 2 Op kills/)

  await page.goto(`${origin}/?team=cloud9&map=abyss&side=attack&view=utility`)
  await page.getByText('No games on Abyss for Cloud9 in this data. Pick another map.', { exact: true }).waitFor()

  await page.goto(`${origin}/?team=cloud9&map=lotus&side=attack&view=utility`)
  await page.getByRole('heading', { name: 'Utility habits' }).waitFor()
  await page.setViewportSize({ width: 375, height: 900 })
  const mobileWidth = await page.evaluate(() => document.documentElement.scrollWidth)
  assert.ok(mobileWidth <= 375, `Mobile page overflows to ${mobileWidth}px.`)

  await page.setViewportSize({ width: 1440, height: 1100 })
  await page.goto(`${origin}/sheet?team=cloud9&map=lotus`)
  await page.locator('.print-sheet').waitFor()
  await page.emulateMedia({ media: 'print' })
  const pdf = await page.pdf({ format: 'A4', landscape: true, printBackground: true, preferCSSPageSize: true })
  const pages = Buffer.from(pdf).toString('latin1').match(/\/Type\s*\/Page\b/g)?.length ?? 0
  assert.equal(pages, 1, `Expected one printed sheet page, got ${pages}.`)
  assert.deepEqual(pageErrors, [])
  console.log('Browser checks passed: URL selections, habit detail/Escape, arrow navigation, Operator data, 375px layout, one-page print sheet.')
} finally {
  await browser.close()
}