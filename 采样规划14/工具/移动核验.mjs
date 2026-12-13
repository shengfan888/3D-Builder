import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const base=fileURLToPath(new URL('../',import.meta.url)),work=path.join(base,'工作'),temp=fs.mkdtempSync(path.join(work,'phone-'))
const target=path.join(temp,'mobile.html');fs.copyFileSync(path.join(base,'02-产品/完整路线演练.html'),target)
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
const context=await browser.newContext({offline:true,acceptDownloads:true,hasTouch:true,reducedMotion:'reduce'})
const page=await context.newPage(),issues=[],results=[]
page.setDefaultTimeout(3900)
page.on('pageerror',e=>issues.push(e.message));context.on('request',r=>{if(/^https?:/.test(r.url()))issues.push(r.url())})
const resize=(width,height)=>page.setViewportSize({width,height}),tap=sel=>page.locator(sel).tap(),val=sel=>page.locator(sel).textContent(),snap=key=>page.screenshot({path:path.join(work,'mob-'+key+'.png')})
await resize(390,844);await page.goto(pathToFileURL(target).href)
for(const [width,height] of [[390,844],[1440,900],[320,568],[375,667],[430,932],[768,1024],[844,390],[568,320],[1024,768]]){
 await resize(width,height)
 if([390,1440,320,844,568].includes(width))await snap(width)
 const m=await page.evaluate(()=>{
 const rect=sel=>document.querySelector(sel).getBoundingClientRect(),cam=rect('#camera'),img=rect('#imageBox'),shut=rect('#shoot'),bad=[]
 const eq=(a,b)=>Math.abs(a-b)<.7
 for(const [j,s] of scenes.entries()){
  state.index=j
  for(let i=0;i<s.slots.length;i++){
   here().i=i;render()
   const item=slot().mobile
   if(item.ink!=='none'&&(!eq(rect('#drawing').width,img.width)||!eq(rect('#drawing').height,img.height)))bad.push([slot().id,'drift'])
   if(rect('#hint').bottom>rect('#shoot').top+1||rect('#saying').right>cam.right||rect('#saying').left<cam.left||document.documentElement.scrollWidth>innerWidth||rect('#safety').bottom>cam.bottom+1)bad.push([slot().id,'overflow'])
   if(!eq(rect('#shoot').top,shut.top)||!eq(rect('#shoot').left,shut.left))bad.push([slot().id,'motion'])
  }
 }
 const tiny=Array.from(document.querySelectorAll('#camera button')).filter(b=>b.offsetHeight>0&&(b.offsetHeight<44||b.offsetWidth<44)).map(b=>b.id)
 state=init();render()
 return {width:innerWidth,height:innerHeight,samples:111,issues:bad.slice(0,4),tiny,ratio:+(img.width/img.height).toFixed(3),shutterBottom:Math.round(shut.bottom)}
 })
 results.push(m);console.log(width,JSON.stringify(m.issues),m.ratio,m.tiny,m.shutterBottom)
}
await resize(390,844);await tap('#scene');await snap('menu');await tap('[data-go="2"].choice')
await tap('#queueOpen');await tap('[data-slot="1"]');await snap('label');await tap('#hint');await snap('help');await tap('#close')
await tap('#ink');assert(await page.locator('#drawing').isHidden());await tap('#ink')
await tap('#shoot');assert(await page.locator('#drawing').isHidden());await snap('review');await tap('#again')
await tap('#shoot');await tap('#use');assert.match(await val('#count'),/^1 \/ 4/)
await page.reload();assert.match(await val('#count'),/^1 \/ 4/)
await tap('#queueOpen');await tap('[data-slot="1"]');await tap('#shoot');await tap('#use');assert.match(await val('#count'),/^1 \/ 4/)
await tap('#queueOpen');await tap('[data-action="reset"]');await tap('[data-action="reset"]');await tap('#close');assert.match(await val('#count'),/^1 \/ 4/)
for(const [i,key,j] of [[1,'orbit',2],[3,'relief',1],[4,'glass',3],[5,'macro',1],[6,'space',0],[0,'eye',10],[0,'check',14]]){
 await tap('#scene');await tap('.choice[data-go="'+i+'"]');await tap('#queueOpen');await tap('[data-slot="'+j+'"]')
 await snap(key)
 if(key==='orbit'){await tap('#hint');await tap('[data-action="turn"]');await tap('#close');assert.match(await val('#saying'),/转台/)}
 if(key==='relief'||key==='glass'||key==='eye')assert(await page.locator('#drawing').isHidden())
}
await tap('#scene');await tap('.choice[data-go="1"]')
await tap('#queueOpen');await tap('[data-action="reset"]');await tap('[data-action="speed"]');await tap('#close')
await tap('#shoot');await tap('#use');await tap('#shoot')
assert.equal(await val('#count'),'1 / 72')
await tap('#queueOpen');await tap('[data-slot="1"]');await tap('#again')
assert.equal(await val('#count'),'1 / 72')
await tap('#queueOpen');await tap('[data-action="reset"]');await tap('#close')
const fast=await page.evaluate(()=>{
 let taps=0
 for(let j=0;j<3;j++){
  for(let v=0;v<24;v++){ $('shoot').click();taps++;if(stage==='confirm'){$('use').click();taps++} }
  if(chosen()!==24*j+1||Object.keys(here().waiting).length!==23)throw Error('adopted early')
  document.querySelector('[data-action="adopt"]').click();taps++
 }
 return {taps,adopted:chosen(),stage}
})
assert.deepEqual(fast,{taps:78,adopted:72,stage:'end'})
await tap('#checkQueue');await tap('[data-action="reset"]');await tap('[data-action="speed"]');await tap('#close')
await page.evaluate(()=>{for(let i=0;i<72;i++){ $('shoot').click();$('use').click() }})
assert(await page.locator('#end').isVisible())
await tap('#checkQueue')
const [dl]=await Promise.all([page.waitForEvent('download'),tap('[data-action="export"]')])
const payload=JSON.parse(fs.readFileSync(await dl.path(),'utf8'))
assert.equal(payload.kind,'simulation-only');assert.equal(payload.state.sets[1].log.length,72)
await tap('#close');await tap('#scene');await tap('.choice[data-go="4"]');for(let i=0;i<4;i++)await tap('#skip')
assert(await page.locator('#end').isVisible());await tap('#resume');assert(await page.locator('#shoot').isVisible())
assert.deepEqual(issues,[])
assert(results.every(x=>!x.issues.length&&!x.tiny.length&&x.shutterBottom<x.height&&Math.abs(x.ratio-.75)<.005))
const report={browser:browser.version(),offline:true,touchEmulation:true,matrix:results,checks:['逐格浏览','开关辅助','退出面板','重试','采用','复拍不重计','重载','撤销重置','转换转台','无框特写','独立留验','72 槽走完','JSON 下载','全部跳过后结束','重新补拍'],issues}
fs.writeFileSync(path.join(base,'05-核验/移动样机实测.json'),JSON.stringify({...report,fast,perPhotoActions:144,fastSetupExcluded:true},null,2))
console.log('PASS')
}finally{await browser.close()}
