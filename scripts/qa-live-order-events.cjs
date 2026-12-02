// Runs only against the marked local demo DB and a caller-supplied QA customer.
// Advances one existing QA order through owner and partner actions while checking
// real customer WebSocket payloads. It never deletes or reseeds data.
const assert = require('node:assert/strict');
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const net = require('node:net');
const crypto = require('node:crypto');
const dbPath = path.resolve(__dirname, '../backend/foodrush-demo.sqlite3');
const db = new DatabaseSync(dbPath, { readOnly: true });
const orderId = Number(process.env.QA_ORDER_ID);
const email = process.env.QA_CUSTOMER_EMAIL;
const password = process.env.QA_CUSTOMER_PASSWORD;
assert.equal(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get()?.purpose, 'disposable FoodRush demo');
assert.ok(Number.isInteger(orderId) && orderId > 0 && email?.startsWith('qa-browser-') && password, 'QA order and customer credentials are required');
const row = db.prepare('SELECT o.id,o.status,u.email,o.payment_method FROM orders_order o JOIN accounts_user u ON u.id=o.customer_id WHERE o.id=?').get(orderId);
assert.equal(row?.email, email);
assert.equal(row.status, 'placed');
assert.equal(row.payment_method, 'cash_on_delivery');
const base = 'http://127.0.0.1:8001/api/v1';
const seed = process.env.FOODRUSH_DEMO_PASSWORD;
assert.ok(seed, 'Set FOODRUSH_DEMO_PASSWORD for the local seeded accounts');
let passed = 0;
const check = (condition, description) => { assert.ok(condition, description); passed++; console.log('PASS', description); };
async function request(token, method, route, body, expected = 200) {
  const response = await fetch(base + route, { method, signal: AbortSignal.timeout(15000), headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) }, ...(body === undefined ? {} : { body: JSON.stringify(body) }) });
  const data = await response.json();
  assert.equal(response.status, expected, `${method} ${route}: ${JSON.stringify(data).slice(0, 400)}`);
  return data;
}
async function login(address, secret) { return (await request(null, 'POST', '/auth/login/', { email: address, password: secret })).access; }
function customerSocket(token) {
  // Use a tiny RFC 6455 text client so the ASGI origin check sees the same
  // permitted origin as the running browser. Node's global WebSocket omits it.
  const wire = net.connect(8001, '127.0.0.1');
  const messages = [];
  const listeners = new Set();
  let buffer = Buffer.alloc(0);
  let upgraded = false;
  function receive(message) {
    messages.push(message);
    for (const listener of listeners) listener();
  }
  wire.on('connect', () => wire.write('GET /ws/orders/ HTTP/1.1\r\nHost: 127.0.0.1:8001\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ' + crypto.randomBytes(16).toString('base64') + '\r\nSec-WebSocket-Version: 13\r\nOrigin: http://127.0.0.1:5174\r\n\r\n'));
  wire.on('error', error => receive({ type: 'socket.error', detail: error.message }));
  wire.on('close', () => receive({ type: 'socket.close' }));
  wire.on('data', chunk => {
    buffer = Buffer.concat([buffer, chunk]);
    if (!upgraded) {
      const end = buffer.indexOf('\r\n\r\n');
      if (end < 0) return;
      const header = buffer.subarray(0, end).toString();
      assert.match(header, /^HTTP\/1\.1 101 /);
      upgraded = true;
      buffer = buffer.subarray(end + 4);
    }
    while (buffer.length >= 2) {
      const opcode = buffer[0] & 15;
      let length = buffer[1] & 127;
      let offset = 2;
      if (length === 126) { if (buffer.length < 4) return; length = buffer.readUInt16BE(2); offset = 4; }
      if (buffer.length < offset + length) return;
      const payload = buffer.subarray(offset, offset + length);
      buffer = buffer.subarray(offset + length);
      if (opcode === 1) receive(JSON.parse(payload.toString()));
      if (opcode === 8) { wire.end(); return; }
    }
  });
  const socket = { send(value) {
    const payload = Buffer.from(value);
    const mask = crypto.randomBytes(4);
    const header = Buffer.alloc(payload.length < 126 ? 2 : 4);
    header[0] = 0x81;
    header[1] = 0x80 | (payload.length < 126 ? payload.length : 126);
    if (payload.length >= 126) header.writeUInt16BE(payload.length, 2);
    for (let i = 0; i < payload.length; i++) payload[i] ^= mask[i % 4];
    wire.write(Buffer.concat([header, mask, payload]));
  }, close() { wire.end(); } };
  const wait = (predicate, label) => new Promise((resolve, reject) => {
    const found = messages.find(predicate);
    if (found) return resolve(found);
    const timer = setTimeout(() => { listeners.delete(probe); reject(Error(`Timed out waiting for ${label}; received ${JSON.stringify(messages)}`)); }, 7000);
    function probe() { const value = messages.find(predicate); if (value) { clearTimeout(timer); listeners.delete(probe); resolve(value); } }
    listeners.add(probe);
  });
  return { socket, messages, wait, token };
}
(async () => {
  const customer = await login(email, password);
  const owner = await login('owner@foodrush.test', seed);
  const partner = await login('partner@foodrush.test', seed);
  const admin = await login('admin@foodrush.test', seed);
  const client = customerSocket(customer);
  try {
    await client.wait(m => m.type === 'connection.ready', 'WebSocket ready');
    client.socket.send(JSON.stringify({ type: 'authenticate', token: customer }));
    await client.wait(m => m.type === 'connection.authenticated', 'WebSocket auth');
    client.socket.send(JSON.stringify({ type: 'subscribe.order', order_id: orderId }));
    await client.wait(m => m.type === 'subscription.confirmed' && m.order_id === orderId, 'order subscription');
    check((await request(owner, 'GET', '/owner/orders/')).some(x => x.id === orderId), 'owner sees QA order');
    check((await request(customer, 'GET', '/owner/orders/', undefined, 403)).detail != null, 'customer denied owner orders');
    for (const [action, status] of [['accept', 'accepted'], ['prepare', 'preparing'], ['ready', 'ready_for_pickup']]) {
      const result = await request(owner, 'POST', `/owner/orders/${orderId}/transition/`, { action });
      check(result.status === status, `owner action ${action}`);
      const event = await client.wait(m => m.type === 'order.update' && m.order_id === orderId && m.status === status, `WebSocket ${status}`);
      check(event.event === 'status', `customer received ${status} event`);
    }
    const assignments = await request(partner, 'GET', '/partner/assignments/');
    const assignment = assignments.assignments.find(x => x.order_id === orderId);
    check(!!assignment, 'partner assigned QA order');
    for (const [action, status] of [['accept', 'ready_for_pickup'], ['pickup', 'picked_up'], ['out_for_delivery', 'out_for_delivery'], ['delivered', 'delivered']]) {
      const result = await request(partner, 'POST', `/partner/assignments/${assignment.id}/action/`, { action });
      check(result.order_status === status, `partner action ${action}`);
      const eventType = action === 'accept' ? 'assignment' : 'status';
      const event = await client.wait(m => m.type === 'order.update' && m.order_id === orderId && m.status === status && m.event === eventType, `WebSocket ${action}`);
      check(event.event === eventType, `customer received ${action} event`);
    }
    const tracked = await request(customer, 'GET', `/orders/${orderId}/`);
    check(tracked.status === 'delivered' && tracked.status_history.length === 7, 'customer tracking has complete history');
    check((await request(customer, 'GET', '/orders/')).some(x => x.id === orderId), 'customer order history contains QA order');
    check((await request(admin, 'GET', '/admin-dashboard/orders/')).results.some(x => x.id === orderId), 'admin sees QA order');
    check((await request(customer, 'GET', '/admin-dashboard/summary/', undefined, 403)).detail != null, 'customer denied admin summary');
    check(db.prepare('SELECT count(*) n FROM payments_paymenttransaction WHERE order_id=?').get(orderId).n === 0, 'demo checkout created no payment transaction');
    console.log(JSON.stringify({ orderId, assignmentId: assignment.id, checksPassed: passed, websocketStatusEvents: client.messages.filter(x => x.type === 'order.update').map(x => `${x.event}:${x.status}`) }, null, 2));
  } finally { client.socket.close(); db.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
