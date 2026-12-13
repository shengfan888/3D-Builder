import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=fileURLToPath(new URL('../',import.meta.url)),dir=fs.mkdtempSync(path.join(root,'cache/guide-')),file=path.join(dir,'guide.html')
fs.copyFileSync(path.join(root,'结果/手机采样手册.html'),file)
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
 const page=await browser.newPage({offline:true,viewport:{width:390,height:844},acceptDownloads:true})
 const errors=[],net=[],results={}
 page.setDefaultTimeout(5200)
 page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 page.on('request',r=>{if(r.url().startsWith('http'))net.push(r.url())})
 await page.goto(pathToFileURL(file).href)
 const click=s=>page.locator(s).click(),content=s=>page.locator(s).textContent()
 assert.equal(await content('#code'),'A01')
 await click('#done');assert.equal(await content('#code'),'A02')
 await page.reload();assert.equal(await content('#code'),'A02')
 await click('#reset');assert.equal(await content('#code'),'A01');await click('#reset');assert.equal(await content('#code'),'A02')
 await click('#prev');await click('#done');assert.equal(await page.locator('.slot.done').count(),0)
 await click('[data-i="15"]');assert.equal(await content('#code'),'C02')
 await click('#done');assert.equal(await content('#code'),'A01')
 for(const n of [16,72]){
  if(n===72)await click('[data-plan="large"]')
  assert.equal(await page.locator('.slot').count(),n)
  const [dl]=await Promise.all([page.waitForEvent('download'),click('#save')])
  const txt=fs.readFileSync(await dl.path(),'utf8').replace(/^\uFEFF/,'')
  assert.equal(txt.split('\r\n').length,n+1)
  if(n===16)assert(txt.includes('"C02","是"'))
 }
 await click('[data-i="71"]');assert.equal(await content('#code'),'H24')
 await click('[data-plan="small"]')
 assert.equal(await page.locator('.slot.done').count(),1)
 for(const width of [320,360,390,590,640,780,1000,1440]){
  await page.setViewportSize({width,height:880})
  for(const name of ['plan','type','app']){
   await click('[data-tab="'+name+'"]')
   if(name==='type'){
    await page.locator('img').evaluate(img=>img.decode())
    for(let i=0;i<12;i++){
     await page.selectOption('#subject',String(i));assert.equal(await page.locator('dd').count(),4)
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width)
    }
   }
   const dims=await page.evaluate(()=>[document.documentElement.scrollWidth,document.querySelectorAll('button:enabled').length])
   results[width+'-'+name]=dims;assert.equal(dims[0],width)
   if(width===390||width===1440)await page.screenshot({path:path.join(root,'cache',name+width+'.png')})
  }
 }
 await click('[data-tab="plan"]')
 await page.evaluate(()=>{document.getElementById('reset').click();for(let i=0;i<16;i++)document.getElementById('done').click()})
 assert.equal(await page.locator('.slot.done').count(),16)
 assert.equal(net.length+errors.length,0)
 fs.writeFileSync(path.join(root,'结果/手册检查.json'),JSON.stringify({offline:true,errors,net,results,csv:[16,72],subjects:12},null,1))
 console.log('PASS',Object.keys(results).length,'viewport/tab combinations, 12 subjects, 2 CSV, offline and reload')
}finally{await browser.close()}
