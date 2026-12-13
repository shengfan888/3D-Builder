// Run inside web/ with node ../blenderlab/material_browser.mjs
import {inBrowser} from '../web/browser.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
const dir=resolve('../blenderlab/out/materials');
const names=['flat','direct_procedural','baked_texture','glass_node','principled_transmission','alpha_only'];
const ref=JSON.parse(readFileSync(dir+'/samples.json'));
await inBrowser(names.map(tag=>dir+'/'+tag+'.glb'),async (page,env)=>{
 const runs=[];
 for(const [idx,name] of names.entries()){
   const res=await page.evaluate(async(idx)=>{
    const {GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
    const T=await import('three');
    const scene=(await new GLTFLoader().loadAsync('/'+idx+'.glb')).scene;
    let mesh=null;scene.traverse(o=>{if(o.isMesh)mesh=o;});
    if(!mesh)throw Error('No mesh');
    const m=mesh.material;
    const obs={type:m.type,transmission:m.transmission??0,ior:m.ior??null,opacity:m.opacity,transparent:m.transparent,hasTexture:!!m.map,colors:[]};
    if(idx<3){
     const r=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true});
     r.setSize(256,256);r.domElement.id='diagnostic';
     document.querySelector('#diagnostic')?.remove();
     document.body.prepend(r.domElement);
     const cam=new T.OrthographicCamera(-1,1,1,-1,.1,10);
     cam.position.set(0,2,0);cam.up.set(0,0,-1);cam.lookAt(0,0,0);
     mesh.material=new T.MeshBasicMaterial({color:m.color,map:m.map});
     r.render(scene,cam);
     const gl=r.getContext(),px=new Uint8Array(4);
     for(let y=32;y<256;y+=64)for(let x=32;x<256;x+=64){
      gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);obs.colors.push([...px].slice(0,3))
     }
     r.dispose();
    }
    return obs;
   },idx);
   if(idx<3){
     const cls=([r,g,b])=>r>b+0.12?'R':b>r+0.12?'B':'?';
     res.labels=res.colors.map(row=>cls(row.map(x=>x/255))).join('');
     res.ref=ref[name].reference.map(cls).join('');
     res.matches=[...res.labels].filter((x,i)=>x===res.ref[i]).length;
     await page.locator('#diagnostic').screenshot({path:dir+'/'+name+'_chrome.png'});
   }
   runs.push({name,...res});console.log(name,JSON.stringify(res));
 }
 writeFileSync(dir+'/chrome.json',JSON.stringify({env,runs},null,2));
});
