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
await load();await readyHome()
console.log(await run(()=>[window.isSecureContext,canLive(),availableDir(),!!navigator.storage.getDirectory]))
await snap('准备');await p.fill('#groupName','窗边木椅');await snap('组名')
await resize(1440,900);await snap('大屏');await resize(390,844)
await tap('#try');await shown('#snap');await snap('试拍');await tap('#snap');await wait(()=>group?.count===1);await snap('在拍')
await tap('#route');await tap('[data-r="3"]');await tap('#snap');await wait(()=>group?.count===2)
await tap('#last');await snap('对照');await tap('#backToLens')
await tap('#end');await shown('#again');await snap('结束')
await tap('#again');await tap('#start');await shown('#snap');await wait(()=>sourceMode==='live'||sourceMode==='system')
console.log(await run(()=>[sourceMode,stream?.getVideoTracks()[0]?.label,lens.videoWidth]))
if(await run(()=>sourceMode==='live')){
await tap('#snap');await p.waitForTimeout(1000);console.log(await run(()=>[sourceMode,group?.count,group?.bytes,$('#sheetTitle').textContent]))
}
console.log(failed,network)
}finally{await browser.close()}
