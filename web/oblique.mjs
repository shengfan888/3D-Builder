import {analyze,json} from './build.mjs';
import {inBrowser} from './browser.mjs';
import {mkdirSync} from 'node:fs';
mkdirSync('screens/oblique',{recursive:true});mkdirSync('reports',{recursive:true});
for(const item of ['applied','full']) {
 const path='../blenderlab/out/'+item+'.glb';
 const {hash}=await analyze(path);
 await inBrowser([path],async(page,env)=>{
  const front=await page.evaluate(()=>window.setup('/0.glb','inspect',true));
  if(!front.loaded||front.empty)throw Error('model not rendered');
  const oblique=await page.evaluate(()=>window.oblique(false));
  await page.screenshot({path:'screens/oblique/'+item+'.png'});
  const obliqueShadow=await page.evaluate(()=>window.oblique(true));
  await page.screenshot({path:'screens/oblique/'+item+'_shadow.png'});
  json('reports/oblique_'+item+'.json',{path,hash,env,front,oblique,obliqueShadow});
  console.log(path,hash,oblique,obliqueShadow);
 });
}
