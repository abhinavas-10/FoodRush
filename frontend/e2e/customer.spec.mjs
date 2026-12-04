import { test, expect } from '@playwright/test'
import { DatabaseSync } from 'node:sqlite'
import { randomUUID } from 'node:crypto'
import { fileURLToPath } from 'node:url'

const api = 'http://127.0.0.1:8001/api/v1'
test.beforeEach(async ({ context }) => {
  await context.route('**/api/v1/**', route =>
    route.request().url().startsWith(api + '/') ? route.continue() : route.abort())
})
test.beforeAll(async ({ request }) => {
  const db = new DatabaseSync(process.env.FOODRUSH_QA_DB || fileURLToPath(new URL('../../backend/foodrush-demo.sqlite3', import.meta.url)), { readOnly: true })
  try { expect(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get().purpose).toBe('disposable FoodRush demo') }
  finally { db.close() }
  expect((await request.get('http://127.0.0.1:8001/healthz/')).ok()).toBeTruthy()
})

test('customer can customize and place one demo order without a payment call', async ({ page, request, browser }, testInfo) => {
  test.setTimeout(120000)
  const name = `browser-qa-${Date.now()}`, password = `QA!${randomUUID()}`
  let paymentCalls = 0, orderPosts = 0
  page.on('request', req => {
    if (/razorpay\.com|\/payment\/|\/payments\/.+\/(simulate|verify)/.test(req.url())) paymentCalls++
    if (req.method() === 'POST' && req.url() === `${api}/orders/`) orderPosts++
  })
  await page.goto('/register')
  await page.getByLabel(/Choose a username/).fill(name)
  await page.getByLabel('Email address').fill(`${name}@foodrush.test`)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Show password' }).click()
  await expect(page.getByLabel('Password', { exact: true })).toHaveAttribute('type', 'text')
  await page.getByRole('button', { name: /Create my account/ }).click()
  await expect(page).toHaveURL('http://localhost:5174/')
  const menuResponse = await request.get(`${api}/restaurants/mango-tree-kitchen/`)
  expect(menuResponse.ok()).toBeTruthy()
  const restaurant = await menuResponse.json(), dish = restaurant.menu.find(x => x.name === 'Paneer tikka')
  expect(dish).toBeTruthy()
  await page.goto(`/restaurants/mango-tree-kitchen#dish-${dish.id}`)
  const card = page.locator(`#dish-${dish.id}`)
  await card.locator('summary').click()
  await card.getByRole('checkbox', { name: /Large/ }).check()
  await card.getByRole('button', { name: 'Add Paneer tikka to cart' }).click()
  await expect(card.getByRole('status')).toContainText('Added to your cart')
  await page.goto('/cart')
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Paneer tikka' })).toBeVisible()
  await page.getByRole('button', {name:'Add one Paneer tikka'}).click()
  await expect(page.locator('.bill')).toContainText('568.00')
  await page.getByRole('button', {name:'Remove one Paneer tikka'}).click()
  await expect(page.locator('.bill')).toContainText('284.00')
  await page.getByLabel('Coupon code').fill('NO-SUCH-COUPON')
  await page.getByRole('button',{name:'Apply',exact:true}).click()
  await expect(page.locator('.coupon-entry [role=status]')).toBeVisible()
  await page.getByLabel('Coupon code').fill('')
  for (const width of [375,390,768,1024,1440,1920]) {
    await page.setViewportSize({width,height:900})
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  }
  await page.getByLabel('Delivery address', { exact: true }).fill(`[BROWSER QA ${name}] Sample street, Bengaluru`)
  await expect(page.getByRole('radio', { name: /Online Payment/ })).toBeDisabled()
  await expect(page.getByText('Demo mode: No real payment will be collected.')).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('demo-checkout.png'), fullPage: true })
  const response = page.waitForResponse(r => r.url() === `${api}/orders/` && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Place Demo Order' }).dblclick()
  const placed = await response
  expect(placed.status()).toBe(201)
  const order = await placed.json()
  expect(Number(order.total)).toBe(Number(order.subtotal) + Number(order.delivery_fee) - Number(order.discount_amount))
  await expect(page).toHaveURL(new RegExp(`/orders/${order.id}$`))
  expect(orderPosts).toBe(1); expect(paymentCalls).toBe(0)
  await page.goto('/orders')
  await expect(page.locator(`a[href="/orders/${order.id}"]`).first()).toBeVisible()
  await page.goto('/account')
  await page.getByLabel(/Favorite cuisines/).fill('Indian')
  await page.getByRole('button',{name:'Save preferences'}).click()
  await page.getByLabel('Label', {exact:true}).fill('QA home')
  await page.getByLabel('Delivery address', {exact:true}).fill('75 Sample Street, Bengaluru')
  await page.getByRole('button',{name:'Save address'}).click()
  await expect(page.getByRole('button',{name:'Edit QA home'})).toBeVisible()
  await page.reload()
  await expect(page.getByLabel(/Favorite cuisines/)).toHaveValue('Indian')
  await page.goto('/favorites')
  await expect(page.getByRole('heading',{level:1})).toBeVisible()
  await page.goto('/payments/999999/result')
  await expect(page.getByRole('heading',{name:/online payment/i})).toBeVisible()
  await expect(page.getByRole('alert')).toBeVisible()
  await testInfo.attach('retained-demo-record', { body: JSON.stringify({ username: name, order: order.id }), contentType: 'application/json' })
  if (process.env.FOODRUSH_DEMO_PASSWORD) {
    const asOperator = async (role, action) => {
      const operator = await browser.newPage({baseURL:'http://localhost:5174'})
      try {
        await operator.route('**/api/v1/**', route => route.request().url().startsWith(api + '/') ? route.continue() : route.abort())
        await operator.goto('/login')
        await operator.getByLabel('Email address').fill(`${role}@foodrush.test`)
        await operator.getByLabel('Password', {exact:true}).fill(process.env.FOODRUSH_DEMO_PASSWORD)
        await operator.getByRole('button', {name:'Sign in'}).click()
        await expect(operator).toHaveURL(new RegExp('/' + role + '$'))
        await action(operator)
      } finally { await operator.close() }
    }
    await asOperator('owner', async owner => {
      await expect(owner.getByRole('heading', {name:/your restaurant/i})).toBeVisible()
      const picker = owner.getByLabel('Select restaurant')
      if (await picker.count()) await picker.selectOption({label:'Mango Tree Kitchen'})
      await owner.getByRole('button', {name:/^Orders/}).click()
      const row = owner.getByRole('row').filter({hasText:name})
      for (const label of ['Accept','Start prep','Ready for pickup']) await row.getByRole('button',{name:label,exact:true}).click()
      await expect(row).toContainText(/ready for pickup/i)
    })
    await asOperator('partner', async partner => {
      const delivery = partner.locator('.delivery-card').filter({hasText:'ORDER #' + order.id})
      for (const label of ['Accept delivery','Confirm pickup','Start delivery','Confirm delivery']) {
        await delivery.getByRole('button',{name:label}).click()
      }
      await expect(delivery).toHaveCount(0)
    })
    await page.goto('/orders/' + order.id)
    await expect(page.getByRole('heading', {name:'Delivered',exact:true})).toBeVisible()
    await page.getByRole('button',{name:'5 stars'}).click()
    await page.getByLabel('Your review').fill('Fresh and well packed.')
    await page.getByRole('button',{name:'Submit review'}).click()
    await expect(page.getByText('Thanks for sharing your review.')).toBeVisible()
  }
})

test('invalid credentials show an accessible error', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Email address').fill('missing-browser-qa@foodrush.test')
  await page.getByLabel('Password', { exact: true }).fill('Invalid!credentials')
  await page.getByRole('button', { name: /Sign in/ }).click()
  await expect(page.getByRole('alert')).toContainText(/Invalid email or password/)
})

for (const width of [375,390,768,1024,1440,1920]) test(`homepage does not overflow at ${width}px`, async ({ page }, testInfo) => {
  await page.setViewportSize({ width, height: 900 })
  await page.goto('/')
  await expect(page.getByRole('link', { name: 'FoodRush home' })).toBeVisible()
  await expect(page.getByRole('heading', {name: 'Dinner is served.'})).toBeVisible()
  await page.evaluate(() => document.fonts.ready)
  await page.locator('main img').first().evaluate(image => image.decode())
  if ([390,1440].includes(width)) await page.screenshot({path:testInfo.outputPath(`portfolio-${width}.png`), animations:'disabled'})
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy()
  await page.screenshot({ path: testInfo.outputPath(`homepage-${width}.png`), fullPage: true })
})
