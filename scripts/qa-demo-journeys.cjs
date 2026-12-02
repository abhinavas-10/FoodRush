// Live HTTP integration tests. Only the fixed, marked local demo is supported.
// Creates labelled QA records; never resets the database or deletes existing data.
const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const { randomUUID } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const base = 'http://127.0.0.1:8001/api/v1';
const db = new DatabaseSync(path.join(root, 'backend/foodrush-demo.sqlite3'), { readOnly: true });
assert.equal(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get()?.purpose, 'disposable FoodRush demo');
const run = `qa-${Date.now()}`;
const results = [];
const records = { run };
const password = `QA!${randomUUID()}`;
const tokens = {};
function check(name, condition) { assert.ok(condition, name); results.push({ name, result: 'PASS' }); }
async function req(actor, method, route, expected, data) {
  const response = await fetch(base + route, { method, redirect: 'error', signal: AbortSignal.timeout(30000),
    headers: { 'Content-Type': 'application/json', ...(tokens[actor] ? { Authorization: `Bearer ${tokens[actor]}` } : {}) },
    ...(data === undefined ? {} : { body: JSON.stringify(data) }) });
  const text = await response.text();
  let body; try { body = JSON.parse(text); } catch { body = text.slice(0, 100); }
  const name = `${actor || 'anonymous'} ${method} ${route}`;
  if (![expected].flat().includes(response.status)) {
    results.push({ name, result: 'FAIL', expected, actual: response.status });
    throw Error(`${name}: expected ${expected}, received ${response.status}`);
  }
  results.push({ name, result: 'PASS', status: response.status });
  return body;
}
async function scenario(name, fn) {
  try { await fn(); } catch (error) { results.push({ name, result: 'FAIL', error: error.message }); console.error(name, error.message); }
}
const cents = value => Math.round(Number(value) * 100);
let customer, stranger, owner, partner, admin, restaurant, dish, options, order;
async function login(actor, email, secret) {
  const body = await req('', 'POST', '/auth/login/', 200, { email, password: secret });
  tokens[actor] = body.access;
  return body;
}
(async () => {
  await scenario('customer ordering', async () => {
    const discovery = await req('', 'GET', '/restaurants/', 200);
    const local = db.prepare("SELECT id,slug FROM restaurants_restaurant WHERE address LIKE '[DEMO]%'").all();
    check('API catalog matches marked demo database', discovery.results.length === 10 && discovery.results.every(r => local.some(x => x.id === r.id && x.slug === r.slug)));
    for (const actor of ['customer', 'stranger']) {
      const email = `${run}-${actor}@foodrush.test`;
      const registered = await req('', 'POST', '/auth/register/', 201, { username: `${run}-${actor}`, email, password, role: 'admin', is_staff: true });
      check('public registration cannot elevate role', registered.user.role === 'customer');
      check('API registration is stored in exact demo database', db.prepare('SELECT id FROM accounts_user WHERE email=?').get(email)?.id === registered.user.id);
      const session = await login(actor, email, password);
      if (actor === 'customer') customer = session; else stranger = session;
    }
    records.customer = customer.user.id;
    await req('', 'POST', '/auth/login/', 401, { email: customer.user.email, password: 'wrong-password' });
    await req('', 'GET', '/cart/', 401);
    const refresh = await req('', 'POST', '/auth/token/refresh/', 200, { refresh: customer.refresh });
    tokens.customer = refresh.access;
    customer.refresh = refresh.refresh || customer.refresh;
    await req('customer', 'GET', '/auth/me/', 200);
    const filtered = await req('customer', 'GET', '/restaurants/?cuisine=Kerala', 200);
    check('cuisine filter', filtered.results.every(r => r.cuisine === 'Kerala') && filtered.count > 0);
    const searched = await req('customer', 'GET', '/search/?q=Paneer%20tikka', 200);
    check('dish search', searched.items.some(x => x.name === 'Paneer tikka'));
    restaurant = await req('customer', 'GET', '/restaurants/mango-tree-kitchen/', 200);
    dish = restaurant.menu.find(x => x.name === 'Paneer tikka');
    options = dish.option_groups.flatMap(g => g.required ? [g.options.find(x => x.name === 'Large') || g.options[0]] : []);
    await req('customer', 'POST', '/cart/items/', 400, { item_id: dish.id, quantity: 1 });
    const cart = await req('customer', 'POST', '/cart/items/', 201, { item_id: dish.id, quantity: 1, selected_options: options.map(x => x.id), unit_price: '0.01' });
    const unit = cents(dish.effective_price) + options.reduce((s, x) => s + cents(x.price_delta), 0);
    check('server ignores client price and prices customization', cents(cart.lines[0].unit_price) === unit);
    records.cart_line = cart.lines[0].id;
    await req('stranger', 'PATCH', `/cart/items/${records.cart_line}/`, 404, { quantity: 9 });
    await req('customer', 'PATCH', `/cart/items/${records.cart_line}/`, 400, { quantity: 0 });
    const updated = await req('customer', 'PATCH', `/cart/items/${records.cart_line}/`, 200, { quantity: 2 });
    check('cart subtotal', cents(updated.subtotal) === unit * 2);
    const again = await login('customer', customer.user.email, password);
    customer.refresh = again.refresh;
    check('cart persists across login', (await req('customer', 'GET', '/cart/', 200)).lines[0].quantity === 2);
    const address = await req('customer', 'POST', '/customer/addresses/', 201, { label: 'QA home', address: `[QA ${run}] 75 Sample Street, Bengaluru`, is_default: true });
    check('address ownership', !(await req('stranger', 'GET', '/customer/addresses/', 200)).some(x => x.id === address.id));
    await req('customer', 'POST', '/orders/', 400, { delivery_address: 'x' });
    order = await req('customer', 'POST', '/orders/', 201, { delivery_address: address.address, payment_method: 'cash_on_delivery', total: '0.01' });
    records.order = order.id;
    check('checkout total is calculated by server', cents(order.total) === unit * 2 + cents(restaurant.delivery_fee));
    check('checkout clears cart', (await req('customer', 'GET', '/cart/', 200)).lines.length === 0);
    await req('stranger', 'GET', `/orders/${order.id}/`, 404);
    check('order history', (await req('customer', 'GET', '/orders/', 200)).some(x => x.id === order.id));
    check('initial tracking status', (await req('customer', 'GET', `/orders/${order.id}/`, 200)).status === 'placed');
    await req('customer', 'POST', '/reviews/', 404, { order_id: order.id, rating: 5, body: '[QA] premature review' });
  });
  await scenario('online payments postponed', async () => {
    assert.ok(order, 'customer order prerequisite');
    await req('customer', 'POST', '/orders/', 400, { delivery_address: '[QA] Sample Street, Bengaluru', payment_method: 'online' });
    for (const route of [`/orders/${order.id}/payment/`, '/payments/verify/', '/payments/1/simulate/', '/payments/1/failed/', '/payments/webhook/']) {
      await req('customer', 'POST', route, 403, {});
    }
    check('demo order does not create payment transactions', db.prepare('SELECT count(*) n FROM payments_paymenttransaction WHERE order_id=?').get(order.id).n === 0);
  });
  await scenario('role authentication and restrictions', async () => {
    const seed = process.env.FOODRUSH_DEMO_PASSWORD;
    assert.ok(seed, 'Set FOODRUSH_DEMO_PASSWORD for the local seeded accounts');
    owner = await login('owner', 'owner@foodrush.test', seed);
    partner = await login('partner', 'partner@foodrush.test', seed);
    admin = await login('admin', 'admin@foodrush.test', seed);
    for (const actor of ['customer', 'owner', 'partner']) await req(actor, 'GET', '/admin-dashboard/summary/', 403);
    await req('customer', 'GET', '/owner/orders/', 403);
    await req('customer', 'GET', '/partner/assignments/', 403);
    await req('owner', 'GET', '/cart/', 403);
    await req('partner', 'GET', `/orders/${order.id}/`, 403);
  });
  await scenario('owner operations', async () => {
    assert.ok(owner && order, 'owner/customer prerequisites');
    const places = await req('owner', 'GET', '/owner/restaurants/', 200);
    const other = db.prepare('SELECT id FROM restaurants_restaurant WHERE owner_id != ? OR owner_id IS NULL').get(owner.user.id);
    if (other) await req('owner', 'PATCH', `/owner/restaurants/${other.id}/`, 404, { is_open: true });
    await req('owner', 'PATCH', `/owner/restaurants/${restaurant.id}/`, 200, { is_open: restaurant.is_open });
    check('owner restaurant scope', places.some(x => x.id === restaurant.id));
    const categories = await req('owner', 'GET', `/owner/restaurants/${restaurant.id}/categories/`, 200);
    const item = await req('owner', 'POST', '/owner/menu-items/', 201, { category_id: categories[0].id, name: `[QA] ${run} lunch`, price: '150.00', is_available: false });
    records.menu_item = item.id;
    await req('owner', 'PATCH', `/owner/menu-items/${item.id}/`, 200, { price: '155.00', is_available: true });
    await req('owner', 'PATCH', `/owner/menu-items/${item.id}/`, 200, { is_available: false });
    check('owner receives order', (await req('owner', 'GET', '/owner/orders/', 200)).some(x => x.id === order.id));
    await req('owner', 'POST', `/owner/orders/${order.id}/transition/`, 400, { action: 'ready' });
    for (const [action, state] of [['accept', 'accepted'], ['prepare', 'preparing'], ['ready', 'ready_for_pickup']]) {
      check(`owner transition ${action}`, (await req('owner', 'POST', `/owner/orders/${order.id}/transition/`, 200, { action })).status === state);
    }
    await req('owner', 'GET', '/owner/summary/', 200);
    const analytics = await req('owner', 'GET', '/owner/analytics/', 200);
    const ownerSales = db.prepare("SELECT o.subtotal,o.discount_amount FROM orders_order o JOIN restaurants_restaurant r ON r.id=o.restaurant_id WHERE r.owner_id=? AND o.status='delivered' AND o.payment_status IN ('paid','pay_on_delivery')").all(owner.user.id);
    check('owner analytics match database financial rows', cents(analytics.revenue) === ownerSales.reduce((sum, row) => sum + cents(row.subtotal) - cents(row.discount_amount), 0));
  });
  await scenario('partner delivery and verified review', async () => {
    assert.ok(partner && order, 'partner/order prerequisites');
    const jobs = await req('partner', 'GET', '/partner/assignments/', 200);
    const assignment = jobs.assignments.find(x => x.order_id === order.id);
    assert.ok(assignment, 'QA order assigned to demo partner; existing busy deliveries are not overwritten');
    records.assignment = assignment.id;
    await req('customer', 'POST', `/partner/assignments/${assignment.id}/action/`, 403, { action: 'accept' });
    await req('partner', 'POST', `/partner/assignments/${assignment.id}/action/`, 400, { action: 'delivered' });
    for (const [action, state] of [['accept', 'ready_for_pickup'], ['pickup', 'picked_up'], ['out_for_delivery', 'out_for_delivery'], ['delivered', 'delivered']]) {
      check(`delivery transition ${action}`, (await req('partner', 'POST', `/partner/assignments/${assignment.id}/action/`, 200, { action })).order_status === state);
    }
    const tracked = await req('customer', 'GET', `/orders/${order.id}/`, 200);
    check('customer sees complete status history', tracked.status === 'delivered' && tracked.status_history.length === 7);
    const completed = await req('partner', 'GET', '/partner/assignments/', 200);
    check('completed delivery retained with server earnings', completed.assignments.some(x => x.id === assignment.id && x.status === 'delivered' && cents(x.earnings) > 0));
    const review = await req('customer', 'POST', '/reviews/', 201, { order_id: order.id, rating: 5, body: `[QA ${run}] simulated delivery review` });
    records.review = review.id;
    await req('customer', 'POST', '/reviews/', 400, { order_id: order.id, rating: 5 });
    await req('stranger', 'POST', '/reviews/', 404, { order_id: order.id, rating: 5 });
    await req('owner', 'POST', `/reviews/${review.id}/reply/`, 200, { body: '[QA] Thank you for testing.' });
    await req('customer', 'GET', `/reviews/?restaurant=${restaurant.id}`, 200);
  });
  await scenario('administrator and notifications', async () => {
    assert.ok(admin && customer, 'admin/customer prerequisites');
    await req('admin', 'GET', '/admin-dashboard/users/?search=' + run, 200);
    await req('admin', 'PATCH', `/admin-dashboard/users/${customer.user.id}/`, 200, { is_active: true });
    await req('admin', 'GET', '/admin-dashboard/restaurants/', 200);
    await req('admin', 'PATCH', `/admin-dashboard/restaurants/${restaurant.id}/`, 200, { is_published: true });
    await req('admin', 'GET', '/admin-dashboard/orders/', 200);
    const summary = await req('admin', 'GET', '/admin-dashboard/summary/', 200);
    check('admin order counts match database', summary.orders === db.prepare('SELECT count(*) n FROM orders_order').get().n);
    const financial = db.prepare("SELECT subtotal,discount_amount FROM orders_order WHERE status='delivered' AND payment_status IN ('paid','pay_on_delivery')").all();
    check('admin financial totals match eligible database rows', cents(summary.gross_merchandise_value) === financial.reduce((sum, row) => sum + cents(row.subtotal) - cents(row.discount_amount), 0));
    const notifications = await req('customer', 'GET', '/notifications/', 200);
    check('customer receives persisted order notifications', notifications.results.some(x => x.link === `/orders/${order.id}`));
    await req('stranger', 'PATCH', `/notifications/${notifications.results[0].id}/`, 404, { is_read: true });
    await req('stranger', 'POST', '/auth/logout/', 403, { refresh: customer.refresh });
    await req('customer', 'POST', '/auth/logout/', 205, { refresh: customer.refresh });
    await req('', 'POST', '/auth/token/refresh/', 401, { refresh: customer.refresh });
    // Change only this run's newly-created QA account to test cross-object roles.
    await req('admin', 'PATCH', `/admin-dashboard/users/${stranger.user.id}/`, 200, { role: 'restaurant_owner' });
    await req('stranger', 'PATCH', `/owner/restaurants/${restaurant.id}/`, 404, { is_open: true });
    await req('stranger', 'PATCH', `/owner/menu-items/${dish.id}/`, 404, { price: '1.00' });
    await req('admin', 'PATCH', `/admin-dashboard/users/${stranger.user.id}/`, 200, { role: 'delivery_partner', is_approved: true });
    await req('stranger', 'POST', `/partner/assignments/${records.assignment}/action/`, 404, { action: 'accept' });
    check('unassigned partner has no private deliveries', (await req('stranger', 'GET', '/partner/assignments/', 200)).assignments.length === 0);
    await req('admin', 'PATCH', `/admin-dashboard/users/${stranger.user.id}/`, 200, { role: 'customer', is_approved: false });
  });
})().catch(error => results.push({ name: 'runner', result: 'FAIL', error: error.message })).finally(() => {
  db.close();
  const report = { run, generated_at: new Date().toISOString(), transport: 'HTTP API, not browser UI', records,
    passed: results.filter(x => x.result === 'PASS').length, failed: results.filter(x => x.result === 'FAIL').length, results };
  fs.mkdirSync(path.join(root, 'docs/qa'), { recursive: true });
  fs.writeFileSync(path.join(root, `docs/qa/${run}.json`), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ run, passed: report.passed, failed: report.failed, records }, null, 2));
  if (report.failed) process.exitCode = 1;
});
