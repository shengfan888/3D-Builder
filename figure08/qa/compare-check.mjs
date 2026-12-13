import { chromium } from '../../web/node_modules/playwright-core/index.mjs'
import assert from 'node:assert/strict'
import {existsSync,writeFileSync,readFileSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {createHash} from 'node:crypto'
import path from 'node:path'
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..')
const file=path.join(root,'四向对照.html')
const url=pathToFileURL(file).href
const result={sha256:createHash('sha256').update(readFileSync(file)).digest('hex'),views:[]}
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--disable-background-networking']})
try{
 for(const [width,height] of [[1440,910],[390,844]]){
  const p=await browser.newPage({offline:true,viewport:{width,height}})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('request',r=>{if(r.url()!==url&&!r.url().startsWith('data:'))errors.push('unexpected request')})
  await p.goto(url,{timeout:90000})
  await p.waitForFunction(()=>document.querySelector('#render').complete)
  const items=[]
  for(let mode=0;mode<2;mode++){
   await p.locator('#modes button').nth(mode).click()
   for(let i=0;i<4;i++){
    await p.locator('#tabs button').nth(i).click()
    const state=await p.evaluate(async()=>{
      const q=Array.from(document.images)
      await Promise.all(q.map(m=>m.decode()))
      return [document.querySelector('#tag').textContent,q.map(x=>x.naturalWidth),document.documentElement.scrollWidth<=innerWidth,q[1].src!==q[2].src,
      Array.from(document.querySelectorAll('button')).every(el=>el.getBoundingClientRect().right<=innerWidth+1)]
    })
    assert.equal(state[0],'原片 '+[7,6,4,5][i])
    assert(state[1].every(n=>n>650))
    assert(state[2]&&state[3]&&state[4],JSON.stringify(state))
    items.push(state)
    if(i===0&&mode===0)await p.screenshot({path:path.join(root,'evidence/compare-'+width+'.png')})
    await p.locator('#render').click()
    assert(await p.evaluate(()=>document.body.classList.contains('zoom')))
    await p.keyboard.press('Escape')
    await p.locator('#swap').click()
    assert.equal(await p.getAttribute('#render','alt'),'第一版渲染')
    await p.keyboard.press('Space')
    assert.equal(await p.getAttribute('#render','alt'),'第二版渲染')
   }
  }
  await p.keyboard.press('ArrowRight')
  assert.equal(await p.textContent('#tag'),'原片 7')
  assert.deepEqual(errors,[])
  result.views.push({width,height,items,errors})
  await p.close()
 }
}finally{await browser.close()}
writeFileSync(path.join(root,'evidence/compare.json'),JSON.stringify(result,null,2))
console.log('Verified offline comparison',result.views.map(v=>[v.width,v.items.length]))
