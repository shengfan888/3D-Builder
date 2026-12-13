import {inBrowser} from '../web/browser.mjs';
import {writeFileSync} from 'node:fs';
const files=['A','B'].map(g=>'../trials/'+g+'/result.glb');
await inBrowser(files,async(page,env)=>{
 const runs=[]
 for(const [i,group] of ['A','B'].entries()){
   const loaded=await page.evaluate(i=>window.setup('/'+i+'.glb','inspect',true),i)
   const colors=await page.evaluate(async(i)=>{
    const {GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js')
    const s=(await new GLTFLoader().loadAsync('/'+i+'.glb')).scene;
    const c={};s.traverse(o=>{if(o.userData.part_id && o.isMesh)c[o.userData.part_id]=o.material.color.toArray()})
    return c
   },i);
   const post=await page.evaluate(()=>window.post());
   const ok=post.strict&&colors.dot0?.[0]>.7&&colors.dot0.slice(1).every(x=>x<.15)&&colors.dot1?.every((x,i)=>Math.abs(x-[.035,.12,.8][i])<1e-5);
   runs.push({group,ok,colors,loaded,post});console.log(group,ok,colors)
   await page.screenshot({path:'../trials/'+group+'_web.png'})
 }
 writeFileSync('../trials/web.json',JSON.stringify({env,runs},null,2))
})
