import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {existsSync,readFileSync,writeFileSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const root=fileURLToPath(new URL('../',import.meta.url)),out=path.join(root,'交付'),stage=path.join(root,'inspect')
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try {
 const p=await browser.newPage({offline:true,viewport:{width:1440,height:970},acceptDownloads:true})
 const errors=[],net=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message.slice(0,135))})
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))})
 p.on('request',r=>{if(r.url().startsWith('http'))net.push(r.url().slice(0,80))})
 await p.goto(pathToFileURL(path.join(out,'打开大件对照.html')).href,{timeout:90000})
 await p.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].filter(x=>x.src).map(x=>x.decode()))})
 assert(!errors.length)
 const cap=n=>p.screenshot({path:path.join(stage,n+'.png'),fullPage:true})
 const click=q=>p.locator(q).click({timeout:6000})
 await cap('desktop')
 await click('#original');assert(await p.locator('dialog').isVisible());await p.locator('#big').evaluate(e=>e.decode());assert.equal(await p.locator('#big').evaluate(e=>e.naturalWidth),1749);await click('#close')
 async function check(q,file){
  const [dl]=await Promise.all([p.waitForEvent('download',{timeout:6000}),click(q)])
  const sha=f=>createHash('sha256').update(readFileSync(f)).digest('hex')
  assert.equal(sha(await dl.path()),sha(path.join(out,file)))
 }
 await check('#linkW','models/lucy-W.glb');await check('#raw','rgb/lucy-0000.png');await check('#csv','data/center.csv')
 const sig=()=>p.evaluate(()=>$('cC').toDataURL().slice(-14000))
 const start=await sig(),b=await p.locator('#cB').boundingBox()
 await p.mouse.move(b.x+45,b.y+90);await p.mouse.down();await p.mouse.move(b.x+165,b.y+35,{steps:6});await p.mouse.up()
 assert.notEqual(await sig(),start);await click('#home');assert.equal(await sig(),start)
 await click('[data-o="1"]');await click('[data-i="3"]');await click('[data-m="color"]')
 await click('[data-j="1"]');await click('[data-m="z"]');await click('[data-i="4"]')
 await check('#csv','data/bonus.csv');await click('[data-m="edge"]');await click('[data-j="3"]');await cap('bonus')
 await click('[data-o="2"]');await click('[data-i="2"]');await click('[data-m="clay"]');await check('#linkV','models/drill-V.glb')
 await click('[data-o="0"]');await click('[data-i="5"]');await check('#linkS','models/lucy-S.glb');await check('#csv','data/direct.csv')
 await click('[data-m="z"]');await p.evaluate(async()=>await Promise.all([...document.images].filter(x=>x.src).map(x=>x.decode())));await click('[data-o="1"]');await click('[data-m="clay"]');await cap('structured')
 await click('[data-o="0"]');await click('[data-i="0"]')
 const widths={}
 for(const width of [1250,1020,820,560,390,360]){
  await p.setViewportSize({width,height:840})
  widths[width]=await p.evaluate(()=>({w:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('h3,.measure')].filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.innerText)}))
  if(width===390)await cap('mobile')
 }
 console.log(JSON.stringify(widths))
 const refs={}
 for(const f of ['center','bonus','direct']){
  for(const it of JSON.parse(readFileSync(path.join(out,'data',f+'.json'),'utf8')))for(const shot of it.shots)for(const a of it.arms){
   if(f==='direct'&&a!=='S')continue
   const n=(f==='direct'?'direct-':'')+shot.tag+'-'+a+'-base.png';refs[n]=readFileSync(path.join(out,'views',n)).toString('base64')
  }
 }
 const results=await p.evaluate(async ref=>{
  const r=[],rc=document.createElement('canvas'),canvas=document.createElement('canvas')
  rc.width=640;rc.height=480;const ctx=rc.getContext('2d',{willReadFrequently:true})
  for(const it of [...ITEMS,...BONUS,...DIRECT])for(let j=0;j<6;j++)for(const a of it.arms){
   if(DIRECT.includes(it)&&a!=='S')continue
   const key=(a==='S'?'direct-':'')+it.shots[j].tag+'-'+a+'-base.png',img=new Image();img.src='data:image/png;base64,'+ref[key];await img.decode()
   ctx.clearRect(0,0,640,480);ctx.drawImage(img,0,0)
   renderGLB(canvas,it,a,j,[320,320,640],'color',0,0,640)
   const pred=canvas.getContext('2d').getImageData(0,0,640,480).data,target=ctx.getImageData(0,0,640,480).data
   let union=0,inter=0,rgb=0
   for(let i=0;i<target.length;i+=4){
    if(pred[i+3]||target[i+3])union++
    if(pred[i+3]&&target[i+3]){inter++;for(let q=0;q<3;q++)rgb+=Math.abs(pred[i+q]-target[i+q])}
   }
   r.push({key,iou:inter/union,rgb:rgb/(inter*3)})
  }
  return r
 },refs)
 const stats={errors,net,widths,views:results.length,min_iou:Math.min(...results.map(x=>x.iou)),max_channel_mae:Math.max(...results.map(x=>x.rgb)),results}
 console.log('checks',stats.views,stats.min_iou,stats.max_channel_mae,errors,net)
 writeFileSync(path.join(out,'data/viewer-test.json'),JSON.stringify(stats,null,1))
 assert.equal(stats.views,234);assert(stats.min_iou>.995&&stats.max_channel_mae<1);assert.equal(errors.length+net.length,0)
 for(const [w,v] of Object.entries(widths)){assert.equal(v.w,+w);assert.equal(v.overflow.length,0)}
}finally{await browser.close()}
