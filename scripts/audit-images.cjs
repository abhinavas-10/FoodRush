// Read-only inventory. Never opens the demo database for writing.
const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const readReport = name => {
  const file = path.join(root, 'docs/image-audit', name);
  return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '')) : null;
};
const decoded = new Map((readReport('asset-verification.json') || []).map(r => [r.image, r]));
const retrieved = new Map((readReport('http-verification.json')?.results || []).map(r => [r.url, r]));
const db = new DatabaseSync(path.join(root, 'backend/foodrush-demo.sqlite3'), { readOnly: true });
const rows = [
  ...db.prepare('SELECT id,name,image_url FROM restaurants_restaurant').all().map(r => ({kind:'restaurant', ...r})),
  ...db.prepare('SELECT id,name,image_url FROM menu_menuitem').all().map(r => ({kind:'dish', ...r})),
];
const counts = new Map();
for (const r of rows) counts.set(r.image_url, (counts.get(r.image_url)||0)+1);
for (const r of rows) {
  r.duplicate_count = counts.get(r.image_url);
  r.local_exists = r.image_url.startsWith('/images/') ? fs.existsSync(path.join(root,'frontend/public',r.image_url)) : null;
  r.problems = [];
  if (!r.image_url) r.problems.push('missing_image');
  if (r.local_exists === false) r.problems.push('missing_local_asset');
  if (r.image_url.includes('/images/demo/')) r.problems.push('generic_placeholder');
  if (r.image_url.startsWith('http')) r.problems.push('unknown_license');
  r.browser_retrieval = 'unverified';
  r.content_accuracy = 'unverified';
  r.decode = 'unverified';
  r.react_stability = 'unverified';
  r.dimensions = 'unverified';
  const asset = decoded.get(r.image_url);
  if (asset) {
    r.decode = asset.decoded;
    r.dimensions = { width: asset.width, height: asset.height };
    r.format = 'JPEG';
    r.content_accuracy = 'contact_sheet_reviewed_2026-12-01';
    r.provenance = 'original AI-generated illustrative demo food; not actual venue photography';
  }
  r.http_retrieval = retrieved.get(r.image_url)?.status || 'unverified';
}
const report = { generated_at:new Date().toISOString(), database:'backend/foodrush-demo.sqlite3', read_only:true,
  counts:{restaurants:rows.filter(r=>r.kind==='restaurant').length,dishes:rows.filter(r=>r.kind==='dish').length,
    missing:rows.filter(r=>!r.image_url||r.local_exists===false).length, placeholders:rows.filter(r=>r.problems.includes('generic_placeholder')).length}, records:rows };
fs.mkdirSync(path.join(root,'docs/image-audit'), {recursive:true});
fs.writeFileSync(path.join(root,'docs/image-audit/current.json'),JSON.stringify(report,null,2)+'\n');
fs.writeFileSync(path.join(root,'docs/image-audit/unresolved.json'),JSON.stringify(rows.filter(r=>r.problems.length),null,2)+'\n');
console.log(report.counts);
db.close();
