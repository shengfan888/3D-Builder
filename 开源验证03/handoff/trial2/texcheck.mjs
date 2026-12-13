import {inBrowser} from '../../web/browser.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const d=process.env.LAB_OUT,load=n=>JSON.parse(readFileSync(join(d,n+'.json')));
const rows=['baseline','replace','absent'].flatMap(c=>load('check_'+c)),paths=rows.map(r=>join(d,r.name+'.glb'));
for(const [i,p] of paths.entries())if(createHash('sha256').update(readFileSync(p)).digest('hex')!==rows[i].glb_sha)throw Error('wrong artifact');
await inBrowser(paths,async(page,env)=>{
 for(const [i,row] of rows.entries()){
  Object.assign(row,await page.evaluate(async i=>{
   const T=await import('three'),{GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
   const {scene}=await new GLTFLoader().loadAsync('/'+i+'.glb');
   let mapCount=0;
   scene.traverse(o=>{if(o.isMesh){let m=o.material;if(m.map)mapCount++;o.material=new T.MeshBasicMaterial({color:m.color,map:m.map});}});
   const cam=new T.OrthographicCamera(-.55,.55,.55,-.55,.1,10);
   cam.position.set(0,2,0);cam.up.set(0,0,-1);cam.lookAt(0,0,0);
   const rend=new T.WebGLRenderer({preserveDrawingBuffer:true});rend.setSize(64,64);rend.render(scene,cam);
   const gl=rend.getContext(),px=new Uint8Array(4);gl.readPixels(32,32,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px);
   rend.dispose();rend.forceContextLoss();
   return {mapCount,rgba:[...px]};
  },i));
  row.matchesReference=row.content_sha===load('sources').red&&row.mapCount===1&&row.rgba.join()==='255,0,0,255';
  console.log(row.name,row.rgba,row.mapCount,row.matchesReference);
 }
 writeFileSync(join(d,'swatch.json'),JSON.stringify({env,rows},null,2));
});
