import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const base=fileURLToPath(new URL('../',import.meta.url)),tmp=path.join(base,'检查')
fs.mkdirSync(tmp,{recursive:true})
const file=pathToFileURL(process.argv[2]||path.join(base,'取景与随拍归档.html')).href
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'],chromiumSandbox:true,headless:true})
const failed=[],network=[]
const hash=b=>createHash('sha256').update(b).digest('hex')
const report={browser:browser.version(),checks:[],http:network,errors:failed}
try{
 const p=await browser.newPage({offline:true,hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce',acceptDownloads:true})
 // Allow a cold browser to load the offline fixtures on a busy test machine.
 p.setDefaultTimeout(15000)
 p.setDefaultNavigationTimeout(30000)
 p.on('pageerror',e=>{console.log('error',e);failed.push(e.message)})
 p.on('console',r=>{if(r.type()==='error'){failed.push(r.text().slice(0,150));console.log(r.text().slice(0,150))}})
 p.on('request',r=>{if(/^https?:/.test(r.url())&&r.url()!=='https://roll.test/offline')network.push(r.url().slice(0,80))})
 const snap=async n=>{if(process.argv[2])return;await p.waitForTimeout(100);await p.screenshot({path:path.join(tmp,n+'.png')})}
 const tap=s=>p.locator(s).tap(),read=s=>p.locator(s).textContent()
 const load=(link=file)=>p.goto(link),resize=(width,height)=>p.setViewportSize({width,height})
 const shown=async s=>p.locator(s).waitFor({state:'visible'})
 const wait=async test=>p.waitForFunction(test)
 const run=async fn=>p.evaluate(fn)
 const groupNow=async()=>p.evaluate(()=>group)
 const readyHome=()=>wait(()=>!$('#try').disabled)
const same=(a,b)=>assert.deepEqual(a,b)
const written=()=>wait(()=>$('#sheetTitle').textContent==='已写入文件夹')
// A live track may be attached before Chromium presents its first video frame.
const camera=async()=>{
 try {
   await p.waitForFunction(()=>sourceMode==='live'&&!$('#snap').disabled&&
     lens.readyState>=HTMLMediaElement.HAVE_CURRENT_DATA&&lens.currentTime>0,
     undefined,{timeout:15000})
 } catch (error) {
   const state=await run(()=>({sourceMode,ready:lens.readyState,time:lens.currentTime,hidden:document.hidden}))
   throw new Error('虚拟相机尚未显示首帧 '+JSON.stringify(state),{cause:error})
 }
}
const shutter=async()=>{
 await wait(()=>!writing&&!isTaking&&!$('#snap').disabled)
 const n=await run(()=>group.count);await tap('#snap')
 try {
   await p.waitForFunction(n=>group.count===n+1&&!isTaking,n)
 } catch (error) {
   const state=await run(()=>({sourceMode,count:group?.count,isTaking,writing,ready:lens.readyState}))
   throw new Error('快门后编号没有按预期增加 '+JSON.stringify(state),{cause:error})
 }
}
const choose=async k=>{await tap('#route');await tap('[data-r="'+k+'"]')}
const save=(name,group)=>{report.checks.push({name,group});console.log(name)}
const fixtures=['arch0','arch1','arch2','arch3','arch4','arch5'].map(n=>fs.readFileSync(path.join(base,'../通用取景15/画面/近物',n+'.jpg')))
const picker=async(buffer,name='IMG_001.JPG',mimeType='image/jpeg')=>{
 const [fc]=await Promise.all([p.waitForEvent('filechooser'),tap('#snap')])
 assert(!fc.isMultiple());const before=await run(()=>group.count)
 await fc.setFiles([{name,mimeType,buffer}])
 if(buffer.length)await p.waitForFunction(n=>group.count===n+1,before)
}
const fakeChooser=async()=>{
 await run(async()=>{
   const opfs=await navigator.storage.getDirectory()
   window.rootTest=await opfs.getDirectoryHandle('同步目录测试',{create:true})
   window.used=0
   Object.defineProperty(window,'showDirectoryPicker',{configurable:true,value:async()=>{used++;return rootTest}})
 })
}
const digest17=async()=>run(async()=>{
 const last=(await roll.list()).filter(r=>r.delivered)[0]
 const root=await roll.root(),dir=await root.getDirectoryHandle(last.path)
 const list=[]
 for await(const h of dir.values()){
  const f=await h.getFile()
  const sha=await crypto.subtle.digest('SHA-256',await f.arrayBuffer())
  list.push([h.name,Array.from(new Uint8Array(sha),x=>x.toString(16).padStart(2,'0')).join('')])
 }
 return list.sort((a,b)=>a[0].localeCompare(b[0]))
})
const zip17=async name=>{
 await tap('#export17')
 const [dl]=await Promise.all([p.waitForEvent('download'),tap('#zip17')])
 await dl.saveAs(path.join(tmp,name+'.zip'));await tap('#close')
}
await load();await readyHome()
await tap('#try');await shown('#snap');await tap('#end');await readyHome()
same(await run(async()=>(await roll.list()).length),0)
await tap('#try');await shown('#snap')
const race=await run(async()=>{
 const old=group
 await Promise.all([shoot(),shoot(),finish()])
 let refused=false
 try{await roll.append(old,sampleBlob(),0)}catch{refused=true}
 return [group.count,!group.closed,refused]
})
same(race,[1,true,true]);await p.reload();await shown('#resume');await tap('#resume');await shown('#snap')
same(await run(()=>group.count),1);await tap('#end');await shown('#again');await tap('#again')
save('本地文件刷新续拍、快速连点、保存中的结束请求、过期写入被拒绝',race)
await tap('#learn');await tap('#next');await tap('#exitLearn')
assert.equal(await run(()=>at),0)
// file: supports IndexedDB here. OPFS as a test substitute for a picked directory needs a secure origin.
await p.route('https://roll.test/offline',rt=>rt.fulfill({contentType:'text/html; charset=utf-8',body:fs.readFileSync(fileURLToPath(file))}))
await p.goto('https://roll.test/offline');await readyHome()
await fakeChooser();await tap('#place');await tap('#setDir');await wait(()=>folder?.name==='同步目录测试')
await p.fill('#groupName','窗边摆件')
await run(()=>$('#groupName').blur());await snap('开始命名')
await tap('#try');await shown('#snap');await shutter()
await tap('#guideMap');await tap('#done')
await shutter();await choose(3);await shutter();await tap('#pause');await shown('#resume')
await p.reload();await shown('#resume');same(await run(()=>group.count),3)
await tap('#resume');await shown('#snap');await shutter()
assert.match(await run(()=>group.last),/_004\.jpg$/)
await tap('#last');await shown('#recent figure:nth-child(2)');await tap('#backToLens')
await tap('#end');await shown('#again')
same(await read('#sheetTitle'),'已存本机')
assert.equal(await run(async()=>{for await(const f of folder.values())return false;return true}),true)
await zip17('示例组')
save('空组、练习、切拍法、回看、暂离、刷新续拍，示例组未写入已授权目录',4)
await p.fill('#groupName','虚拟相机')
await tap('#start');await camera()
await run(()=>{
 window.captured=[]
 const orig=ImageCapture.prototype.takePhoto
 ImageCapture.prototype.takePhoto=async function(...args){
   const f=await orig.apply(this,args)
   const sha=await crypto.subtle.digest('SHA-256',await f.arrayBuffer())
   captured.push(Array.from(new Uint8Array(sha),x=>x.toString(16).padStart(2,'0')).join(''))
   return f
 }
})
await shutter();await tap('#lines');await shutter()
await choose(1);await shutter();await choose(3);await shutter()
const data=await run(async()=>{
 let n=0;for await(const h of folder.values())n++
 return [group.base,group.last,n,captured,stream.getVideoTracks()[0].label]
})
assert.equal(data[2],0);assert.match(data[4],/fake_device/)
await tap('#end');await written()
assert.equal(await run(()=>lens.srcObject),null)
const automatic=await digest17();same(automatic.map(r=>r[1]),data[3])
report.virtualCamera={source:data[4],beforeFinish:data[2],onDisk:automatic}
await tap('#again')
save('虚拟摄像头 4 次曝光，结束前目标为空，结束后 4 份字节摘要一致',4)
// System still camera input, one file at a time. The fixture never uses personal photos.
await p.reload();await readyHome();await fakeChooser()
await run(()=>Object.defineProperty(window,'ImageCapture',{value:undefined,configurable:true}))
await p.fill('#groupName','窗边摆件')
await tap('#start');await wait(()=>sourceMode==='system')
assert.equal(await run(()=>group.dir?.name),'同步目录测试')
await picker(Buffer.alloc(0));await shown('#ack');assert.equal(await run(()=>group.count),0);await tap('#ack')
for(const b of fixtures.slice(0,3))await picker(b)
await run(async()=>{
 const d=await folder.getDirectoryHandle(group.base,{create:true})
 const f=await d.getFileHandle('原有.txt',{create:true});const w=await f.createWritable()
 await w.write('original');await w.close()
})
await tap('#end');await written();await snap('自动写入')
const ordered=await digest17();same(ordered.map(r=>r[1]),fixtures.slice(0,3).map(hash))
const check=await run(async()=>{
 const g=(await roll.list())[0],orig=await folder.getDirectoryHandle(g.base)
 const old=await(await orig.getFileHandle('原有.txt')).getFile()
 return [g.path===g.base+'-2',await old.text(),used]
})
same(check,[true,'original',0])
save('同名目录避让、原有文件保留、空文件不占编号、无需再次选择目录',check)
await tap('#again')
await p.fill('#groupName','断点')
await tap('#start');await wait(()=>sourceMode==='system')
for(const b of fixtures)await picker(b)
await run(()=>{
 const real=FileSystemDirectoryHandle.prototype.getFileHandle
 FileSystemDirectoryHandle.prototype.getFileHandle=function(n,opts){
   if(n.endsWith('_003.JPG')&&opts?.create)throw new DOMException('test','NotAllowedError')
   return real.call(this,n,opts)
 }
})
await tap('#end');await shown('#retry17');await snap('中断')
assert.match(await read('#status17'),/2 \/ 6/)
await p.reload();await readyHome();await shown('#pending');await tap('#library')
await shown('#rows17 .row:first-child');await tap('#rows17 .row:first-child');await shown('#retry17')
await run(()=>{
 const real=FileSystemDirectoryHandle.prototype.getFileHandle
 window.writes=[]
 FileSystemDirectoryHandle.prototype.getFileHandle=function(n,opts){
   if(opts?.create)writes.push(n)
   return real.call(this,n,opts)
 }
})
await tap('#retry17');await written()
const retried=await digest17()
same(retried.map(r=>r[1]),fixtures.map(hash))
same(await run(()=>writes),retried.slice(2).map(r=>r[0]))
save('第 3 张之前中断，刷新后只写入剩下的 4 张，6 张逐张校对',retried.map(r=>r[0]))
await tap('#again')
await run(()=>Object.defineProperty(window,'ImageCapture',{value:undefined,configurable:true}))
await p.fill('#groupName','重名保护');await tap('#start');await wait(()=>sourceMode==='system')
await picker(fixtures[0])
await run(()=>{
 const w=FileSystemFileHandle.prototype.createWritable
 FileSystemFileHandle.prototype.createWritable=function(...args){
  FileSystemFileHandle.prototype.createWritable=w
  throw new DOMException('test','NotAllowedError')
 }
})
await tap('#end');await shown('#retry17')
await run(async()=>{
 const g=(await roll.list())[0],dir=await folder.getDirectoryHandle(g.path)
 const same=window.other=await dir.getFileHandle(g.first)
 const w=await same.createWritable();await w.write(new Uint8Array(g.bytes).fill(7));await w.close()
})
await tap('#retry17');await wait(()=>$('#status17')?.textContent.includes('未覆盖'))
assert(await run(async()=>new Uint8Array(await (await other.getFile()).arrayBuffer()).every(x=>x===7)))
await fakeChooser();await tap('#export17');await tap('#another');await written()
same((await digest17())[0][1],hash(fixtures[0]))
save('同名同大小但字节不同，拒绝覆盖。重新选位置后交付原图',1)
await tap('#again')
await tap('#place');await tap('#local');await wait(()=>!folder)
await run(()=>Object.defineProperty(window,'ImageCapture',{value:undefined,configurable:true}))
await p.fill('#groupName','窗台 / 白墙: ..?.*')
await tap('#start');await wait(()=>sourceMode==='system')
await picker(fixtures[0])
await run(()=>{
 const real=IDBObjectStore.prototype.add
 IDBObjectStore.prototype.add=function(...args){
  if(this.name==='files'){
   IDBObjectStore.prototype.add=real
   throw new DOMException('test','QuotaExceededError')
  }
  return real.apply(this,args)
 }
})
await p.locator('#one').setInputFiles([{name:'A.JPG',mimeType:'image/jpeg',buffer:fixtures[3]}])
await shown('#ack')
same(await run(async()=>[group.count,(await roll.latest(group)).count]),[1,1])
await tap('#ack');await picker(fixtures[2]);await picker(fixtures[2]);await picker(fixtures[1],'a.HEIC','image/heic')
same(await run(()=>group.count),4)
assert.match(await run(()=>group.last),/^窗台_白墙_\d{8}_\d{6}_004\.HEIC$/)
await tap('#end');await shown('#again')
same(await read('#sheetTitle'),'已存本机')
await zip17('本机组')
save('容量异常事务回滚、重复图分别保留、扩展名保留与非法名称清理',4)
await tap('#library');await tap('#rows17 .row:first-child');await tap('#export17');await tap('#clear17');await tap('#keep')
const length=await run(async()=>(await roll.list()).length)
await tap('#export17');await tap('#clear17');await tap('#remove17');await shown('#rows17')
same(await run(async()=>(await roll.list()).length),length-1)
await tap('#close')
await tap('#library')
const [pickOld]=await Promise.all([p.waitForEvent('filechooser'),tap('#manual17')])
assert(pickOld.isMultiple());await pickOld.setFiles([{name:'copy.jpg',mimeType:'image/jpeg',buffer:fixtures[0]}])
await shown('#batchSelected');await tap('#close')
save('本机移除需确认，历史选片入口保留',1)
fs.writeFileSync(path.join(tmp,'随拍实测.json'),JSON.stringify(report,null,2))
same(failed,[]);same(network,[])
}finally{await browser.close()}
