const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const manifest=JSON.parse(fs.readFileSync(path.join(root,'frontend/src/lib/demoImageManifest.json')));
async function main(){
  const urls=[...new Set(Object.values(manifest.dishes).flatMap(x=>[x.image,x.image.replace('.jpg','-preview.jpg')]))];
  let next=0;const results=[];
  await Promise.all(Array.from({length:6},async()=>{while(next<urls.length){const url=urls[next++];try{const r=await fetch('http://localhost:5174'+url,{signal:AbortSignal.timeout(5000)});const data=Buffer.from(await r.arrayBuffer());results.push({url,status:r.status,bytes:data.length,jpeg:data[0]===255&&data[1]===216});}catch(e){results.push({url,error:e.message})}}}));
  const listing=await (await fetch('http://127.0.0.1:8001/api/v1/restaurants/')).json();
  const restaurants=listing.results||listing;
  let menuItems=0;let nonlocal=0;
  for(const restaurant of restaurants){const menu=await (await fetch(`http://127.0.0.1:8001/api/v1/restaurants/${restaurant.slug}/`)).json();menuItems+=menu.menu.length;nonlocal+=menu.menu.filter(x=>!x.image_url.startsWith('/images/')).length;}
  const report={checked:results.length,passed:results.filter(x=>x.status===200&&x.jpeg).length,api_restaurants:restaurants.length,api_available_menu_items:menuItems,api_nonlocal_images:nonlocal,browser_rendering:'unverified',results};
  fs.writeFileSync(path.join(root,'docs/image-audit/http-verification.json'),JSON.stringify(report,null,2)+'\n');
  console.log({...report,results:undefined});
  if(report.passed!==report.checked||nonlocal) process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=1});
