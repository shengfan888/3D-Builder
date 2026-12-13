import * as THREE from 'three';
import {GLTFLoader} from '/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '/node_modules/meshoptimizer/meshopt_decoder.mjs';
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(720,480);document.body.append(renderer.domElement);
const scene=new THREE.Scene();
scene.background=new THREE.Color('#17263b');
const light=new THREE.DirectionalLight(0xfff7e9,2);
light.position.set(2,4,5);scene.add(light,new THREE.HemisphereLight(0xffffff,0xbfd1ff,1.8));
const gl=renderer.getContext();
window.environment={gpu:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),three:THREE.REVISION};
let camera,model,test;
function reset() {
  if(!model)return;
  scene.remove(model);
  const resources=new Set();
  model.traverse(o=>{if(o.geometry)resources.add(o.geometry);for(const m of [o.material].flat())if(m){resources.add(m); for(const v of Object.values(m))if(v?.isTexture)resources.add(v)}if(o.isInstancedMesh)resources.add(o)});
  for(const a of resources)a.dispose();
  model=null;test=null;
}
function draw(){renderer.render(scene,camera)}
function readPixel(x,y){
 const out=new Uint8Array(4); gl.readPixels(Math.floor(x),479-Math.floor(y),1,1,gl.RGBA,gl.UNSIGNED_BYTE,out);return Array.from(out);
}
const expected=[[-1.1,0,.46],[1.1,0,.46]];
function point(x,y,z){const p=new THREE.Vector3(x,y,z).project(camera);return [(p.x+1)*360,(1-p.y)*240]}
function pick(x,y) {
 const ray=new THREE.Raycaster();
 ray.setFromCamera(new THREE.Vector2(x/360-1,1-y/240),camera);
 return ray.intersectObject(model,true)[0];
}
function id(f){
 let obj=f?.object;
 while(obj){if(obj.userData.partId)return obj.userData.partId; obj=obj.parent}
 return null;
}
function pixels(){return expected.map(p=>readPixel(...point(...p)))}
function delta(a,b){return Math.max(...a.map((v,i)=>Math.abs(v-b[i])))}
renderer.domElement.addEventListener('click',ev=>{
 if(!test)return;
 const f=pick(ev.offsetX,ev.offsetY);
 test.click={x:ev.offsetX,y:ev.offsetY,picked:id(f),instance:f?.instanceId,mode:test.mode};
 if(!f)return;
 const m=f.object,mat=m.material;
 if(test.mode==='clone')m.material=mat.clone();
 if(test.mode==='instance' && m.isInstancedMesh){
   m.setColorAt(f.instanceId,new THREE.Color(.8,.06,.24));m.instanceColor.needsUpdate=true;
 } else m.material.color.setHex(0xff4d35);
 draw();
 test.after=pixels(); test.deltas=test.after.map((v,i)=>delta(v,test.before[i]));
 test.Achanged=test.deltas[0]>30;
 test.Bheld=test.deltas[1]<=2;
 test.appearanceOK=test.Achanged&&test.Bheld;
 test.semanticOK=test.click.picked==='door-A'&&test.hotspotOK&&test.mappings;
 test.pass=test.appearanceOK&&test.semanticOK;
});
window.readTest=()=>test;
window.setup=async(url,mode,decoder=true)=>{
 reset();
 const loader=new GLTFLoader();
 if(decoder)loader.setMeshoptDecoder(MeshoptDecoder);
 let glb;
 try{glb=await loader.loadAsync(url)}
 catch(e){return {loaded:false,pass:false,error:e.message}}
 model=glb.scene;scene.add(model);model.updateMatrixWorld(true);
 if(mode==='inspect')return inspect();
 camera=new THREE.OrthographicCamera(-2.4,2.4,1.6,-1.6,.1,20);camera.position.set(0,0,5);camera.lookAt(0,0,0);draw();
 const hits=expected.map(v=>pick(...point(...v)));
 const metadata=[];
 model.traverse(o=>{metadata.push({name:o.name,hotspot:o.userData.hotspotId,part:o.userData.partId,xyz:o.getWorldPosition(new THREE.Vector3()).toArray(),instanced:!!o.isInstancedMesh})});
 const hotspots=['A','B'].map((uid,i)=>{
  const items=metadata.filter(o=>o.hotspot==='pick-'+uid);
  const named=metadata.filter(o=>o.name==='Hotspot_'+uid);
  const err=items.length===1?Math.hypot(...items[0].xyz.map((a,j)=>a-expected[i][j])):null;
  return {uid,count:items.length,named:named.length,err};
 });
 test={loaded:true,mode,pass:false,hotspots,
  namesOK:hotspots.every(h=>h.named===1),
  hotspotOK:hotspots.every(h=>h.count===1&&h.err<.001),
  mappings:hits.every((f,i)=>id(f)==='door-'+['A','B'][i]),
  picked:hits.map(f=>({part:id(f),instance:f?.instanceId,world:f?.point.toArray()})),
  shared:hits[0]?.object.material===hits[1]?.object.material,
  before:pixels(),calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,metadata};
 return {loaded:true,xy:point(...expected[0])};
};
function inspect(){
 const box=new THREE.Box3().setFromObject(model,true),size=box.getSize(new THREE.Vector3()),center=box.getCenter(new THREE.Vector3());
 if(box.isEmpty())return {loaded:true,empty:true};
 const r=size.length()*.55;
 camera=new THREE.OrthographicCamera(-1.5*r,1.5*r,r,-r,.001*r,20*r);camera.position.copy(center).add(new THREE.Vector3(0,0,4*r));camera.lookAt(center);draw();
 const nodes=[];
 model.traverseVisible(o=>nodes.push({name:o.name,type:o.type,mesh:!!o.isMesh,part_id:o.userData.part_id,world:o.getWorldPosition(new THREE.Vector3()).toArray()}));
 const checks={};
 for(const name of ['Sole','TwinDot_L','TwinDot_R','Hotspot'])checks[name]=nodes.filter(n=>n.name===name&&(name==='Hotspot'||n.mesh)).length;
 const sole=model.getObjectByName('Sole');
 function ray(x,y,o){
   const rc=new THREE.Raycaster(new THREE.Vector3(x,y,2),new THREE.Vector3(0,0,-1),0,4);
   return rc.intersectObject(o,false).map(f=>f.point.toArray());
 }
 const probes=[];
 const firstHits=(x,y)=>new THREE.Raycaster(new THREE.Vector3(x,y,2),new THREE.Vector3(0,0,-1),0,4).intersectObject(model,true).map(f=>({name:f.object.name,z:f.point.z}));
 let metrics=null;
 if(sole?.isMesh) {
   const b=new THREE.Box3().setFromObject(sole,true);
   for(const f of [0,.1,.25,.4,.6,.8,1.2]){
    const x=b.max.x*f;probes.push({x,y:0,hits:ray(x,0,sole)});
   }
   const zs=(x,y)=>ray(x,y,sole)[0]?.[2]??null;
   const border_z=zs(-.69,0);
   const center_z=zs(0,0);
   const groove_z=[-.18,0,.18].map(y=>zs(.34,y));
   const central_open=border_z!==null&&Math.abs(border_z-.11)<.00001&&center_z===null;
   const grooves=groove_z.filter(z=>z!==null&&Math.abs(z-.07)<.00001).length;
   const dots=checks.TwinDot_L+checks.TwinDot_R;
   const hotspot=checks.Hotspot===1;
   const extras=sole.userData.part_id==='sole-A';
   metrics={border_z,center_z,groove_z,central_open,grooves,dots,hotspot,extras,
     accepted:central_open&&grooves===3&&checks.TwinDot_L===1&&checks.TwinDot_R===1&&hotspot&&extras,
     scene_center:firstHits(0,0),scene_slot:firstHits(.34,0)};
 }
 return {loaded:true,empty:false,checks,metrics,soleId:sole?.userData.part_id??null,
  centerBlocked:probes.length?probes[0].hits.length>0:null,probes,
  visibleNodes:nodes,bounds:[box.min.toArray(),box.max.toArray()],
  calls:renderer.info.render.calls,triangles:renderer.info.render.triangles};
}
// Post-optimization inspection. Keep this check separate from the direct-name
// check above to record how parent wrappers affect an existing consumer.
window.post=()=>{
 const all=[]; model.traverseVisible(o=>all.push(o));
 const find=(name,part)=>{
   const named=all.filter(o=>o.name===name);
   const byExtras=all.filter(o=>o.userData.part_id===part);
   const root=byExtras.length===1?byExtras[0]:named.length===1?named[0]:null;
   const children=[];root?.traverseVisible(o=>{if(o.isMesh)children.push(o)});
   const mesh=children.length===1?children[0]:null;
   return {mesh,summary:{name,part,names:named.length,extras:byExtras.length,meshes:children.length,
     direct:named.length===1&&!!named[0]?.isMesh,resolved:!!mesh,strictId:!!mesh&&byExtras.length===1&&named.length===1&&root===named[0]}};
 };
 const parts=[find('Sole','sole-A'),find('TwinDot_L','dot0'),find('TwinDot_R','dot1')];
 const hs=all.filter(o=>o.name==='Hotspot'&&o.userData.kind==='action');
 const err=hs.length===1?hs[0].getWorldPosition(new THREE.Vector3()).distanceTo(new THREE.Vector3(-.39,0,.22)):null;
 const anchor=err!==null&&err<=1e-5;
 const ids=parts.every(p=>p.summary.strictId)&&anchor;
 const mesh=parts[0].mesh;
 const ray=(x,y,obj)=>new THREE.Raycaster(new THREE.Vector3(x,y,2),new THREE.Vector3(0,0,-1),0,4).intersectObject(obj,true)[0]?.point.z??null;
 const center=mesh?ray(0,0,mesh):null;
 const border=mesh?ray(-.69,0,mesh):null;
 const grooveZ=mesh?[-.18,0,.18].map(y=>ray(.34,y,mesh)):[];
 const measured=!!mesh&&border!==null&&grooveZ.every(z=>z!==null);
 const holes=[0,.04,.08,.12,.15].map(x=>({x,sceneZ:ray(x,0,model),soleZ:mesh?ray(x,0,mesh):null}));
 const localOpen=measured ? center===null&&holes.slice(0,3).every(h=>h.soleZ===null)&&holes.slice(3).every(h=>h.soleZ!==null) : null;
 const maxErr=measured?Math.max(Math.abs(border-.11),...grooveZ.map(z=>Math.abs(z-.07))):null;
 const depth=measured?grooveZ.map(z=>border-z):[];
 return {parts:parts.map(p=>p.summary),direct:parts.every(p=>p.summary.direct),ids,anchor,err,holes,center,border,grooveZ,depth,measured,
   localOpen,maxErr,strict:ids&&localOpen&&maxErr<=1e-5,scenario1mm:ids&&localOpen&&maxErr<=.001,
   triangles:renderer.info.render.triangles,calls:renderer.info.render.calls};
}
window.oblique=(shadow=false)=>{
 camera=new THREE.OrthographicCamera(-1.04,1.04,.693333,-.693333,.05,20);
 camera.position.set(1.35,2.85,4.25);camera.lookAt(0,0,0);
 if(shadow){
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=THREE.PCFShadowMap;
  light.position.set(1.6,4.8,2.5);
  light.castShadow=true;
  light.intensity=3.2;
  light.shadow.mapSize.set(2048,2048);
  Object.assign(light.shadow.camera,{top:1.3,bottom:-1.3,right:1.3,left:-1.3,near:.1,far:10});
  light.shadow.camera.updateProjectionMatrix();
  light.shadow.bias=-.00045;
  scene.traverse(o=>{if(o.isHemisphereLight)o.intensity=.95; if(o.isMesh){o.castShadow=true;o.receiveShadow=true}});
 }
 draw();
 return {camera:camera.position.toArray(),light:light.position.toArray(),intensity:light.intensity,shadow};
}
window.ready=true;
