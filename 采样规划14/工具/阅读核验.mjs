import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const base=process.argv[2]||fileURLToPath(new URL('../',import.meta.url)),work=fileURLToPath(new URL('../工作/',import.meta.url))
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
const context=await browser.newContext({offline:true,viewport:{width:1440,height:900}})
const page=await context.newPage()
const bad=[],out=[],remote=new Set()
context.on('request',r=>{if(/^https?:/.test(r.url()))bad.push(r.url())})
page.on('pageerror',e=>bad.push(e.message))
await page.goto(pathToFileURL(path.join(base,'打开采样设计.html')).href)
const links=await page.locator('a').evaluateAll(nodes=>nodes.map(a=>a.getAttribute('href')))
for(const v of links){
 if(v.startsWith('#'))assert.equal(await page.locator(v).count(),1)
 else if(v.startsWith('https://'))remote.add(v)
 else assert(fs.existsSync(path.join(base,v)),v)
}
assert.equal(await page.locator('article').count(),13)
await page.locator('aside summary').click()
for(const [width,height] of [[1440,900],[390,844],[320,568],[768,1024]]){
 await page.setViewportSize({width,height});await page.evaluate(()=>scrollTo(0,0))
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 if([1440,390].includes(width))await page.screenshot({path:path.join(work,'doc'+width+'.png')})
 await page.locator('nav a').nth(7).click()
 assert(page.url().endsWith('#topic05'))
 await page.locator('nav a').nth(9).click()
 assert(page.url().endsWith('#topic07'))
 out.push(width)
}
const [shot]=await Promise.all([context.waitForEvent('page'),page.locator('.open').click()])
await shot.waitForLoadState()
assert.equal(await shot.locator('#cue').textContent(),'从正面拍全这三件')
assert.equal(bad.length,0)
const check={chapters:13,widths:out,browser:browser.version(),hrefs:links.length,external:remote.size,brokenLocal:0,offlineErrors:bad}
if(!process.argv[2])fs.writeFileSync(path.join(base,'05-核验/阅读器实测.json'),JSON.stringify(check,null,2))
console.log(check)
}finally{await browser.close()}
