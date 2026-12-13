import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const base=fileURLToPath(new URL('../',import.meta.url)),tmp=path.join(base,'检查')
fs.mkdirSync(tmp,{recursive:true})
const file=pathToFileURL(process.argv[2]||path.join(base,'取景与随拍归档.html')).href
const images=path.join(base,'../通用取景15/画面/近物')
const jpg=n=>fs.readFileSync(path.join(images,n+'.jpg'))
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),chromiumSandbox:true,headless:true})
const screenshots=false
const failed=[],network=[],dimensions=[[320,568],[360,640],[375,667],[390,844],[430,932],[768,1024],[844,390],[568,320],[1024,768],[1440,900],[820,900],[1280,720],[360,780],[812,375]]
const hash=b=>createHash('sha256').update(b).digest('hex')
const report={browser:browser.version(),dimensions,checks:[],http:network,errors:failed}
try{
 const p=await browser.newPage({offline:true,hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce',acceptDownloads:true})
 p.setDefaultTimeout(4500)
 p.on('pageerror',e=>failed.push(e.message))
 p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith('https://archive.test/fixture'))network.push(r.url().slice(0,80))})
 const snap=async n=>{if(!screenshots)return;await p.waitForTimeout(120);await p.screenshot({path:path.join(tmp,n+'.png')})}
 const tap=s=>p.locator(s).tap(),read=s=>p.locator(s).textContent()
 const load=(link=file)=>p.goto(link+"#practice"),resize=(w,h)=>p.setViewportSize({width:w,height:h})
 const sample=(buff,name='IMG_0042.JPG',mimeType='image/jpeg')=>({buffer:buff,name,mimeType})
 const a=sample(jpg('arch0')),b=sample(jpg('arch1')),c=sample(jpg('arch2'))
 const small=[a,b,c,a]
 const pick=async(list,btn='#batchOpen')=>{
   const [fc]=await Promise.all([p.waitForEvent('filechooser'),tap(btn)])
   assert(fc.isMultiple());await fc.setFiles(list)
   await p.locator('#batchSelected').waitFor({state:'visible'})
 }
 const sizes=async(isOpen)=>{
  for(let [w,h] of dimensions){
   await resize(w,h)
   const violations=await p.evaluate(isOpen=>{
     let bad=[]
     const r=n=>n.getBoundingClientRect()
     const bs=[...document.querySelectorAll(isOpen?'dialog button':'header button,main button')].filter(n=>n.clientWidth&&n.clientHeight)
     for(let n of bs){
       const q=r(n)
       if(q.width<43.9||q.height<43.9)bad.push('touch '+n.id)
       if(q.left<-.1||q.right>innerWidth+.1)bad.push('off '+n.id)
       for(const o of bs.filter(m=>n!==m)){
         const u=r(o)
         if(Math.min(u.right,q.right)-Math.max(u.left,q.left)>.5&&Math.min(u.bottom,q.bottom)-Math.max(u.top,q.top)>.5)bad.push('hit '+n.id+' '+o.id)
       }
     }
     if(document.body.scrollWidth>innerWidth||document.querySelector('dialog').scrollWidth>document.querySelector('dialog').clientWidth+1)bad.push('overflow')
     if(!isOpen&&r(document.querySelector('#next')).bottom>innerHeight+1)bad.push('action hidden')
     if(!isOpen&&r(document.querySelector('header')).height>96)bad.push('header wraps')
     return bad
   },isOpen)
   if(violations.length)failed.push({w,h,isOpen,violations})
   if([390,320,1440].includes(w))await snap((isOpen?'preview-':'home-')+w)
  }
  await resize(390,844)
 }
 // Force the browser-only path even on a device that has a native share sheet.
 await p.addInitScript(()=>{Object.defineProperty(window,'showDirectoryPicker',{configurable:true,value:undefined})})
 await load();await p.evaluate(()=>{Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>false})})
 await sizes(false)
 await tap('#next');await pick(small);assert.equal(await read('#btTotal'),'已选 4 个文件')
 assert.match(await read('#btFirst'),/^\d{8}_\d{6}_001.JPG$/)
 await p.fill('#batchName','窗边摆件');await sizes(true)
 const stamp=(await read('#btFirst')).slice(-23,-8)
 assert.match(stamp,/^\d{8}_\d{6}$/)
 const download=async (selector,n,items)=>{
  const [x]=await Promise.all([p.waitForEvent('download',{timeout:16000}),tap(selector)])
  await x.saveAs(path.join(tmp,n+'.zip'))
  const list=items.map(v=>({bytes:v.buffer.length,suffix:path.extname(v.name),sha:hash(v.buffer)}))
  fs.writeFileSync(path.join(tmp,n+'.json'),JSON.stringify({zip:x.suggestedFilename(),list},null,2))
  assert.match(await read('#btState'),/已请求下载/);assert(!(await read('#btState')).includes('上传成功'))
 }
 await download('#batchSend','same',small)
 report.checks.push('4 files, identical names, including a byte-for-byte duplicate kept as a separate entry')
 await tap('#close');assert.equal(await read('#step'),'2 / 4')
 // Deliberate synthetic payloads, not tests of HEIC/DNG decoding.
 const fakeHeic=sample(Buffer.alloc(128007,99),'空 格.HEIC','image/heic')
 const fakeRaw=sample(Buffer.alloc(2103122,15),'IMG.dng','image/x-adobe-dng')
 const series=Array.from({length:72},(_,i)=>[a,b,c][i%3]);series[15]=fakeHeic;series[38]=fakeRaw
 await pick(series);await snap('72')
 await p.fill('#batchName',' ../木椅\\窗边 : 预览/<>?*| ')
 const v=await read('#btFirst');assert(!/[\\/:<>?*|.]|\.\./.test(v.split('.JPG')[0]),v)
 assert.match(await read('#btLast'),/_072.JPG$/)
 await download('#batchSend','bulk',series)
 report.checks.push('72 local file inputs, two synthetic binary payloads with HEIC and DNG names, path punctuation cleaned')
 const invalid=sample(Buffer.from([]),'empty.jpeg')
 await pick([invalid],'#batchReplace');assert(await p.locator('#batchSend').isDisabled());assert.match(await read('#btState'),/空文件/)
 await pick([sample(Buffer.from([1]),'bad.txt','text/plain')],'#batchReplace');assert(await p.locator('#batchSend').isDisabled())
 await pick([c],'#batchReplace');assert(!(await p.locator('#batchSend').isDisabled()))
 assert(await p.locator('#btLast').isHidden())
 await download('#batchSend','single',[c]);await tap('#close')
 report.checks.push('invalid input, empty input, reselect, single file, no loss of current lesson')
 await p.evaluate(()=>{location.hash='#archive'});await p.reload()
 await snap('空状态')
 assert(await p.locator('#batchEmpty').isVisible());assert.equal(await p.locator('#batchInput').evaluate(n=>n.files.length),0)
 await p.evaluate(()=>{
   window.simulation='cancel'
   Object.defineProperty(navigator,'canShare',{configurable:true,value:({files})=>files.length>0})
   Object.defineProperty(navigator,'share',{configurable:true,value:async({files})=>{
     window.chosen=await Promise.all(files.map(async file=>({name:file.name,sha:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('')})))
     if(simulation==='cancel')throw new DOMException('User cancelled','AbortError')
     if(simulation==='fail')throw new DOMException('Unavailable','NotAllowedError')
   }})
 })
 await pick([a,b,c],'#batchPick')
 await p.fill('#batchName','窗边摆件')
 await snap('分享示意')
 const waitForStatus=async t=>p.waitForFunction(t=>document.querySelector('#btState').textContent.includes(t),t)
 await tap('#batchSend');await waitForStatus('未确认')
 const saved=await p.evaluate(()=>chosen)
 assert.deepEqual(saved.map(f=>f.sha),[a,b,c].map(v=>hash(v.buffer)))
 assert.equal(new Set(saved.map(f=>f.name)).size,3)
 assert.equal(saved[0].name,await read('#btFirst'))
 await p.evaluate(()=>window.simulation='ok');await tap('#batchSend');await waitForStatus('已交给系统')
 assert.deepEqual(saved,await p.evaluate(()=>chosen))
 await p.evaluate(()=>window.simulation='fail');await tap('#batchSend');await waitForStatus('ZIP')
 assert(await p.locator('#batchZip').isHidden());assert.match(await read('#batchSend'),/ZIP/)
 await download('#batchSend','retry',[a,b,c]);await tap('#close')
 await tap('#learn');await tap('#compare');await p.locator('#twoFiles').setInputFiles([a,b]);await p.locator('.photo-slot img').nth(1).waitFor({state:'visible'});await tap('#pairDone')
 await tap('#list');await tap('#close')
 assert.equal(await p.locator('#batchInput').count(),0)
 report.checks.push('native handoff mocked, cancellation/retry with unchanged names, verified hashes, fallback on share error, no external data transfer')
 // Simulate only the chooser. Actual file writes and reads use a disposable browser storage directory.
 await p.route('https://archive.test/fixture',rt=>rt.fulfill({contentType:'text/html; charset=utf-8',body:fs.readFileSync(fileURLToPath(file))}))
 await p.goto('https://archive.test/fixture#practice')
 await p.evaluate(async()=>{
   const temp=await navigator.storage.getDirectory()
   window.testRoot=await temp.getDirectoryHandle('云盘收件',{create:true})
   window.openCount=0
   Object.defineProperty(window,'showDirectoryPicker',{configurable:true,value:async()=>{
     window.openCount++
     if(window.deny)throw new DOMException('User cancelled','AbortError')
     return window.testRoot
   }})
 })
 await pick([a,b,c]);await p.fill('#batchName','窗边摆件')
 assert.match(await read('#batchSend'),/同步文件夹/)
 await snap('同步目录')
 await p.evaluate(()=>window.deny=true);await tap('#batchSend');await waitForStatus('仍可重试')
 await p.evaluate(()=>window.deny=false)
 const top=(await read('#btFirst')).slice(0,-8)
 await p.evaluate(async n=>{
   const existing=await window.testRoot.getDirectoryHandle(n,{create:true})
   const f=await existing.getFileHandle('保留.txt',{create:true})
   const w=await f.createWritable();await w.write('keep');await w.close()
 },top)
 await tap('#batchSend');await waitForStatus('已存入');await snap('存后')
 assert((await read('#btState')).includes(top+'_2'))
 const got=await p.evaluate(async n=>{
    const d=await window.testRoot.getDirectoryHandle(n+'_2')
    let items=[]
    for await(const h of d.values()){
      const f=await h.getFile()
      const digest=await crypto.subtle.digest('SHA-256',await f.arrayBuffer())
      items.push({name:h.name,sha:Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('')})
    }
    const old=await window.testRoot.getDirectoryHandle(n)
    const original=await (await old.getFileHandle('保留.txt')).getFile()
    return [items.sort((a,b)=>a.name.localeCompare(b.name)),await original.text()]
 },top)
 assert.equal(got[1],'keep')
 assert.deepEqual(got[0].map(r=>r.sha),[a,b,c].map(v=>hash(v.buffer)))
 assert.equal(await read('#batchSend'),'归档下一组');await pick([a],'#batchSend');assert.match(await read('#batchSend'),/存到这个/)
 await tap('#batchSend');await waitForStatus('已存入')
 assert.equal(await p.evaluate(()=>window.openCount),2)
 await tap('#btChange');assert.match(await read('#batchSend'),/选择同步文件夹/)
 await tap('#close')
 await p.evaluate(()=>Object.defineProperty(window,'showDirectoryPicker',{configurable:true,value:async()=>{throw new DOMException('Unavailable','SecurityError')}}))
 await pick([a]);await tap('#batchSend');await waitForStatus('无法写入')
 await tap('#close')
 report.checks.push('picker simulated with temporary browser file storage. Actual writes, hash readback, collision test, folder reused then forgotten, cancellation and failure')
 console.log('checked',report.checks.length,'requests',network,'errors',failed)
 fs.writeFileSync(path.join(tmp,'选片复验.json'),JSON.stringify(report,null,2))
 assert.equal(failed.length,0);assert.equal(network.length,0)
}finally{await browser.close()}
