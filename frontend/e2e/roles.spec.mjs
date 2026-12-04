import { test, expect } from '@playwright/test'

const roles = [
  ['owner', '/owner', /your restaurant/i],
  ['partner', '/partner', /your next good turn/i],
  ['admin', '/admin-dashboard', /platform overview/i],
]

for (const [role, route, heading] of roles) test(`${role} login, dashboard, reload and logout`, async ({ page }) => {
  const password = process.env.FOODRUSH_DEMO_PASSWORD
  test.skip(!password, 'Requires private local seed credentials')
  const errors = []
  page.on('pageerror', error => errors.push(error.name))
  await page.route('**/api/v1/**', route => {
    if (new URL(route.request().url()).origin === 'http://127.0.0.1:8001') return route.continue()
    return route.abort()
  })
  await page.goto('/login')
  await page.getByLabel('Email address').fill(`${role}@foodrush.test`)
  await page.getByLabel('Password', {exact:true}).fill(password)
  await page.getByRole('button', {name:'Sign in'}).click()
  await expect(page).toHaveURL(new URL(route, 'http://localhost:5174').href)
  await page.reload()
  await expect(page.getByRole('heading', {name:heading})).toBeVisible()
  for (const width of [375,390,768,1024,1440,1920]) {
    await page.setViewportSize({width,height:900})
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  }
  if (role === 'owner') {
    const toggle = page.getByLabel('Toggle restaurant open status')
    await toggle.click()
    await expect(toggle).toContainText('Closed')
    await toggle.click()
    await expect(toggle).toContainText('Open')
    await page.getByRole('button',{name:'Analytics',exact:true}).click()
    const download = page.waitForEvent('download')
    await page.getByRole('button',{name:/Export CSV/}).click()
    expect((await download).suggestedFilename()).toMatch(/\.csv$/)
  }
  if (role === 'admin') {
    await page.goto('/admin-dashboard?tab=restaurants')
    const row = page.getByRole('row').filter({hasText:'Mango Tree Kitchen'})
    for (const [action, next] of [['Unpublish','Approve'],['Approve','Unpublish'],['Suspend','Restore'],['Restore','Suspend']]) {
      if (action === 'Suspend' || action === 'Restore') page.once('dialog', dialog => dialog.accept())
      await row.getByRole('button',{name:action,exact:true}).click()
      await expect(row.getByRole('button',{name:next,exact:true})).toBeVisible()
    }
    await page.goto('/admin-dashboard?tab=orders')
    await expect(page.getByRole('row').filter({hasText:'browser-qa-'}).first()).toContainText(/delivered/i)
  }
  await page.getByRole('button', {name:'Sign out'}).click()
  await expect(page.getByRole('heading', {name:/welcome back/i})).toBeVisible()
  expect(errors).toEqual([])
})
