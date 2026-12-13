// One fixed word, many poses. All variants use identical pre-annotated windows and OCR. Never feed expected text to recognizer.
import {createRequire} from 'node:module'
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const require=createRequire(import.meta.url),ort=require('../runtime/node_modules/onnxruntime-node'),sharp=require('../../web/node_modules/sharp')
const root=fileURLToPath(new URL('../',import.meta.url))
const opt={executionProviders:['cpu'],intraOpNumThreads:3,interOpNumThreads:1}
const make=async (f,h)=>{const b=fs.readFileSync(path.join(root,'models',f));assert.equal(crypto.createHash('sha256').update(b).digest('hex'),h);return ort.InferenceSession.create(b,opt)}
const info=JSON.parse(fs.readFileSync(path.join(root,'models/english.json')))
const rec=await make('english.onnx',info.sha),chars=['',...info.metadata.character.split('\n').slice(0,-1),' ']
assert.equal(chars.length,97)
const sr=await Promise.all(JSON.parse(fs.readFileSync(path.join(root,'models/info.json'))).map(x=>make(path.basename(x.rfilename),x.lfs.sha256)))
const frames=JSON.parse(fs.readFileSync(path.join(root,'../大件实测11/lm/source/test/000008/split.json'))).fit
const data=[[4,168,58,30,9,-9],[5,166,80,28,9,10],[6,200,91,27,9,31],[7,153,73,29,10,22],[12,162,87,26,10,-17],[13,217,49,31,10,1],[14,161,54,33,10,-6],[15,175,47,33,10,6],[16,135,85,27,10,-19],[17,122,86,25,9,-21],[22,199,80,32,10,17],[23,158,82,34,10,-13],[27,175,117,31,10,-34],[28,184,98,34,10,-15],[29,149,98,32,10,-3],[30,99,111,28,10,-6]]
async function infer(s,im,w,h){
 const x=new ort.Tensor('float32',im,[1,3,h,w])
 return (await s.run({[s.inputNames[0]]:x}))[s.outputNames[0]]
}
const size=112
function sample(t,pts,red) {
 const w=t.dims[3],a=t.data
 const values=[]
 for(const [u,v] of pts){
  const x=(u+.5)*w/size-.5,y=(v+.5)*w/size-.5,i=Math.floor(x),j=Math.floor(y),f=x-i,g=y-j,p=j*w+i
  assert(i>=0&&i<w-1&&j>=0&&j<w-1)
  const b=[0,1,2].map(c=>{let k=p+c*w*w;return ((1-f)*a[k]+f*a[k+1])*(1-g)+((1-f)*a[k+w]+f*a[k+1+w])*g})
  values.push(b)
 }
 let rr=values.map(v=>v[0]-v[1]),ord=rr.slice().sort((a,b)=>a-b),lo=ord[Math.floor(ord.length*.15)],hi=ord[Math.floor(ord.length*.95)]
 const input=new Float32Array(3*320*48)
 for(let i=0;i<values.length;i++){
  const idx=Math.floor(i/(pts.length/48))*320+i%(pts.length/48) 
  for(let c=0;c<3;c++)input[idx+c*320*48]=2*Math.min(1,Math.max(0,red?1-(rr[i]-lo)/Math.max(.01,hi-lo):values[i][2-c]))-1
 }
 return input
}
async function read(t,pts,red){
 const o=await infer(rec,sample(t,pts,red),320,48),a=o.data
 let prev=-1,word=''
 for(let i=0;i<a.length;i+=97){
  let j=0;for(let k=1;k<97;k++)if(a[i+k]>a[i+j])j=k
  if(j&&j!==prev)word+=chars[j]
  prev=j
 }
 return word.trim()
}
let rows=[]
for(const [idx,x,y,w,h,deg] of data){
 const file=frames[idx],png=path.join(root,'../大件实测11/lm/fit/drill/rgb',String(file).padStart(6,'0')+'.png')
 const b=await sharp(png).extract({left:x*2-size/2,top:y*2-size/2,width:size,height:size}).raw().toBuffer()
 const ar=new Float32Array(3*size*size)
 for(let i=0;i<ar.length;i++)ar[i]=b[(i%(size*size))*3+Math.floor(i/(size*size))]/255
 const orig=new ort.Tensor('float32',ar,[1,3,size,size])
 let pts=[];const phi=deg*Math.PI/180,c=Math.cos(phi),s=Math.sin(phi),n=Math.round(w/h*48)
 for(let j=0;j<48;j++)for(let i=0;i<n;i++){
  const u=((i+.5)/n-.5)*2*w,v=((j+.5)/48-.5)*2*h
  pts.push([size/2-.5+u*c-v*s,size/2-.5+u*s+v*c])
 }
 const r={file,idx,halfResolutionBox:[x,y,w,h,deg]}
 // Diagnostic only. Keep the same annotated letter window and OCR sampler,
 // and vary how much native resolution reaches it before the 48px readout.
 for(const divisor of [2,4]){
  const d=size/divisor,low=await sharp(b,{raw:{width:size,height:size,channels:3}}).resize(d,d,{kernel:'lanczos3'}).raw().toBuffer()
  const v=new Float32Array(3*d*d)
  for(let i=0;i<v.length;i++)v[i]=low[(i%(d*d))*3+Math.floor(i/(d*d))]/255
  r['scaled_'+divisor]=await read(new ort.Tensor('float32',v,[1,3,d,d]),pts,false)
 }
 for(const [m,t] of [['source',orig],['general',await infer(sr[0],ar,size,size)],['wdn',await infer(sr[1],ar,size,size)]]){
  r[m]=await read(t,pts,false);r[m+'_red']=await read(t,pts,true)
 }
 rows.push(r);console.log(file,...Object.values(r).slice(3).map(x=>JSON.stringify(x)))
}
const scores={}
for(const key of Object.keys(rows[0]).slice(3)) scores[key]=rows.filter(r=>r[key].toUpperCase()==='BOSCH').length
const vote3={}
for(const key of ['source','scaled_2','scaled_4','general','wdn']){
 const totals=vote3[key]={correct:0,wrong:0,undecided:0}
 for(let i=0;i<rows.length;i++)for(let j=i+1;j<rows.length;j++)for(let k=j+1;k<rows.length;k++){
  const words=[i,j,k].map(t=>rows[t][key].toUpperCase())
  const ans=words.find((word,i)=>word&&words.indexOf(word)<i)
  totals[!ans?'undecided':ans==='BOSCH'?'correct':'wrong']++
 }
}
console.log(scores)
console.log(vote3)
fs.writeFileSync(path.join(root,'结果','小字识别.json'),JSON.stringify({url:info.url,sha:info.sha,scores,vote3,rows},null,1))
for(const s of [rec,...sr])await s.release()
