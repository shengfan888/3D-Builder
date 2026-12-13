import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {existsSync,readFileSync as read,writeFileSync as write} from 'node:fs'
import {createHash} from 'node:crypto'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import assert from 'node:assert/strict'
const base=path.dirname(fileURLToPath(import.meta.url)),dir=path.join(base,'网页核验')
const local=path.join(base,'../随身手册.html')
const file=pathToFileURL(local).href,output=[]
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--disable-background-networking']})
try{
for(const [width,height] of [[1440,940],[390,844],[320,650]]){
 const p=await browser.newPage({viewport:{width,height},offline:true,deviceScaleFactor:1,acceptDownloads:true,reducedMotion:'reduce'})
 await p.goto(file)
 const result=await p.evaluate(()=>({
  links:[...document.links].map(a=>a.getAttribute('href')).filter(x=>!x.startsWith('https:')&&!x.startsWith('#')),
  missing:[...document.links].filter(a=>a.hash&&a.protocol==='file:'&&!document.getElementById(a.hash.slice(1))).length,
  scroll:document.body.scrollWidth,allSections:document.querySelectorAll('article h3').length,
  tables:document.querySelectorAll('table').length, broken:document.body.innerText.includes(']('), rows:document.querySelectorAll('table tbody tr').length,
  overflowing:[...document.querySelectorAll('td,th,nav,li,article,p')].filter(e=>e.scrollWidth>e.clientWidth+2).length}))
 assert.equal(result.scroll,width)
 assert.equal(result.overflowing,0)
 assert.equal(result.missing,0)
 assert.equal(result.broken,false)
 assert.equal(result.allSections,11)
 assert.equal(result.tables,12)
 assert.ok(result.links.every(s=>existsSync(path.resolve(base,'..',s))))
 if(width!==320)await p.screenshot({path:path.join(dir,'handbook'+width+'.png')})
 for(let target of ['#v3','#p3','#p4','#v4','#p2','#top']){
  await p.locator('a[href="'+target+'"]').first().click()
  const y=await p.locator(target).evaluate(e=>e.getBoundingClientRect().top)
  if(target!=='#top')assert.ok(y>=53 && y<90,String(y))
  if(width===390&&target==='#v3')await p.screenshot({path:path.join(dir,'mobile-choice.png')})
 }
 output.push({width,height,...result})
 await p.close()
}
write(path.join(dir,'handbook.json'),JSON.stringify({browser:browser.version(),sha256:createHash('sha256').update(read(local)).digest('hex'),output},null,2))
console.log(output.map(x=>[x.width,x.tables,x.rows,x.overflowing]))
}finally{await browser.close()}
