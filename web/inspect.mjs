import {analyze,json} from './build.mjs';
import {inBrowser} from './browser.mjs';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {basename} from 'node:path';
const custom=process.argv.slice(2);
const jobs=custom.length?custom.map(file=>({tag:basename(file,'.glb'),file})):JSON.parse(readFileSync('../blenderlab/out/export_jobs.json','utf8')).map(x=>({...x,file:'../blenderlab/out/'+x.tag+'.glb'}));
const name=custom.length?'custom':'blender';
const out='reports/'+name;
mkdirSync(out,{recursive:true});
mkdirSync('screens/'+name,{recursive:true});
const results=[];
const start=new Date().toISOString();
await inBrowser(jobs.map(j=>j.file),async(page,env)=>{
 for(const [index,job] of jobs.entries()) {
  const meta=await analyze(job.file);
  const item=await page.evaluate(i=>window.setup('/'+i+'.glb','inspect',true),index);
  if(item.loaded&&!item.empty)await page.screenshot({path:'screens/'+name+'/'+job.tag+'.png'});
  const row={...job,errors:meta.validator.issues.numErrors,warnings:meta.validator.issues.numWarnings,hash:meta.hash,...item,...item.metrics};
  delete row.metrics;
  results.push(row);
  json(out+'/'+job.tag+'.json',{...row,meta});
  console.log(job.tag, 'errors',row.errors,'loaded',row.loaded,'central_open',row.central_open,'grooves',row.grooves,'dots',row.dots,'hotspot',row.hotspot,'extras',row.extras,'pass',row.accepted,'scene center',row.scene_center?.[0]?.name,'scene groove',row.scene_slot?.[0]?.name);
 }
 json('reports/'+name+'.json',{start,end:new Date().toISOString(),env,results});
});
const columns=['tag','export_apply','use_selection','export_extras','n_bytes','errors','warnings','loaded','triangles','central_open','grooves','dots','hotspot','extras','accepted','hash'];
writeFileSync('reports/'+name+'.csv',[columns.join(','),...results.map(row=>columns.map(k=>row[k]??'').join(','))].join('\r\n')+'\r\n');
