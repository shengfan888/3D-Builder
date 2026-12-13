import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const home=fileURLToPath(new URL('../',import.meta.url))
const base=process.argv[2]||home
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try {
const viewports=[[390,844],[320,568],[375,667],[430,932],[768,1024],[844,390],[568,320],[1024,768],[1440,900],[820,900],[1280,720],[360,640],[360,780],[812,375]]
let page=await browser.newPage({offline:true,hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce',acceptDownloads:true})
page.setDefaultTimeout(4500)
const faults=[],requests=[],bad=[],seen=new Set()
page.on('pageerror',e=>faults.push(String(e).slice(0,140)))
page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url().slice(0,100))})
page.on('console',r=>{if(r.type()==='error')faults.push(r.text().slice(0,125))})
const tap=s=>page.locator(s).tap(),snap=async n=>{if(process.argv[2])return;await page.waitForTimeout(120);await page.screenshot({path:path.join(home,'工作',n+'.png'),fullPage:true})}
const size=(width,height)=>page.setViewportSize({width,height})
const read=s=>page.locator(s).textContent()
const load=f=>page.goto(pathToFileURL(path.resolve(base,f)).href)
await load('看重建对照.html')
await size(1440,930);await snap('对照大')
assert.equal(await page.locator('#seat').evaluate(e=>getComputedStyle(e).color),'rgb(255, 255, 255)')
for(const id of ['seat','arch']){
 await tap('#'+id)
 for(let i=0;i<6;i++){
   for(const id2 of ['plain','error']){
    await tap('#'+id2)
    let rows=await page.evaluate(async()=>Promise.all(Array.from(document.querySelectorAll('img')).map(async elem=>{await elem.decode();return elem.naturalWidth})))
    assert.deepEqual(rows,[410,410,410,410])
    if(id==='arch'&&i===0&&id2==='plain')await snap('拱对照')
   }
   await tap('#next')
 }
}
await size(390,844);await tap('#plain');await snap('对照小')
for(let [w,h] of viewports){await size(w,h);assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth+1),'wide compare '+w)}
await load('打开取景练习.html')
assert.equal(await page.locator('#next').evaluate(e=>getComputedStyle(e).color),'rgb(255, 255, 255)')
for(let [w,h] of viewports){
 await size(w,h)
 let check=await page.evaluate(async()=>{
   let fail=[],rec=[],all=[]
   for(let rr=0;rr<lesson.routes.length;rr++){
    ri=rr
    for(let v=0;v<route().skins.length;v++){
     version=v
     for(let step=0;step<route().steps.length;step++){
      at=step;appearance()
      const key=keyAt(at)
      all.push(key)
      const box=s=>$(s).getBoundingClientRect()
      const end=box('#next'),frame=box('.frame')
      const info={key,bottom:Math.round(end.bottom),doc:document.body.scrollHeight,pic:Math.round(frame.width)}
      let err=[]
      if(document.body.scrollWidth>innerWidth+1)err.push('horiz')
      if(end.bottom>innerHeight+1)err.push('action below')
      if(frame.width<180)err.push('tiny image')
      const btns=Array.from(document.querySelectorAll('body>header button,main button')).filter(n=>!n.hidden)
      for(let i=0;i<btns.length;i++){
         const r=btns[i].getBoundingClientRect()
         if(Math.min(r.width,r.height)<43.9)err.push('target '+btns[i].id)
         for(let j=i+1;j<btns.length;j++){
          const q=btns[j].getBoundingClientRect()
          if(Math.min(r.right,q.right)-Math.max(r.left,q.left)>.9&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>.9)err.push('collision '+btns[i].id+'/'+btns[j].id)
         }
      }
      if(err.length)fail.push({...info,err})
      rec.push(info)
     }
    }
   }
   ri=at=version=0;appearance()
   return {fail,all,max:Math.max(...rec.map(z=>z.bottom))}
 })
 if(check.fail.length){console.log('FAIL',w,h,check.fail.length,check.fail.slice(0,2));bad.push({w,h,errors:check.fail})}
 check.all.forEach(k=>seen.add(k))
}
await size(390,844);await snap('手机首屏')
await tap('#lines');assert.equal(await page.locator('#guide path').count(),0)
await tap('#lines');assert.equal(await page.locator('#guide path').count(),1)
let nSteps=0,compareCount=0,bridgeCount=0
for(let m=0;m<4;m++){
  await tap('#route');await tap('[data-r="'+m+'"]')
  const n=await page.evaluate(()=>route().steps.length)
  const nskins=await page.evaluate(()=>route().skins.length)
  for(let j=0;j<n;j++){
    const words=await read('#heading')
    for(let v=0;v<nskins;v++){
      if(v>0){await tap('#switch');assert.equal(await read('#heading'),words)}
      nSteps++
      const val=await page.evaluate(async()=>{await $('#preview').decode();return [$('#preview').naturalWidth,$('#preview').naturalHeight]})
      assert.deepEqual(val,[820,898])
      if(j){
        await tap('#peek');compareCount++
        if(await page.locator('#midpoint').count()){
           await tap('#midpoint');bridgeCount++
           await page.evaluate(async()=>{await $('.mid img').decode()})
           if(m===3&&v===1)await snap('补拍对照')
        }
        await tap('#looked')
      }
    }
    if(j===1){await tap('#back');await tap('#next');assert.equal(await read('#heading'),words)}
    await tap('#next')
    if(j<n-1 && await page.locator('#topChoice').count())await tap('#topChoice')
  }
  const check=page.locator('[data-step="0"]')
  await check.check();await page.locator('#memo').fill('只能拍到一面，转角不可见')
  const [dl]=await Promise.all([page.waitForEvent('download'),tap('#download')])
  const src=fs.readFileSync(await dl.path(),'utf8');assert(src.includes('[已勾选]')&&src.includes('转角不可见'))
  await tap('#restart');assert.match(await read('#step'),/^1 /)
  await tap('#list');assert(await page.locator('[data-step="0"]').isChecked());await tap('#close')
}
assert.equal(bridgeCount,4)
for(let i=0;i<9;i++){
 await tap('#help');await tap('[data-issue="'+i+'"]');await tap('#toHelp')
 await tap('[data-issue="'+i+'"]');await tap('#resolve')
 if(await page.locator('#sheet').isVisible())await tap('#close')
}
await tap('#compare')
let photo=k=>path.join(home,'画面','空间',k+'.jpg')
await page.locator('#twoFiles').setInputFiles([photo('line1'),photo('line2')])
await page.locator('.photo-slot img').nth(1).waitFor({state:'visible'})
for(let i=0;i<2;i++)await page.locator('.photo-slot img').nth(i).tap({position:{x:i?37:109,y:77}})
assert.equal(await page.locator('.pin:visible').count(),2)
await snap('现场对照');await tap('#pairDone');assert.equal(await page.evaluate(()=>photos.length),0)
await page.reload();await tap('#list');assert(!await page.locator('[data-step="0"]').isChecked());await tap('#close')
await page.emulateMedia({reducedMotion:'no-preference'})
await tap('#next');await tap('#map')
assert(await page.locator('#replay').isVisible())
await tap('#replay')
let motion=new Set()
for(let i=0;i<6;i++){
 await page.waitForTimeout(184)
 motion.add(await page.evaluate(()=>$('#big').toDataURL().slice(-1800)))
}
assert(motion.size>1)
await tap('#done');await page.keyboard.press('Tab')
const report={browser:browser.version(),offline:true,viewports,mainStates:viewports.length*nSteps,steps:nSteps,uniqueShots:seen.size,adjacent:compareCount,bridges:bridgeCount,help:9,lists:4,localFiles:2,motionSamples:motion.size,displayCombinations:24,bad,faults,requests}
if(!process.argv[2])fs.writeFileSync(path.join(home,'验证/浏览器记录.json'),JSON.stringify(report,null,2))
console.log('steps',nSteps,'photos',seen.size,'bridge',bridgeCount,'motion',motion.size,'errors',faults,requests,'widths',bad.length)
assert.equal(bad.length,0);assert.equal(faults.length,0);assert.equal(requests.length,0)
}finally{await browser.close()}
