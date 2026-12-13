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
 p.setDefaultTimeout(5200)
 p.on('pageerror',e=>{console.log('error',e);failed.push(e.message)})
 p.on('console',r=>{if(r.type()==='error'){failed.push(r.text().slice(0,150));console.log(r.text().slice(0,150))}})
 p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url().slice(0,80))})
 const snap=async n=>{if(process.argv[2])return;await p.waitForTimeout(100);await p.screenshot({path:path.join(tmp,n+'.png')})}
 const tap=s=>p.locator(s).tap(),read=s=>p.locator(s).textContent()
 const load=(link=file)=>p.goto(link),resize=(width,height)=>p.setViewportSize({width,height})
 const shown=async s=>p.locator(s).waitFor({state:'visible'})
 const wait=async test=>p.waitForFunction(test)
 const run=async fn=>p.evaluate(fn)
 const groupNow=async()=>p.evaluate(()=>group)
 const readyHome=()=>wait(()=>!$('#try').disabled)
// Three screenshots of the same session. The input device is a test double using archived renders.
// The app receives unmodified source JPEGs. Its preview and the transport are separate.
const url='https://capture.test/fixture'
await p.route(url,r=>r.fulfill({contentType:'text/html; charset=utf-8',body:fs.readFileSync(fileURLToPath(file))}))
await p.goto(url);await readyHome()
await run(async()=>{
 const temp=await navigator.storage.getDirectory()
 const dir=await temp.getDirectoryHandle('采集同步',{create:true})
 window.showDirectoryPicker=async()=>dir
 const composite=document.createElement('canvas')
 composite.width=820;composite.height=898
 const memory=composite.getContext('2d')
 const paint=async()=>{
   const img=new Image()
   img.src=shots[keyAt(at)]
   await img.decode()
   memory.drawImage(img,0,0)
 }
 navigator.mediaDevices.getUserMedia=async()=>{
    await paint()
    const video=composite.captureStream(8)
    new MutationObserver(paint).observe($('#preview'),{attributes:true,attributeFilter:['src']})
    return video
 }
 window.ImageCapture=class {
   async takePhoto(){
     const bytes=atob(shots[keyAt(at)].split(',')[1])
     return new Blob([Uint8Array.from(bytes,c=>c.charCodeAt(0))],{type:'image/jpeg'})
   }
 }
})
await tap('#place');await tap('#setDir');await wait(()=>folder?.name==='采集同步')
await p.fill('#groupName','窗边摆件')
await run(()=>$('#groupName').blur())
const screens=[]
const capture=async n=>{
  await p.waitForTimeout(260)
  const img=await p.screenshot({path:path.join(tmp,n+'.png')})
  screens.push('data:image/png;base64,'+img.toString('base64'))
}
await capture('01-命名')
await tap('#start');await wait(()=>sourceMode==='live')
for(let i=1;i<=4;i++){
 await tap('#snap')
 await p.waitForFunction(n=>group.count===n,i)
 if(i===2)await capture('02-随拍')
}
await tap('#end');await wait(()=>$('#sheetTitle').textContent==='已写入文件夹')
await capture('03-归档')
const hashes=await run(async()=>{
 const g=(await roll.list())[0]
 const dir=await folder.getDirectoryHandle(g.path)
 const files=[]
 for await(const handle of dir.values()){
  const f=await handle.getFile()
  const hash=await crypto.subtle.digest('SHA-256',await f.arrayBuffer())
  files.push([f.name,Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')])
 }
 return files.sort()
})
assert.deepEqual(hashes.map(a=>a[1]),[0,1,2,3].map(i=>hash(fs.readFileSync(path.join(base,'../通用取景15/画面/近物','arch'+i+'.jpg')))))
assert.deepEqual(failed,[])
assert.deepEqual(network,[url])
const spread=await browser.newPage({offline:true})
await spread.setViewportSize({width:1330,height:1032})
await spread.setContent('<!doctype html><html lang="zh"><meta charset="utf-8"><title>随拍归档</title><style>*{box-sizing:border-box}body{margin:0;display:flex;gap:32px;padding:44px 48px;background:#eae9e1;color:#132f2a;font:16px/1.4 "Microsoft Yahei UI",sans-serif}img{display:block;width:390px;height:844px;border-radius:26px;box-shadow:0 4px 22px -12px #0c231f44}h2{display:flex;font-size:24px;margin:0 0 21px;gap:14px;align-items:center}b{font-size:17px;color:#0b5950;font-weight:600;font-variant-numeric:tabular-nums}p{font-size:16px;color:#50645e;margin:20px 0 0}</style><body>'+screens.map((s,i)=>'<section><h2><b>0'+(i+1)+'</b>'+['给这组照片起名','跟着提示拍','点结束，自动写入'][i]+'</h2><img src="'+s+'"><p>'+['同步位置只需提前选一次。','每存好一张，编号才会往下走。','网盘客户端接着同步，云端结果由网盘确认。'][i]+'</p></section>').join('')+'</body></html>')
await spread.screenshot({path:path.join(tmp,'三步流程.png')})
fs.writeFileSync(path.join(tmp,'流程截图核验.json'),JSON.stringify({source:'3D renders supplied by a camera test double',destination:'temporary browser filesystem',hashes,network:'offline interception only'},null,2))
console.log(hashes)
}finally{await browser.close()}
