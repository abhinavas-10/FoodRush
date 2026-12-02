// Optional local fallback when Python cannot launch. No external dependencies.
const {DatabaseSync}=require('node:sqlite');
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const root=path.resolve(__dirname,'..');
const filename=path.join(root,'backend/foodrush-demo.sqlite3');
if(fs.realpathSync(filename)!==filename) throw Error('Demo database must be a regular file at the exact project path.');
const apply=process.argv.includes('--confirm-disposable')&&!process.argv.includes('--dry-run');
const db=new DatabaseSync(filename,{readOnly:!apply});
const manifest=JSON.parse(fs.readFileSync(path.join(root,'frontend/src/lib/demoImageManifest.json'),'utf8'));
if(db.prepare('SELECT purpose FROM foodrush_local_demo_marker WHERE id=1').get()?.purpose!=='disposable FoodRush demo') throw Error('Disposable marker required.');
const protectedSnapshot=()=>{
  const tables=db.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").all();
  return createHash('sha256').update(JSON.stringify(tables.map(({name})=>[name,db.prepare('SELECT * FROM "'+name.replaceAll('"','""')+'" ORDER BY rowid').all().map(row=>{
    if(name==='restaurants_restaurant'||name==='menu_menuitem') delete row.image_url;
    return row;
  })]))).digest('hex');
};
try {
  if(apply) db.exec('BEGIN IMMEDIATE');
  const before=protectedSnapshot();
  const changes=[];
  const restaurants=db.prepare("SELECT * FROM restaurants_restaurant WHERE address LIKE '[DEMO]%'").all();
  for(const restaurant of restaurants){
    const cover=manifest.restaurants[restaurant.slug];
    if(!cover||cover.name!==restaurant.name) continue;
    const records=[{table:'restaurants_restaurant',record:restaurant,asset:cover}];
    const items=db.prepare('SELECT m.* FROM menu_menuitem m JOIN menu_menucategory c ON m.category_id=c.id WHERE c.restaurant_id=?').all(restaurant.id);
    for(const item of items) records.push({table:'menu_menuitem',record:item,asset:manifest.dishes[item.name]});
    for(const {table,record,asset} of records){
      if(!asset||record.image_url&&record.image_url!==asset.original||record.image_url===asset.image) continue;
      if(!/^\/images\/(editorial|dishes)\/[a-z0-9-]+\.jpg$/.test(asset.image)) throw Error('Unsafe asset path');
      for(const suffix of ['', '-preview']){
        const target=path.join(root,'frontend/public',asset.image.replace('.jpg',suffix+'.jpg'));
        const bytes=fs.readFileSync(target);
        if(bytes[0]!==255||bytes[1]!==216||bytes.length<1000) throw Error('Invalid JPEG: '+target);
      }
      changes.push({table,id:record.id,name:record.name,before:record.image_url,after:asset.image});
    }
  }
  console.log(JSON.stringify({mode:apply?'apply':'dry-run',planned:changes.length,changes},null,2));
  if(apply){
    for(const c of changes) db.prepare(`UPDATE ${c.table} SET image_url=? WHERE id=? AND image_url=?`).run(c.after,c.id,c.before);
    if(protectedSnapshot()!==before) throw Error('Non-image database content changed; rollback required.');
    db.exec('COMMIT');
    fs.writeFileSync(path.join(root,'docs/image-audit/backfill-result.json'),JSON.stringify({updated:changes.length,non_image_data_unchanged:true,changes},null,2)+'\n');
  }
} catch(error){if(apply&&db.isTransaction) db.exec('ROLLBACK');throw error;} finally {db.close();}
