const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const manifest=require('../frontend/src/lib/demoImageManifest.json');
test('complete catalog has distinct dish imagery and ten covers',()=>{
  assert.equal(Object.keys(manifest.dishes).length,120);
  assert.equal(Object.keys(manifest.restaurants).length,10);
  assert.equal(new Set(Object.values(manifest.dishes).map(x=>x.image)).size,120);
});
test('every assigned image and preview is a local JPEG in source and production output',()=>{
  for(const entry of [...Object.values(manifest.dishes),...Object.values(manifest.restaurants)]){
    assert.match(entry.image,/^\/images\/(editorial|dishes)\/[a-z0-9-]+\.jpg$/);
    for(const base of ['frontend/public','frontend/dist']) for(const suffix of ['','-preview']){
      const bytes=fs.readFileSync(path.join(root,base,entry.image.replace('.jpg',suffix+'.jpg')));
      assert.equal(bytes[0],255);assert.equal(bytes[1],216);
    }
  }
});
test('repeat backfill dry run is idempotent',()=>{
  const output=execFileSync(process.execPath,[path.join(__dirname,'backfill-demo-images.cjs'),'--dry-run'],{cwd:root,encoding:'utf8'});
  assert.equal(JSON.parse(output).planned,0);
});
