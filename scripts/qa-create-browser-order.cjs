// Creates one scoped local demo order for rendered owner/partner dashboard QA.
const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const db = new DatabaseSync(path.resolve(__dirname, '../backend/foodrush-demo.sqlite3'), { readOnly: true });
assert.equal(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get()?.purpose, 'disposable FoodRush demo');
const email = process.env.QA_CUSTOMER_EMAIL;
const password = process.env.QA_CUSTOMER_PASSWORD;
assert.ok(email?.startsWith('qa-browser-') && password);
const base = 'http://127.0.0.1:8001/api/v1';
async function req(token, method, route, body, expected = 200) {
  const response = await fetch(base + route, { method, headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, ...(body ? { body: JSON.stringify(body) } : {}) });
  const data = await response.json();
  assert.equal(response.status, expected, `${method} ${route}: ${JSON.stringify(data).slice(0, 300)}`);
  return data;
}
(async () => {
  const token = (await req(null, 'POST', '/auth/login/', { email, password })).access;
  const cart = await req(token, 'GET', '/cart/');
  assert.equal(cart.lines.length, 0, 'QA cart must be empty before creating a new order');
  const restaurant = await req(token, 'GET', '/restaurants/mango-tree-kitchen/');
  const dish = restaurant.menu.find(x => x.name === 'Paneer tikka');
  assert.ok(dish);
  const selected_options = dish.option_groups.filter(x => x.required).map(x => (x.options.find(o => o.name === 'Large') || x.options[0]).id);
  await req(token, 'POST', '/cart/items/', { item_id: dish.id, quantity: 1, selected_options }, 201);
  const order = await req(token, 'POST', '/orders/', { delivery_address: `[QA browser ${email}] 75 Sample Street, Bengaluru`, payment_method: 'cash_on_delivery' }, 201);
  assert.equal(order.status, 'placed');
  assert.equal(db.prepare('SELECT count(*) n FROM payments_paymenttransaction WHERE order_id=?').get(order.id).n, 0);
  console.log(JSON.stringify({ qaOrderId: order.id, status: order.status, total: order.total, paymentTransactions: 0 }));
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => db.close());
