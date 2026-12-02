const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const { stripTypeScriptTypes } = require('node:module');
const source = stripTypeScriptTypes(fs.readFileSync('frontend/src/lib/realtime.ts', 'utf8'))
  .replace(/^import .* from 'react'$/m, "const {useEffect,useRef,useState} = require('react')")
  .replace(/^import .* from '.\/api'$/m, "const {API,refreshAccessToken} = require('./api')")
  .replace(/export function /g, 'function ') + '\nexports.registerRealtime = registerRealtime;';
function harness(options = {}) {
  const timers = new Map(), sockets = [], events = {}, messages = [];
  let timerId = 0, token = 'test-token', refreshes = 0;
  class Socket {
    static OPEN = 1;
    constructor() { this.readyState = 0; this.sent = []; sockets.push(this); }
    send(raw) { this.sent.push(JSON.parse(raw)); }
    close() { this.readyState = 3; this.onclose?.({ code: 1000 }); }
    open() { this.readyState = 1; this.onopen?.(); }
    receive(message) { this.onmessage?.({ data: JSON.stringify(message) }); }
    fail(code = 1006) { this.readyState = 3; this.onclose?.({ code }); }
  }
  const exports = {};
  vm.runInNewContext(source, { exports, URL, Set, Map, WebSocket: Socket,
    window: { location: { href: 'http://localhost:5174/' }, addEventListener: (name, fn) => { events[name] = fn; } },
    sessionStorage: { getItem: () => token },
    setTimeout: (fn, delay) => { timers.set(++timerId, { fn, delay }); return timerId; }, clearTimeout: id => timers.delete(id),
    require: name => name === 'react' ? {} : { API: 'http://127.0.0.1:8001/api/v1', refreshAccessToken: async () => { refreshes++; return options.refresh ? options.refresh() : token; } },
  });
  return { sockets, timers, messages, register: (id = 1) => exports.registerRealtime({ orderId: id, notifications: true, callback: x => messages.push(x) }),
    tick: () => { const entries = [...timers]; timers.clear(); entries.forEach(([, t]) => t.fn()); },
    authenticate: s => { s.open(); s.receive({ type: 'connection.authenticated' }); },
    logout: () => { token = null; events['foodrush-auth'](); }, refreshes: () => refreshes };
}
test('StrictMode replay reuses connection and deduplicates topics', () => {
  const h = harness(), clean = h.register(); clean(); h.register(); h.register();
  assert.equal(h.sockets.length, 1); h.authenticate(h.sockets[0]);
  assert.equal(h.sockets[0].sent.filter(x => x.type === 'subscribe.order').length, 1);
  assert.equal(h.sockets[0].sent.filter(x => x.type === 'subscribe.notifications').length, 1);
});
test('stale close callback cannot clear a replacement', () => {
  const h = harness(), clean = h.register(); const oldClose = h.sockets[0].onclose;
  clean(); h.tick(); h.register(); oldClose({ code: 1006 }); h.register(2);
  assert.equal(h.sockets.length, 2); assert.equal(h.timers.size, 0);
});
test('failed handshakes back off; a new subscriber does not bypass timer', () => {
  const h = harness(); h.register(); h.sockets[0].open(); h.sockets[0].fail();
  assert.equal([...h.timers.values()][0].delay, 800); h.register(2); assert.equal(h.sockets.length, 1);
  h.tick(); h.sockets[1].open(); h.sockets[1].fail(); assert.equal([...h.timers.values()][0].delay, 1600);
});
test('unmount clears timers; forbidden subscription does not retry', () => {
  const h = harness(), clean = h.register(); h.sockets[0].fail(4403);
  assert.equal(h.timers.size, 0); clean(); h.tick(); assert.equal(h.timers.size, 0);
});
test('logout disconnects and does not reconnect without a token', () => {
  const h = harness(); h.register(); h.authenticate(h.sockets[0]); h.logout(); h.tick();
  assert.equal(h.sockets.length, 1); assert.equal(h.sockets[0].readyState, 3);
});
test('late subscriber gets connection status and actual messages route to listeners', () => {
  const h = harness(); h.register(); h.authenticate(h.sockets[0]); h.messages.length = 0; h.register(2);
  assert.equal(h.messages[0].type, 'connection.authenticated');
  h.messages.length = 0; h.sockets[0].receive({ type: 'order.update', order_id: 2 }); assert.equal(h.messages.length, 1);
});
test('rejected refresh authentication cannot loop indefinitely', async () => {
  const h = harness(); h.register(); h.sockets[0].fail(4401); await new Promise(resolve => setImmediate(resolve));
  h.tick(); h.sockets[1].fail(4401); await new Promise(resolve => setImmediate(resolve));
  assert.equal(h.refreshes(), 1); assert.equal(h.timers.size, 0);
});
test('temporary refresh outage retains controlled reconnection', async () => {
  const h = harness({refresh: async()=>null}); h.register(); h.sockets[0].fail(4401);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal([...h.timers.values()][0].delay,800);
  h.tick(); h.sockets[1].fail(4401); await new Promise(resolve=>setImmediate(resolve));
  assert.equal([...h.timers.values()][0].delay,1600);
});
