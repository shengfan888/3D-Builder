import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {existsSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const root=path.dirname(fileURLToPath(import.meta.url))
const url=pathToFileURL(path.join(root,'细节校对.html')).href
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--disable-background-networking']})
try{
 for(const [width,height] of [[1330,891],[390,844]]){
  const page=await browser.newPage({viewport:{width,height},offline:true})
  const errors=[]
  page.on('pageerror',err=>errors.push(String(err)))
  page.on('request',q=>{if(q.url()!==url&&!q.url().startsWith('data:'))errors.push(q.url().slice(0,150))})
  await page.goto(url)
  const click=(s,k)=>page.locator(s+' button').nth(k).click()
  const loaded=()=>page.evaluate(async()=>{await Promise.all([...document.images].map(i=>i.decode()));await new Promise(r=>requestAnimationFrame(r));return ![...document.images].some(i=>!i.naturalWidth||parseFloat(i.style.height)<=1)&&document.documentElement.scrollWidth<=innerWidth+1})
  const shot=n=>page.screenshot({path:path.join(root,'screen-'+n+'-'+width+'.png')})
  assert(await loaded());await shot('front')
  await page.locator('.pane').nth(1).click();assert(await page.locator('body.magnified').count())
  await page.keyboard.press('Escape')
  for(let i=0;i<12;i++){
    await click('aside',i);await click('.switch',0);assert(await loaded());await click('.switch',1);assert(await loaded())
  }
  await click('nav',1);assert(await loaded());await shot('boot')
  await click('.switch',1);assert(await loaded());assert(await page.evaluate(()=>document.images[0].src===document.images[1].src))
  await click('nav',2)
  for(let i=0;i<7;i++){await click('aside',i);assert(await loaded())}
  assert.deepEqual(errors,[])
  console.log(width,'12 comparisons at two cameras, two boot tests and 7 paired WebGL renders loaded correctly')
  await page.close()
 }
}finally{await browser.close()}
