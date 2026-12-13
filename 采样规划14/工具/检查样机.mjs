import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath,pathToFileURL} from 'node:url'
import { chromium } from '../../web/node_modules/playwright-core/index.mjs'
const base=fileURLToPath(new URL('../',import.meta.url)),dir=fs.mkdtempSync(path.join(base,'工作/ui-')),pageFile=path.join(dir,'index.html')
fs.copyFileSync(path.join(base,'02-产品/取景交互样机.html'),pageFile)
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
 const page=await browser.newPage({offline:true,acceptDownloads:true,viewport:{width:390,height:844}})
 page.setDefaultTimeout(4000)
 const errors=[],net=[],check={browser:browser.version(),layouts:[],net,errors}
 page.on('pageerror',e=>errors.push(e.message))
 page.on('request',r=>{if(r.url().startsWith('http'))net.push(r.url())})
 await page.goto(pathToFileURL(pageFile).href)
 const btn=key=>page.locator('#'+key),click=k=>btn(k).click(),text=k=>btn(k).textContent()
 for(const [width,height] of [[390,844],[320,568],[375,667],[430,932],[768,1024],[844,390],[1024,768],[1440,900]]){
  await page.setViewportSize({width,height})
  if([390,320,844,1440].includes(width))await page.screenshot({path:path.join(base,'工作',width+'.png')})
  const metrics=await page.evaluate(()=>{const box=id=>document.querySelector(id).getBoundingClientRect(),v=box('#frame'),g=box('#guides')
   return {width:innerWidth,height:innerHeight,scrollX:document.documentElement.scrollWidth-innerWidth,shutterBottom:Math.ceil(box('#shutter').bottom),guideDiff:Math.abs(v.width-g.width)+Math.abs(v.height-g.height),ratio:+(v.width/v.height).toFixed(3),buttonsSmall:[...document.querySelectorAll('button:not([hidden])')].filter(q=>q.offsetHeight>0&&q.offsetHeight<44).length}})
  check.layouts.push(metrics)
  assert.equal(metrics.scrollX,0);assert(metrics.guideDiff<1);assert(Math.abs(metrics.ratio-.75)<.01);assert(metrics.shutterBottom<=height);assert.equal(metrics.buttonsSmall,0)
 }
 await page.setViewportSize({width:390,height:844})
 await click('level');await click('level')
 assert.equal(await btn('guides').isVisible(),false)
 await click('level');await click('shutter')
 assert.equal(await btn('select').isDisabled(),true)
 assert.equal(await btn('guides').isVisible(),false)
 await click('reject');assert.match(await text('progress'),/0 \/ 16/)
 await click('shutter');await click('keep');await click('later')
 await page.reload();assert.match(await text('progress'),/1 \/ 16/);assert.match(await text('location'),/A03/);assert.match(await text('summary'),/稍后拍 1/)
 await click('slots');await page.locator('[data-ix="0"]').click();await click('shutter');await click('keep');assert.match(await text('progress'),/1 \/ 16/)
 await click('clear');assert.match(await text('progress'),/0 \/ 16/);await click('clear');assert.match(await text('progress'),/1 \/ 16/)
 await click('slots');await page.locator('[data-ix="15"]').click();assert.equal(await text('purpose'),'独立留验')
 const scenes=await page.evaluate(()=>cfg.scenes.map(s=>s.id))
 let count=0
 for(const v of scenes){
  await btn('select').selectOption(v)
  assert.equal(await btn('map').isVisible(),['group','orbit'].includes(v))
  assert.equal(await btn('drawing').isVisible(),!['group','glass'].includes(v))
  if(v==='glass'||v==='relief'||v==='space')await page.screenshot({path:path.join(base,'工作',v+'.png')})
  const n=await page.evaluate(()=>{let n=0;for(const [i,q] of route().slots.entries()){
    cur().i=i;render()
    if(el('guides').innerHTML.length<10||el('action').textContent!==q.cue||document.documentElement.scrollWidth>innerWidth||el('shutter').getBoundingClientRect().bottom>innerHeight)throw new Error(q.id)
    n++
   }return n})
  count+=n
 }
 assert.equal(count,111)
 await btn('select').selectOption('orbit')
 await page.evaluate(()=>{for(let i=0;i<72;i++){el('shutter').click();el('keep').click()}})
 assert.match(await text('progress'),/已选齐/)
 const [download]=await Promise.all([page.waitForEvent('download'),click('save')])
 const result=JSON.parse(fs.readFileSync(await download.path(),'utf8'))
 assert.equal(result.kind,'simulation-only');assert.equal(result.scenes[0].adopt.A01,2)
 assert.equal(Object.keys(result.scenes[1].adopt).length,72)
 assert.equal(errors.length+net.length,0)
 fs.mkdirSync(path.join(base,'05-核验'),{recursive:true})
 fs.writeFileSync(path.join(base,'05-核验/样机实测.json'),JSON.stringify({...check,scenes,count,offline:true,checks:['辅助开淡关','取消与采用','稍后拍','复拍不重计','重载恢复','撤销重置','独立留验标记','72项走完','JSON演练导出']},null,2))
 console.log('PASS',count,check.layouts.length)
}finally{await browser.close()}
