import { analyze,json } from './build.mjs';
import {inBrowser} from './browser.mjs';
import { readFileSync,writeFileSync,mkdirSync,copyFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { NodeIO } from '@gltf-transform/core';
import { prune } from '@gltf-transform/functions';
const src='../blenderlab/out/applied.glb';
for(const dir of ['reports/post','screens/post','assets/post'])mkdirSync(dir,{recursive:true});
const io=new NodeIO();
const paths=[];
let base=await io.read(src);
await base.transform(prune());
await io.write('assets/post/pruned.glb',base);
const safe=['-kn','-ke','-km'];
for(const [tag,input,options] of [
 ['applied',src,null],['full','../blenderlab/out/full.glb',null],
 ['selected','../blenderlab/out/selected.glb',null],['pruned','assets/post/pruned.glb',null],
 ['default',src,[]],['names',src,['-kn']],['extras',src,['-ke']],
 ['noq',src,[...safe,'-noq']],['safe',src,safe],
 ...[8,10,12,14,16].map(n=>['vp'+n,src,[...safe,'-vp',String(n)]]),
 ['compressed',src,[...safe,'-cc']],['pruned_comp','assets/post/pruned.glb',[...safe,'-cc']],
 ['compressed16',src,[...safe,'-vp','16','-cc']],['compressed_noq',src,[...safe,'-noq','-cc']],
]){
 let file=input;
 if(options){
  file='assets/post/'+tag+'.glb';
  const args=['node_modules/gltfpack/cli.js','-i',input,'-o',file,...options,'-v'];
  const result=spawnSync(process.execPath,args,{encoding:'utf8'});
  console.log('node '+args.join(' '),result.stdout,result.stderr);
  if(result.status!==0)throw Error(tag);
 }
 paths.push({tag,file,input,options});
}
const start=new Date().toISOString();
const rows=[];
await inBrowser(paths.map(p=>p.file),async(page,env)=>{
 for(const [i,job] of paths.entries()){
  const meta=await analyze(job.file);
  const loaded=await page.evaluate(i=>window.setup('/'+i+'.glb','inspect',true),i);
  const post=loaded.loaded&&!loaded.empty?await page.evaluate(()=>window.post()):{};
  const row={...job,loaded:loaded.loaded,error:loaded.error,bytes:meta.bytes,hash:meta.hash,errors:meta.validator.issues.numErrors,warnings:meta.validator.issues.numWarnings,...post};
  rows.push(row);
  json('reports/post/'+job.tag+'.json',{meta,loaded,row});
  if(loaded.loaded)await page.screenshot({path:'screens/post/'+job.tag+'.png'});
  console.log(job.tag,row.bytes,'direct',row.direct,'ids',row.ids,'anchor',row.anchor,'open',row.localOpen,'err',row.maxErr,'strict',row.strict,'1mm',row.scenario1mm);
 }
 json('reports/post.json',{start,end:new Date().toISOString(),env,rows});
});
const columns=['tag','bytes','errors','warnings','loaded','direct','ids','anchor','measured','localOpen','border','maxErr','strict','scenario1mm','triangles','calls','hash'];
writeFileSync('reports/post.csv',[columns.join(','),...rows.map(row=>columns.map(k=>row[k]??'').join(','))].join('\r\n')+'\r\n');
