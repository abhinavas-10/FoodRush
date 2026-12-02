const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { stripTypeScriptTypes } = require('node:module');
const source = stripTypeScriptTypes(fs.readFileSync('frontend/src/lib/api.ts','utf8'))
  .replace('import.meta.env.VITE_API_BASE_URL', "'http://127.0.0.1:8001/api/v1'")
  .replace(/export /g,'') + '\nObject.assign(exports,{refreshAccessToken,clearSession});';
function setup(fetch) {
  const data = new Map([['foodrush.access','old-access'],['foodrush.refresh','old-refresh'],['foodrush.user','{}']]);
  const exports = {};
  vm.runInNewContext(source,{exports,fetch,Headers,FormData,Event,URL,URLSearchParams,
    sessionStorage:{getItem:k=>data.get(k)||null,setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)},window:{dispatchEvent:()=>{}}});
  return {data,...exports};
}
test('temporary refresh outage preserves session', async()=>{
  const h=setup(async()=>({ok:false,status:503})); await h.refreshAccessToken(); assert.equal(h.data.get('foodrush.access'),'old-access');
});
test('invalid refresh clears session',async()=>{
  const h=setup(async()=>({ok:false,status:401})); await h.refreshAccessToken(); assert.equal(h.data.size,0);
});
test('logout during refresh cannot restore credentials',async()=>{
  let resolve; const response=new Promise(r=>resolve=r); const h=setup(()=>response);
  const pending=h.refreshAccessToken();h.clearSession(); resolve({ok:true,json:async()=>({access:'new-access'})});
  assert.equal(await pending,null);assert.equal(h.data.size,0);
});
test('concurrent expired requests share one refresh',async()=>{
  let calls=0;const h=setup(async()=>{calls++;return {ok:true,json:async()=>({access:'new-access',refresh:'new-refresh'})}});
  await Promise.all([h.refreshAccessToken(),h.refreshAccessToken()]);assert.equal(calls,1);assert.equal(h.data.get('foodrush.refresh'),'new-refresh');
});
