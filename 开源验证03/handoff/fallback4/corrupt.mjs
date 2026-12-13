import {inBrowser} from '../../../web/browser.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const d=process.env.LAB_OUT, file=n=>join(d,n+'.glb'), load=n=>JSON.parse(readFileSync(join(d,n+'.json')));
const expected=load('expected'),rows=[],base=['-kn','-ke','-km','-vp','16','-af','24'];
for (const [name,tail] of [['plain',[]],['compressed',['-cc']],['normal',['-c']],['fallback',['-c','-cf']]]) {
 const args=[...base,...tail];
 const source='s1_apply0_morph1_anim1_zero';
 const cmd=['node_modules/gltfpack/cli.js','-i',file(source),'-o',file(name),...args];
 const p=spawnSync(process.execPath,cmd,{encoding:'utf8'});
 console.log(cmd,p.status,p.stdout,p.stderr);if(p.status!==0)throw Error('pack');
 rows.push({name,source,options:args});
}
for(const r of rows){
 const b=readFileSync(file(r.name)),digest=createHash('sha256').update(b).digest('hex');
 if(r.sha && r.sha!==digest)throw Error('wrong bytes');
 r.sha=digest;r.size=b.length;
}
await inBrowser(rows.map(r=>file(r.name)),async(page,env)=>{
 const side=readFileSync(join(d,'fallback.fallback.bin'));
 console.log('sidecar',side.length,createHash('sha256').update(side).digest('hex'));
 await page.route('**/fallback.fallback.bin',route=>route.fulfill({body:side.subarray(0,20),contentType:'application/octet-stream'}));
 for(const [i,row] of rows.entries()){
  try{Object.assign(row,await page.evaluate(async({i,goal})=>{
   const T=await import('three'),{GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
   
   const {scene,animations}=await new GLTFLoader().loadAsync('/'+i+'.glb');
   const nodes=[];scene.updateMatrixWorld(true);
   scene.traverseVisible(n=>nodes.push(n));
   const labels=nodes.map(n=>n.userData.part_id).filter(Boolean);
   const ids=['dynamic','dot0','dot1','sole-A'].every(id=>labels.filter(s=>s===id).length===1)&&nodes.filter(n=>n.name==='Hotspot'&&n.userData.kind==='action').length===1;
   const hit=(x,y)=>new T.Raycaster(new T.Vector3(x,y,2),new T.Vector3(0,0,-1),0,4).intersectObject(scene,true)[0]?.point.z??null;
   const border=hit(-.69,0),hole=hit(0,0),slots=[-.18,0,.18].map(y=>hit(.34,y));
   const shape=hole===null&&Math.abs(border-.11)<1e-4&&slots.every(z=>Math.abs(z-.07)<1e-4);
   const meshes=nodes.filter(n=>n.isMesh&&n.morphTargetInfluences?.length);
   const tracks=animations.flatMap(c=>c.tracks.map(t=>t.name));
   const mixer=new T.AnimationMixer(scene);
   for(const clip of animations){const a=mixer.clipAction(clip);a.setLoop(T.LoopOnce,1);a.clampWhenFinished=true;a.play();}
   const max_x=goal.map((_,index)=>{
    const t=index/24;
    mixer.setTime(t);scene.updateMatrixWorld(true);
    let x=null;
    for(const m of meshes)for(let j=0;j<m.geometry.attributes.position.count;j++){
     const v=m.getVertexPosition(j,new T.Vector3()).applyMatrix4(m.matrixWorld);x=Math.max(x??-Infinity,v.x);
    }
    return x;
   });
   const error=meshes.length===1?Math.max(...max_x.map((x,j)=>Math.abs(x-goal[j]))):null;
   const sampledError=meshes.length===1?Math.max(...max_x.map((x,j)=>j%6===0?Math.abs(x-goal[j]):0)):null;
   const times=animations.flatMap(c=>c.tracks.map(t=>[t.times[0],t.times.at(-1),t.times.length]));
   const moves=!!tracks.length&&error!==null&&error<.001;
   return {labels,ids,border,hole,slots,shape,targets:meshes.length,tracks,max_x,error,sampledError,times,moves,pass:shape&&moves&&ids};
  },{i,goal:expected.max_x}));}catch(ex){row.errorMessage=String(ex);row.pass=false}
  console.log(row.name,row.ids,row.shape,row.moves,row.max_x);
 }
 writeFileSync(join(d,'corrupt.json'),JSON.stringify({env,expected,rows},null,2));
});
