import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {existsSync,readFileSync,writeFileSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const root=fileURLToPath(new URL('../',import.meta.url)),out=path.join(root,'交付'),stage=path.join(root,'inspect')
const b=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
 const p=await b.newPage({offline:true,viewport:{width:1440,height:990},acceptDownloads:true})
 const errors=[],net=[]
 p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,140))})
 p.on('request',req=>{if(req.url().startsWith('http'))net.push(req.url().slice(0,90))})
 await p.goto(pathToFileURL(path.join(out,'打开实拍对照.html')).href,{timeout:60000})
 await p.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].filter(img=>img.src).map(img=>img.decode()))})
 if(errors.length)throw Error(errors.join(' '))
 const cap=async name=>{await p.screenshot({path:path.join(stage,name+'.png'),fullPage:true})}
 const click=async q=>p.locator(q).click({timeout:4000})
 await cap('viewer')
 await click('#original');assert(await p.locator('dialog').isVisible());assert.equal(await p.locator('#big').evaluate(e=>e.naturalWidth),640);await click('#close')
 const testDownload=async(q,path2)=>{
  const [dl]=await Promise.all([p.waitForEvent('download',{timeout:5000}),click(q)])
  const hash=p=>createHash('sha256').update(readFileSync(p)).digest('hex')
  assert.equal(hash(await dl.path()),hash(path.join(out,path2)))
 }
 await testDownload('#linkC','models/cat-C.glb');await testDownload('#raw','rgb/cat-000392.png');await testDownload('#csv','data/per_view.csv')
 const data=()=>p.evaluate(()=>document.getElementById('canvasC').toDataURL().slice(-8000))
 const before=await data(),r=await p.locator('#canvasB').boundingBox()
 await p.mouse.move(r.x+20,r.y+110);await p.mouse.down();await p.mouse.move(r.x+175,r.y+98,{steps:5});await p.mouse.up()
 assert.notEqual(await data(),before);await click('#home');assert.equal(await data(),before)
 await click('#cal');assert.equal(await p.locator('#cards article').count(),5)
 await click('[data-o="2"]');await click('[data-m="edge"]');await click('[data-j="2"]');await cap('edge')
 await click('[data-m="clay"]');await click('[data-s="1"]');await p.keyboard.press('ArrowRight');assert.equal(await p.evaluate(()=>index),3)
 await click('[data-i="1"]');await click('[data-o="1"]');await click('[data-m="z"]');await click('[data-j="4"]');await cap('extra')
 await testDownload('#linkD','models/duck-D.glb');await testDownload('#csv','data/extra.csv')
 await click('[data-m="color"]');await click('[data-i="0"]');await click('#cal')
 const widths={}
 for(let width of [1152,990,820,576,390,360]){
  await p.setViewportSize({width,height:840})
  const v=await p.evaluate(()=>({w:document.documentElement.scrollWidth,o:[...document.querySelectorAll('h3,.measure')].filter(x=>x.scrollWidth>x.clientWidth+1).map(e=>e.textContent)}))
  widths[width]=v;if(width===390)await cap('mobile')
 }
 console.log('layouts',JSON.stringify(widths))
 const ref={}
 for(const file of ['results','extra']){
  const d=JSON.parse(readFileSync(path.join(out,'data',file+'.json')))
  for(const i of d.items)for(const f of i.shots)for(const a of Object.keys(f.metrics)){
   const tag=f.tag+'-'+a+'.png'
   ref[tag]=readFileSync(path.join(out,'views',tag)).toString('base64')
  }
 }
 const results=await p.evaluate(async(ref)=>{
  let stats=[]
  const canvas=document.createElement('canvas'),rc=document.createElement('canvas')
  rc.width=640;rc.height=480
  const ctx=rc.getContext('2d',{willReadFrequently:true})
  for(const d of [MAIN,SUPP])for(const it of d.items)for(let j=0;j<6;j++)for(const a of Object.keys(it.stats)){
   const f=it.shots[j],key=f.tag+'-'+a+'.png'
   const img=new Image();img.src='data:image/png;base64,'+ref[key];await img.decode()
   ctx.clearRect(0,0,640,480);ctx.drawImage(img,0,0)
   renderGLB(canvas,it,a,j,[320,320,640],'color',0,0,640)
   const pred=canvas.getContext('2d').getImageData(0,0,640,480).data,target=ctx.getImageData(0,0,640,480).data
   let union=0,inter=0,rgb=0
   for(let i=0;i<target.length;i+=4){
    if(pred[i+3]||target[i+3])union++
    if(pred[i+3]&&target[i+3]){inter++;for(let q=0;q<3;q++)rgb+=Math.abs(pred[i+q]-target[i+q])}
   }
   stats.push({key,iou:inter/union,rgb:rgb/(inter*3)})
  }
  return stats
 },ref)
 const stats={errors,net,widths,views:results.length,min_iou:Math.min(...results.map(x=>x.iou)),max_channel_mae:Math.max(...results.map(x=>x.rgb)),results}
 console.log('Projection',stats.views,stats.min_iou,stats.max_channel_mae,errors,net)
 writeFileSync(path.join(out,'data/viewer-test.json'),JSON.stringify(stats,null,1))
 assert.equal(stats.views,126);assert(stats.min_iou>.995&&stats.max_channel_mae<1);assert.equal(errors.length+net.length,0)
 for(const [width,value] of Object.entries(widths)){assert.equal(value.w,+width);assert.equal(value.o.length,0)}
}finally{await b.close()}
