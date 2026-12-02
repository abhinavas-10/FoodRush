// Loopback-only security regressions; no credentials or response bodies logged.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const root = path.resolve(__dirname, '..');
const db = new DatabaseSync(path.join(root, 'backend/foodrush-demo.sqlite3'), { readOnly: true });
assert.equal(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get()?.purpose, 'disposable FoodRush demo');
const results = [];
const api = 'http://127.0.0.1:8001/api/v1';
async function test(name, fn) {
  try { await fn(); results.push({ name, result: 'PASS' }); }
  catch (error) { results.push({ name, result: 'FAIL', error: error.message }); }
}
(async () => {
  const secret = process.env.FOODRUSH_DEMO_PASSWORD;
  assert.ok(secret, 'Set FOODRUSH_DEMO_PASSWORD for the local seeded accounts');
  const login = await (await fetch(`${api}/auth/login/`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: 'owner@foodrush.test', password: secret }) })).json();
  assert.ok(login.access, 'owner login');
  const request = (route, data, method = 'POST', authenticated = true) => fetch(api + route, { method, headers: { 'Content-Type': 'application/json', ...(authenticated ? { Authorization: `Bearer ${login.access}` } : {}) }, body: JSON.stringify(data), signal: AbortSignal.timeout(10000) });
  const review = db.prepare('SELECT id FROM reviews_review WHERE is_published=1 LIMIT 1').get();
  await test('anonymous review reply requires authentication', async () => assert.equal((await request(`/reviews/${review.id}/reply/`, { body: '[QA] unauthorized' }, 'POST', false)).status, 401));
  const category = db.prepare('SELECT c.id FROM menu_menucategory c JOIN restaurants_restaurant r ON c.restaurant_id=r.id WHERE r.owner_id=? LIMIT 1').get(login.user.id);
  const item = db.prepare('SELECT id FROM menu_menuitem WHERE category_id=? LIMIT 1').get(category.id);
  for (const price of ['NaN', 'Infinity', '-Infinity', '1000000', '1.001']) {
    await test(`invalid menu creation price rejected: ${price}`, async () => assert.equal((await request('/owner/menu-items/', { category_id: category.id, name: '[QA invalid price]', price })).status, 400));
    await test(`invalid menu edit price rejected: ${price}`, async () => assert.equal((await request(`/owner/menu-items/${item.id}/`, { price }, 'PATCH')).status, 400));
    await test(`invalid menu discount rejected: ${price}`, async () => assert.equal((await request(`/owner/menu-items/${item.id}/`, { discount_price: price }, 'PATCH')).status, 400));
  }
  const restaurant = db.prepare('SELECT id FROM restaurants_restaurant WHERE owner_id=? LIMIT 1').get(login.user.id);
  await test('invalid profile field returns 400', async () => assert.equal((await request(`/owner/restaurants/${restaurant.id}/`, { delivery_fee: 'not-a-number' }, 'PATCH')).status, 400));
  await test('unsafe image path rejected', async () => assert.equal((await request(`/owner/restaurants/${restaurant.id}/`, { image_url: '/images/../secret.jpg' }, 'PATCH')).status, 400));
  for (const origin of ['http://localhost:5174', 'https://untrusted.example']) await test(`CORS ${origin}`, async () => {
    const r = await fetch(`${api}/restaurants/`, { headers: { Origin: origin } });
    assert.equal(r.headers.get('access-control-allow-origin'), origin.includes('localhost') ? origin : null);
  });
  await test('postponed payment webhook fails closed', async () => assert.equal((await request('/payments/webhook/', { event: 'payment.captured' }, 'POST', false)).status, 403));
})().catch(error => results.push({ name: 'runner', result: 'FAIL', error: error.message })).finally(() => {
  db.close();
  const report = { generated_at: new Date().toISOString(), passed: results.filter(x => x.result === 'PASS').length, failed: results.filter(x => x.result === 'FAIL').length, results };
  fs.mkdirSync(path.join(root, 'docs/qa'), { recursive: true });
  fs.writeFileSync(path.join(root, `docs/qa/security-${Date.now()}.json`), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  if (report.failed) process.exitCode = 1;
});
