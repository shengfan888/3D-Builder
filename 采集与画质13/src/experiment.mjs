// Numeric benchmark only. Unchanged sources. Buffers in a separate local working directory for metric calculation.
import {createRequire} from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import crypto from 'node:crypto'
import assert from 'node:assert/strict'
const require=createRequire(import.meta.url),ort=require('../runtime/node_modules/onnxruntime-node')
const sharp=require('../../web/node_modules/sharp')
const root=fileURLToPath(new URL('../',import.meta.url)),cache=path.join(root,'cache')
const examples=JSON.parse(fs.readFileSync(path.join(cache,'index.json'),'utf8'))
const digest=b=>crypto.createHash('sha256').update(b).digest('hex')
const models=JSON.parse(fs.readFileSync(path.join(root,'models','info.json'),'utf8'))
const engines=[]
for(const info of models){
 const b=fs.readFileSync(path.join(root,'models',path.basename(info.rfilename)))
 assert.equal(digest(b),info.lfs.sha256)
 engines.push(await ort.InferenceSession.create(b,{executionProviders:['cpu'],intraOpNumThreads:3,interOpNumThreads:1}))
}
sharp.concurrency(2);sharp.cache(false)
const raw=n=>({raw:{width:n,height:n,channels:3}})
async function infer(b,n,eng){
 const count=n*n,arr=new Float32Array(3*count)
 for(let i=0;i<count;i++)for(let c=0;c<3;c++)arr[i+c*count]=b[3*i+c]/255
 const o=(await eng.run({[eng.inputNames[0]]:new ort.Tensor('float32',arr,[1,3,n,n])}))[eng.outputNames[0]]
 assert.deepEqual(o.dims,[1,3,4*n,4*n])
 const out=Buffer.alloc(count*48)
 for(let i=0;i<count*16;i++)for(let c=0;c<3;c++)out[3*i+c]=Math.max(0,Math.min(255,Math.round(o.data[i+c*count*16]*255)))
 return out
}
for(const [i,m] of examples.entries()){
 const b=fs.readFileSync(m.path)
 assert.equal(digest(b),m.hash)
 const d=m.size,n=d/4,personal=m.x!==undefined
 const orig=personal?await sharp(b).extract({left:m.x-d/2,top:m.y-d/2,width:d,height:d}).removeAlpha().raw().toBuffer():b
 assert.equal(orig.length,d*d*3)
 const key=path.join(cache,m.id)
 if(personal)fs.writeFileSync(key+'.rgb',orig)
 const low=await sharp(orig,raw(d)).resize(n,n,{kernel:'lanczos3'}).raw().toBuffer()
 for(const cond of (personal?['scale','jpeg']:['jpeg'])){
  const name=key+'-'+cond
  if(fs.existsSync(name+'.scores'))continue
  const obs=cond==='scale'?low:await sharp(await sharp(low,raw(n)).jpeg({quality:55,chromaSubsampling:'4:2:0'}).toBuffer()).raw().toBuffer()
  const bic=await sharp(obs,raw(n)).resize(d,d,{kernel:'cubic'}).raw().toBuffer()
  const edge=await sharp(bic,raw(d)).sharpen({sigma:1.35,m1:0.5,m2:1.2,x1:2,y2:8,y3:8}).raw().toBuffer()
  const result=[bic,edge]
  for(const eng of engines)result.push(await infer(obs,n,eng))
  assert(result.every(v=>v.length===orig.length))
  fs.writeFileSync(name+'.scores',Buffer.concat(result))
 }
 if((i+1)%12===0)console.log(i+1,m.id)
}
for(const eng of engines)await eng.release()
fs.writeFileSync(path.join(root,'结果','bench.json'),JSON.stringify({sharp:sharp.versions.sharp,onnx:ort.env.versions,models,conditions:['scale','jpeg'],order:['cubic','unsharp','general','wdn'],cases:examples.length},null,1))
