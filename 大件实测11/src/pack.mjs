import fs from 'node:fs'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import validator from '../../web/node_modules/gltf-validator/index.js'
const root=fileURLToPath(new URL('../',import.meta.url)),out=path.join(root,'交付'),stage=path.join(root,'inspect')
const load=p=>fs.readFileSync(path.join(out,p))
const template=p=>fs.readFileSync(path.join(root,'src',p),'utf8')
const save=(p,s)=>fs.writeFileSync(path.join(out,p),s)
const parse=p=>JSON.parse(load('data/'+p+'.json')),main=parse('center'),alt=parse('alt'),orig=parse('run1')
const scenes=main.map((o,i)=>({...o,scan:i<2?parse(o.k+'-axischeck'):null,rawScan:i<2?parse(o.k+'-scan'):null,rawStats:orig[i].stats,otherStats:i<2?alt[i].stats:null}))
const models={},assets={},reports=[]
for(let f of fs.readdirSync(path.join(out,'models')).filter(s=>s.endsWith('.glb'))){
 const data=load('models/'+f),rep=await validator.validateBytes(new Uint8Array(data),{uri:f,maxIssues:20})
 reports.push(rep);models[f.slice(0,-4)]=data.toString('base64')
 if(rep.issues.numErrors||rep.issues.numWarnings)console.log(f,JSON.stringify(rep.issues).slice(0,240))
 const m=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)).toString())
 if(m.nodes.length!==1||m.meshes.length!==1||m.nodes[0].matrix||m.nodes[0].scale||m.nodes[0].rotation||m.nodes[0].translation||m.accessors[2].type!=='VEC3')throw Error('check GLB '+f)
}
if(reports.length!==31||reports.some(r=>r.issues.numErrors))throw Error('GLB issue')
save('data/glTF-check.json',JSON.stringify(reports,null,1))
console.log('Checked',reports.length,'GLBs. Warnings:',reports.reduce((q,r)=>q+r.issues.numWarnings,0))
const data='const ITEMS='+JSON.stringify(scenes)+',BONUS='+JSON.stringify(parse("bonus"))+',DIRECT='+JSON.stringify(parse('direct'))+',MODELS='+JSON.stringify(models)+';\n'+template('renderer.js')+'\n'
if(process.argv.includes('overview')){
 fs.writeFileSync(path.join(stage,'overview.html'),template('overview.html'))
 fs.writeFileSync(path.join(stage,'overview.js'),data)
}
if(process.argv.includes('viewer')){
 for(const p of ['views','rgb'])for(const f of fs.readdirSync(path.join(out,p)).filter(x=>x.endsWith('.png'))){
  if(p==='views'&&!/-(edge|z)\.png$/.test(f))continue
  assets[p+'/'+f]=load(p+'/'+f).toString('base64')
 }
 const s=template('viewer.html').replace('/*STYLE*/',()=>template('style.css')).replace('/*BUNDLE*/',()=>data+'const MEDIA='+JSON.stringify(assets)+',CSV="'+load('data/center.csv').toString('base64')+'",SCSV="'+load('data/direct.csv').toString('base64')+'",EXTRA="'+load('data/bonus.csv').toString('base64')+'";\n')
 save('打开大件对照.html',s);console.log('Standalone MB',(Buffer.byteLength(s)/1048576).toFixed(2))
}
