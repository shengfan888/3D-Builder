import { chromium } from '../../web/node_modules/playwright-core/index.mjs'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {dirname, join} from 'node:path'
import {tmpdir} from 'node:os'
import {copyFileSync, mkdtempSync, readFileSync, writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const base=dirname(fileURLToPath(import.meta.url))
const root=dirname(base)
const src=join(root,'工作流程设计.html')
const clone=join(mkdtempSync(join(tmpdir(),'flow04-')),'工作流程设计.html')
copyFileSync(src,clone)
const fingerprint=file=>createHash('sha256').update(readFileSync(file)).digest('hex')
const report={sha256:fingerprint(src),sameBytes:fingerprint(clone)===fingerprint(src),offline:true,viewports:[]}
assert(report.sameBytes)
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe'})
const content=file=>readFileSync(file,'utf8').replace(/^\ufeff/,'').replaceAll('\r\n','\n')
report.browser=browser.version()
try{
for(const [width,height,screenshot] of [[1440,920,'桌面'],[390,844,'手机'],[320,720,''],[760,900,'']]){
 const session=await browser.newContext({viewport:{width,height},acceptDownloads:true,offline:true,locale:'zh-CN'})
 const page=await session.newPage()
 const row={width,height,errors:[],extraRequests:[],switches:[],sections:[],downloadMatches:[]}
 const checkSize=async()=>{
  const overs=await page.evaluate(()=>[...document.querySelectorAll('body,.p-case,details,table,th,td,pre,.btn,.p-tabs,.p-heading')].filter(el=>el.getBoundingClientRect().width>0&&el.scrollWidth>el.clientWidth+2).map(el=>[el.className||el.tagName,el.textContent.slice(0,28),el.scrollWidth-el.clientWidth]).slice(0,6))
  assert.deepEqual(overs,[],JSON.stringify({width,overs}))
 }
 page.setDefaultTimeout(7000)
 page.on('pageerror',err=>row.errors.push(err.message))
 page.on('request',req=>{if(!req.url().startsWith(pathToFileURL(clone).href)&&!req.url().startsWith('data:'))row.extraRequests.push(req.url().slice(0,80))})
 await page.goto(pathToFileURL(clone).href)
 await page.evaluate(()=>document.fonts.ready)
 assert.equal(await page.locator('h1').count(),1)
 assert.equal(await page.locator('ol.p-steps > li').count(),20)
 assert.equal(await page.locator('details.p-article').count(),13)
 assert.equal(await page.locator('.p-evidence tbody tr').count(),36)
 assert.equal(await page.locator('details').count(),20)
 assert.equal(await page.locator('.p-gallery img').evaluateAll(a=>a.filter(x=>x.complete&&x.naturalWidth>0).length),3)
 assert(await page.evaluate(()=>{const a=Array.from(document.querySelectorAll('[id]'),e=>e.id);return a.length===new Set(a).size&&[...document.querySelectorAll('a[href^="#"]')].every(a=>document.getElementById(a.hash.slice(1)))}))
 if(screenshot)await page.screenshot({path:join(base,screenshot+'.png')})
 for(const i of [1,2,3,4,1]){
  await page.locator('#btn'+i).click()
  const active=page.locator('.p-case:visible')
  assert.equal(await active.count(),1)
  assert.equal(await active.getAttribute('id'),'case'+i)
  assert.equal(await page.locator('.p-tabs [aria-pressed=true]').getAttribute('aria-controls'),'case'+i)
  await active.locator('summary').click()
  assert(await active.locator('.p-text').isVisible())
  await checkSize()
  row.switches.push(i)
  await active.locator('summary').click()
 }
 for(const sec of ['doc1','doc4','doc5']){
  await page.locator('nav a[href="#'+sec+'"]').click()
  assert(await page.locator('#'+sec+'[open]').isVisible())
  row.sections.push(sec)
 }
 await page.locator('#expand').click()
 assert.equal(await page.locator('#manual details[open]').count(),6)
 await page.locator('#expand').click()
 assert.equal(await page.locator('#manual details[open]').count(),0)
 for(const [id,file] of [['task',join(root,'任务单.txt')],['csv',join(base,'判定用例.csv')]]){
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#'+id).click()])
  assert.equal(content(await download.path()),content(file))
  row.downloadMatches.push(download.suggestedFilename())
 }
 await page.evaluate(()=>document.querySelectorAll('details').forEach(d=>d.open=true))
 await checkSize()
 row.expanded=await page.locator('details[open]').count()
 await page.locator('.p-last a').click()
 assert(await page.evaluate(()=>document.documentElement.scrollTop<=2))
 await page.emulateMedia({media:'print'})
 row.printCases=await page.locator('.p-case:visible').count()
 assert.equal(row.printCases,4)
 assert.deepEqual(row.errors,[])
 assert.deepEqual(row.extraRequests,[])
 report.viewports.push(row)
 console.log(width,'OK')
 await session.close()
}
}finally{await browser.close()}
writeFileSync(join(base,'阅读版检查.json'),JSON.stringify(report,null,2))
