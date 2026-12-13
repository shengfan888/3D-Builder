import {build,json} from './build.mjs';
import {inBrowser} from './browser.mjs';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { platform, arch, release } from 'node:os';
import assert from 'node:assert/strict';
const started=new Date().toISOString();
const recipes=await build();
const rows=[];
const env={node:process.version,os:[platform(),arch(),release()],dependencies:JSON.parse(readFileSync('package.json')).dependencies,started};
const cases=recipes.map((r,i)=>({i,mode:'clone',decoder:true}));
for(const name of ['source','protected','compressed','instanced']) cases.push({i:recipes.findIndex(r=>r.name===name),mode:'shared',decoder:true});
cases.push({i:recipes.findIndex(r=>r.name==='compressed'),mode:'clone',decoder:false});
cases.push({i:recipes.findIndex(r=>r.name==='instanced'),mode:'instance',decoder:true});
await inBrowser(recipes.map(r=>'assets/'+r.name+'.glb'),async(page,system)=>{
 Object.assign(env,system);
 for(const {i,mode,decoder} of cases){
  const rec=recipes[i];
  const key=rec.name+'_'+mode+(decoder?'':'_no_decoder');
  const start=performance.now();
  const setup=await page.evaluate(params=>window.setup(...params),['/'+i+'.glb',mode,decoder]);
  let result=setup;
  if(setup.loaded){
   if(key==='source_clone')await page.screenshot({path:'screens/initial.png'});
   await page.mouse.click(...setup.xy);
   result=await page.evaluate(()=>window.readTest());
   if(!result?.click)throw Error('Missing click event '+key);
   await page.screenshot({path:'screens/'+key+'.png'});
  }
  const row={key,...rec,decoder,mode,...result,runMs:Math.round(performance.now()-start)};
  rows.push(row);
  console.log(key,JSON.stringify({ok:row.pass,A:row.Achanged,B:row.Bheld,hot:row.hotspotOK,ids:row.mappings,calls:row.calls,err:row.error}));
 }
});
env.ended=new Date().toISOString();
json('reports/browser.json',{env,rows});
const columns=['key','bytes','gzip','nodes','errors','warnings','unsupported','decoder','loaded','namesOK','hotspotOK','mappings','calls','triangles','shared','Achanged','Bheld','appearanceOK','semanticOK','pass','error','hash'];
const quote=s=>'"'+String(s??'').replaceAll('"','""')+'"';
writeFileSync('reports/browser.csv',[columns.join(','),...rows.map(row=>columns.map(k=>quote(row[k])).join(','))].join('\r\n')+'\r\n');
const find=key=>rows.find(r=>r.key===key);
assert.equal(find('source_clone').pass,true);
assert.equal(find('source_shared').Bheld,false);
assert.equal(find('offset_clone').hotspotOK,false);
assert.equal(find('prune_clone').hotspotOK,false);
assert.equal(find('protected_clone').pass,true);
assert.equal(find('compressed_clone_no_decoder').loaded,false);
assert.equal(find('compressed_clone').pass,true);
console.log('COMPLETED',rows.length,'target-use pass',rows.filter(r=>r.pass).length);
