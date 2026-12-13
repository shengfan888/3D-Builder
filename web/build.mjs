import { Document, Accessor, NodeIO } from '@gltf-transform/core';
import { prune } from '@gltf-transform/functions';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { spawnSync } from 'node:child_process';
import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';
import validator from 'gltf-validator';

const io = new NodeIO();
export const hash = bytes => createHash('sha256').update(bytes).digest('hex');
export const json = (file,value) => writeFileSync(file, JSON.stringify(value,null,2)+'\n');

async function fixture(path, offset=false) {
  const doc=new Document(), buffer=doc.createBuffer(), scene=doc.createScene('Display');
  doc.getRoot().setDefaultScene(scene);
  function box(name,w,h,d,r,color) {
    const geo=new RoundedBoxGeometry(w,h,d,4,r);
    const p=doc.createPrimitive();
    for(const key of ['position','normal']) {
      const a=doc.createAccessor().setType(Accessor.Type.VEC3).setBuffer(buffer)
          .setArray(geo.getAttribute(key).array);
      p.setAttribute(key.toUpperCase(),a);
    }
    p.setMaterial(doc.createMaterial(name).setBaseColorFactor([...color,1])
        .setMetallicFactor(0).setRoughnessFactor(.68));
    return doc.createMesh(name).addPrimitive(p);
  }
  const shell=box('Outer',1.72,2.36,.6,.14,[.19,.26,.32]);
  const panel=box('Paint',1.52,2.02,.18,.07,[.05,.64,.56]);
  const pull=box('Trim',.085,.48,.115,.036,[.86,.55,.20]);
  for(const [id,x] of [['A',-1.1],['B',1.1]]) {
    const root=doc.createNode('Unit_'+id).setTranslation([x,0,0]).setExtras({unitId:id});
    scene.addChild(root);
    root.addChild(doc.createNode('Shell_'+id).setMesh(shell));
    const door=doc.createNode('Door_'+id).setMesh(panel)
        .setTranslation([0,0,.36]).setExtras({partId:'door-'+id});
    root.addChild(door);
    door.addChild(doc.createNode('Pull_'+id).setTranslation([.55,0,.12]).setMesh(pull));
    door.addChild(doc.createNode('Hotspot_'+id).setExtras({hotspotId:'pick-'+id})
        .setTranslation([offset && id==='A'?.32:0,0,.10]));
  }
  await io.write(path,doc);
}

export async function analyze(file) {
  const bytes=readFileSync(file);
  const js=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString('utf8').trimEnd());
  const report=await validator.validateBytes(new Uint8Array(bytes),{uri:file,maxIssues:1000});
  return {file,hash:hash(bytes),bytes:bytes.length,gzip:gzipSync(bytes,{level:9}).length,
   nodes:js.nodes?.length||0,meshes:js.meshes?.length||0,required:js.extensionsRequired||[],
   names:js.nodes?.map(n=>n.name||'')||[], extras:js.nodes?.filter(n=>n.extras).map(n=>n.extras)||[],
   validator:report};
}

export async function build() {
  for(const d of ['assets','reports','screens','logs'])mkdirSync(d,{recursive:true});
  await fixture('assets/source.glb'); await fixture('assets/offset.glb',true);
  const recipes=[];
  function add(name,from='source',command=[]) {recipes.push({name,from,command});}
  add('source',null); add('offset',null);
  for(const [name,option] of [['prune',{}],['leaves',{keepLeaves:true}],['extras',{keepExtras:true}]]) {
    const doc=await io.read('assets/source.glb');await doc.transform(prune(option));await io.write('assets/'+name+'.glb',doc);
    add(name,'source',['prune',option]);
  }
  const safe=['-kn','-ke','-km'];
  for(const [name,from,opt] of [
    ['pack','source',[]],['names','source',['-kn']],['metadata','source',['-ke']],
    ['protected','source',safe],['prune_pack','prune',safe],['leaves_pack','leaves',safe],
    ['compressed','source',[...safe,'-cc']],['instanced','source',['-mi','-ke']],
    ['instanced_safe','source',[...safe,'-mi']],['merged','source',['-mm']],
  ]) {
    const args=['node_modules/gltfpack/cli.js','-i','assets/'+from+'.glb','-o','assets/'+name+'.glb',...opt,'-v'];
    console.log('node '+args.join(' '));
    const result=spawnSync(process.execPath,args,{encoding:'utf8'});
    console.log(result.stdout,result.stderr);
    if(result.status!==0)throw Error(name+' exit '+result.status);
    add(name,from,opt);
  }
  for(const rec of recipes) {
    const meta=await analyze('assets/'+rec.name+'.glb');
    json('reports/'+rec.name+'.json',{...rec,...meta});
    Object.assign(rec,{hash:meta.hash,bytes:meta.bytes,gzip:meta.gzip,nodes:meta.nodes,errors:meta.validator.issues.numErrors,
      warnings:meta.validator.issues.numWarnings,unsupported:meta.validator.issues.messages.filter(m=>m.code==='UNSUPPORTED_EXTENSION').map(m=>m.message),
      required:meta.required});
  }
  json('reports/recipes.json',recipes);return recipes;
}
if(process.argv[1]?.endsWith('build.mjs')) await build();
