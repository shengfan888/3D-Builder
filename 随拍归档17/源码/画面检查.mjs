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
const sizes=[[320,568],[360,640],[375,667],[390,844],[430,932],[768,1024],[844,390],[568,320],[1024,768],[1440,900],[820,900],[1280,720],[360,780],[812,375],[393,852],[414,896],[420,732],[320,650],[375,812],[820,1180]]
report.sizes=sizes
let counter=0
const review=async(scene)=>{
 for(const [w,h] of sizes){
  await resize(w,h)
  let results=await run(()=>{
    const errors=[]
    const r=n=>n.getBoundingClientRect()
    const sel=dialog.open?'dialog button':'header button,main button'
    const buttons=$$(sel).filter(b=>b.clientWidth&&b.clientHeight)
    for(const n of buttons){
      const a=r(n)
      if(a.width<43.9||a.height<43.9)errors.push('touch '+n.id)
      if(a.left<-.1||a.right>innerWidth+.1)errors.push('off '+n.id)
      for(const m of buttons.filter(m=>n!==m)){
       const b=r(m)
       if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.5)errors.push('hit '+n.id+' '+m.id)
      }
    }
    if(document.body.scrollWidth>innerWidth||dialog.scrollWidth>dialog.clientWidth+1)errors.push('overflow')
    if(!dialog.open){
     for(const id of ['#start','#snap','#end','#next','#resume']){
       const end=r($(id))
       if(end.bottom>innerHeight+1)errors.push(id+' below '+Math.round(end.bottom-innerHeight))
     }
    }
    return errors
  })
  if(results.length){failed.push({w,h,scene,results})}
  if((w===320&&h===568||w===568||w===390||w===1440)&&['开拍','拍摄','练习','恢复','完成'].includes(scene))await snap(scene+w)
  counter++
 }
 await resize(390,844)
}
await load();await readyHome()
await review('开拍')
await tap('#learn');await review('练习');await tap('#exitLearn')
await tap('#route');await review('拍法');await tap('[data-r="2"]')
await p.fill('#groupName','江南古镇沿岸步行长廊转角处的雕花木制东窗及东北角的砖墙')
await review('最长名')
await tap('#try');await shown('#snap')
await review('拍摄')
const shot=async()=>{const n=await run(()=>group.count);await tap('#snap');await p.waitForFunction(n=>group.count===n+1,n)}
for(const r of [0,1,2,3]){
 await tap('#route');await tap('[data-r="'+r+'"]')
 for(let step=0;step<[4,5,6,3][r];step++){
  await review('拍法'+r+'-'+step);await shot()
 }
 if(!r||r===3){
   await tap('#route');await tap('#alternate')
   await review('加拍'+r);await shot()
 }
}
await tap('#last');await review('最近');await tap('#backToLens')
await tap('#pause');await review('恢复');await tap('#resume')
await tap('#end');await shown('#again');await review('完成');await tap('#again')
await tap('#library');await shown('#rows17 .row');await review('照片组')
await tap('#close')
assert.equal(network.length,0)
report.checks.push({counter})
fs.writeFileSync(path.join(tmp,'画面核验.json'),JSON.stringify(report,null,2))
console.log('states',counter,'issues',failed.length,failed.slice(0,7))
assert.equal(failed.length,0)
}finally{await browser.close()}
