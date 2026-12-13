import fs from 'node:fs'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import validator from '../../web/node_modules/gltf-validator/index.js'
const base=fileURLToPath(new URL('../',import.meta.url)),out=path.join(base,'交付'),stage=path.join(base,'inspect')
const get=p=>fs.readFileSync(path.join(out,p))
const read=p=>fs.readFileSync(path.join(base,'src',p),'utf8')
const save=(p,s)=>fs.writeFileSync(path.join(out,p),s)
const main=JSON.parse(get('data/results.json')),extra=JSON.parse(get('data/extra.json'))
const models={},assets={},reports=[]
for(let f of fs.readdirSync(path.join(out,'models')).filter(s=>s.endsWith('.glb'))){
 const data=get('models/'+f),rep=await validator.validateBytes(new Uint8Array(data),{uri:f,maxIssues:25})
 reports.push(rep);models[f.slice(0,-4)]=data.toString('base64')
 if(rep.issues.numErrors||rep.issues.numWarnings)console.log(f,JSON.stringify(rep.issues).slice(0,350))
 const m=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)).toString())
 if(m.nodes.length!==1||m.meshes.length!==1||m.nodes[0].matrix||m.nodes[0].scale||m.nodes[0].rotation||m.nodes[0].translation||m.accessors[2].type!=='VEC3')throw Error('unexpected GLB '+f)
}
if(reports.length!==15||reports.some(r=>r.issues.numErrors))throw Error('GLB issue')
save('data/gltf-validation.json',JSON.stringify(reports,null,1))
console.log('Checked',reports.length,'GLBs. Warnings:',reports.reduce((q,r)=>q+r.issues.numWarnings,0))
const data='const MAIN='+JSON.stringify(main)+',SUPP='+JSON.stringify(extra)+',MODELS='+JSON.stringify(models)+';\n'+read('renderer.js')+'\n'
if(process.argv.includes('overview')){
 fs.writeFileSync(path.join(stage,'overview.html'),read('overview.html').replace('src="data/overview.js"','src="overview.js"').replaceAll("'rgb/","'../交付/rgb/").replaceAll("'views/","'../交付/views/"))
 fs.writeFileSync(path.join(stage,'overview.js'),data+'const DETAIL='+get('data/eye.json').toString()+';')
}
if(process.argv.includes('viewer')){
 for(const p of ['views','rgb']){
  for(const f of fs.readdirSync(path.join(out,p)).filter(x=>x.endsWith('.png'))){
   if(p==='views'&&!/-(edge|z|gain)\.png$/.test(f))continue
   assets[p+'/'+f]='data:image/png;base64,'+get(p+'/'+f).toString('base64')
  }
 }
 for(const file of ['per_view.csv','extra.csv'])assets[file]='data:text/csv;base64,'+get('data/'+file).toString('base64')
 const s=read('viewer.html').replace('/*BUNDLE*/',()=>data+'const ASSETS='+JSON.stringify(assets)+';\n')
 save('打开实拍对照.html',s);console.log('Standalone MB',(Buffer.byteLength(s)/1048576).toFixed(2))
}
