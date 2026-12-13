// Run in ../web. Specific 1 mesh test. No tokens, web assets or scripts from outside.
import {inBrowser} from '../../web/browser.mjs';
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const req=createRequire(resolve('package.json')),validate=req('gltf-validator').validateBytes;
const H=dirname(fileURLToPath(import.meta.url)),root=resolve(H,process.argv[2]);
if(dirname(root)!==H)throw Error('new output folder under handoff required');
mkdirSync(root);
const src=read(join(H,'trial4/external_baseline.glb'));
const head=src.readUInt32LE(12), bin=src.subarray(20+head),ext='KHR_materials_variants';
const filename=n=>join(root,n+'.glb');
const names=[];
for(const kind of ['ordinary','optional','required','wrong','duplicate']){
 const j=JSON.parse(src.subarray(20,20+head));
 if(kind!=='ordinary'){
  j.extensionsUsed=[ext];if(kind==='required')j.extensionsRequired=[ext];
  j.extensions={[ext]:{variants:[{name:'Mint'},...(kind==='duplicate'?[{name:'Mint'}]:[])]}};
  j.materials.push({name:'Green',doubleSided:true,pbrMetallicRoughness:{baseColorFactor:[0,1,0,1],metallicFactor:0}});
  j.meshes[0].primitives[0].extensions={[ext]:{mappings:[{material:kind==='wrong'?0:1,variants:[0]}]}};
 }
 const raw=Buffer.from(JSON.stringify(j)), l=4*Math.ceil(raw.length/4);
 const b=Buffer.alloc(20+l+bin.length,32);src.copy(b,0,0,20);b.writeUInt32LE(b.length,8);b.writeUInt32LE(l,12);raw.copy(b,20);bin.copy(b,20+l);
 write(filename(kind),b);names.push(kind);
}
for(const [name,args] of [['default',[]],['protected',['-ke','-km','-kn','-cc']]]){
 const cmd=['node_modules/gltfpack/cli.js','-i',filename('optional'),'-o',filename(name),...args];
 const p=spawnSync(process.execPath,cmd,{encoding:'utf8'});console.log(cmd,p.status,p.stdout,p.stderr);
 if(p.status===0)names.push(name);
}
let rows=[];
await inBrowser(names.map(filename),async(page,env)=>{
 for(const [i,name] of names.entries()){
  const b=read(filename(name)), val=await validate(new Uint8Array(b));
  let warnings=[];
  const logger=m=>{if(m.type()==='warning'&&m.text().includes('Unknown extension'))warnings.push(m.text())};
  page.on('console',logger);
  let r;
  try{r=await page.evaluate(async({i,ext})=>{
   const T=await import('three'),{GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
   const {MeshoptDecoder}=await import('/node_modules/three/examples/jsm/libs/meshopt_decoder.module.js');
   const {scene,parser}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/'+i+'.glb');
   let mesh;scene.traverse(o=>{if(o.isMesh)mesh=o});
   const cam=new T.OrthographicCamera(-.55,.55,.55,-.55,.1,10);
   cam.position.set(0,2,0);cam.up.set(0,0,-1);cam.lookAt(0,0,0);
   const rend=new T.WebGLRenderer({preserveDrawingBuffer:true});rend.setSize(64,64);
   function pixel(){
    const m=mesh.material;mesh.material=new T.MeshBasicMaterial({map:m.map,color:m.color});rend.render(scene,cam);
    mesh.material.dispose();mesh.material=m;
    const gl=rend.getContext(),p=new Uint8Array(4);gl.readPixels(32,32,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);
    return [...p].slice(0,3).join(',');
   }
   const original=mesh.material, base=pixel();
   const list=parser.json.extensions?.[ext]?.variants??[],choices=list.map(v=>v.name);
   const maps=mesh.userData.gltfExtensions?.[ext]?.mappings??[];
   const selected=choices.indexOf('Mint'), matched=maps.filter(m=>m.variants.includes(selected));
   const unique=choices.filter(n=>n==='Mint').length===1&&matched.length===1;
   if(unique){mesh.material=await parser.getDependency('material',matched[0].material);parser.assignFinalMaterial(mesh)}
   const active=pixel();mesh.material=original;const restore=pixel();
   rend.dispose();rend.forceContextLoss();
   return {base,choices,maps,unique,active,restore,pass:unique&&base==='255,0,0'&&active==='0,255,0'&&restore===base};
  },{i,ext});}catch(e){r={error:String(e),pass:false}}
  page.off('console',logger);
  const row={name,sha:createHash('sha256').update(b).digest('hex'),errors:val.issues.numErrors,messages:val.issues.messages,warnings,...r};
  rows.push(row);console.log(name,row.errors,warnings.length,r.choices,r.active,r.pass,r.error);
 }
 write(join(root,'result.json'),JSON.stringify({env,rows},null,2));
});
