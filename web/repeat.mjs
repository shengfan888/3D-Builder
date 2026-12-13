import {hash,json} from './build.mjs';
import {inBrowser} from './browser.mjs';
import {readFileSync,writeFileSync,existsSync} from 'node:fs';
import assert from 'node:assert/strict';
const first=JSON.parse(readFileSync('reports/browser.json'));
const fields=['loaded','namesOK','hotspotOK','mappings','calls','triangles','Achanged','Bheld','appearanceOK','semanticOK','pass','error'];
const files=first.rows.map(r=>'assets/'+r.name+'.glb');
const baseline=first.rows.map((r,i)=>{assert.equal(hash(readFileSync(files[i])),r.hash);return {...r,screenHash:r.loaded?hash(readFileSync('screens/'+r.key+'.png')):null}});
const rows=[];
const start=new Date().toISOString();
const engines=[['Chrome',first.env.executablePath],['Edge',process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe']];
const skipped=[];
for(const [label,exe] of engines){
 if(!existsSync(exe)){skipped.push(label);continue}
 await inBrowser(files,async(page,env)=>{
  for(const [i,ref] of baseline.entries()){
   const start=await page.evaluate(args=>window.setup(...args),['/'+i+'.glb',ref.mode,ref.decoder]);
   let observed=start;
   if(start.loaded){
    await page.mouse.click(...start.xy);
    observed=await page.evaluate(()=>window.readTest());
   }
   const screenHash=start.loaded?hash(await page.screenshot()):null;
   const diff=fields.filter(k=>observed[k]!==ref[k]);
   const sameImage=screenHash && ref.screenHash ? screenHash===ref.screenHash : null;
   const row={label,env,key:ref.key,diff,screenHash,originalScreenHash:ref.screenHash,sameImage,observed};
   console.log(label,ref.key,'function',diff.length?diff:'same','screenshot',row.sameImage);
   rows.push(row);
  }
 },exe);
}
const sameScreens={};
for (const r of baseline) if(r.screenHash)(sameScreens[r.screenHash]??=[]).push(r.key);
json('reports/repeat.json',{start,end:new Date().toISOString(),skipped,fields,rows,sameScreens});
const csv=rows.map(r=>[r.label,r.key,r.observed.pass,r.diff.join('|'),r.sameImage,r.originalScreenHash,r.screenHash].join(','));
writeFileSync('reports/repeat.csv',['browser,key,pass,functionDiff,sameScreen,originalScreenSHA256,observedSHA256',...csv].join('\r\n')+'\r\n');
console.log('REPEAT',rows.length,'different',rows.filter(r=>r.diff.length).length,'different screenshots',rows.filter(r=>r.sameImage===false).length,'incomparable',rows.filter(r=>r.sameImage===null).length);
