import { readFileSync as read, writeFileSync as write, existsSync, mkdirSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath,pathToFileURL } from 'node:url'
import { createHash } from 'node:crypto'
import { chromium } from '../web/node_modules/playwright-core/index.mjs'
import assert from 'node:assert/strict'
const src=path.dirname(fileURLToPath(import.meta.url))
const [run,trial]=process.argv.slice(2)
assert([run,trial].every(n=>/^[a-z0-9-]+$/.test(n)))
const origin=path.resolve(src,'../../3D-Builder-Runs/jobs/figures-08/review',run)
const work=path.join(origin,trial)
mkdirSync(work)
const root=path.join(src,'..','web','node_modules','three')
const raw=read(path.join(origin,'web.glb'))
const sha=b=>createHash('sha256').update(b).digest('hex')
const report=JSON.parse(read(path.join(origin,'pack.json')))
assert.equal(report.web.sha256,sha(raw));assert.equal(report.web.errors,0)
const files={model:raw.toString('base64')}
for(const [id,name] of Object.entries({module:'build/three.module.js',core:'build/three.core.js',
    utils:'examples/jsm/utils/BufferGeometryUtils.js',rig:'examples/jsm/utils/SkeletonUtils.js',
    loader:'examples/jsm/loaders/GLTFLoader.js',orbit:'examples/jsm/controls/OrbitControls.js',
    decoder:'../meshoptimizer/meshopt_decoder.mjs',room:'examples/jsm/environments/RoomEnvironment.js'}))
    files[id]=read(path.join(root,name)).toString('base64')
const content=read(path.join(src,'viewer.html'),'utf8')
 .replace('@@FILES@@',()=>JSON.stringify(files))
 .replace('@@LICENSE@@',()=>['LICENSE','../meshoptimizer/LICENSE.md'].map(x=>read(path.join(root,x),'utf8')).join('\n'))
const target=path.join(work,'viewer.html')
write(target,content,{flag:'wx'})
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
assert(executablePath)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,
 args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
const evidence={browser:browser.version(),glb:sha(raw),html:sha(read(target)),views:[]}
try{
 for(const [width,height,key] of [[1220,900,'desktop'],[390,844,'phone']]){
    const page=await browser.newPage({viewport:{width,height},offline:true,deviceScaleFactor:1})
    const errors=[]
    page.setDefaultTimeout(60000)
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,350))})
    page.on('request',req=>{if(!/^(blob:|data:)/.test(req.url())&&req.url()!==pathToFileURL(target).href)errors.push(req.url().slice(0,100))})
    await page.goto(pathToFileURL(target).href)
    await page.waitForFunction(()=>window.assetRead||window.assetError)
    assert.equal(await page.evaluate(()=>window.assetError),undefined)
    const shot=v=>page.screenshot({path:path.join(work,v+'.png')})
    const snap=()=>page.evaluate(()=>window.assetRead())
    const first=await snap()
    console.log(key,first)
    await shot(key)
    assert.equal(first.triangles,report.web.triangles)
    assert(first.visible.length===5&&first.covered>.025)
    const click=selector=>page.locator(selector).click()
    await page.mouse.move(width*.37,height*.52)
    await page.mouse.down()
    await page.mouse.move(width*.64,height*.52,{steps:3})
    await page.mouse.up()
    const moved=await snap()
    assert(Math.abs(moved.angle-first.angle)>.18&&moved.covered>.013)
    await page.mouse.wheel(0,-140)
    await page.waitForFunction(()=>window.assetRead().zoom>1)
    const zoomed=await snap()
    await click('#reset')
    await click('[data-view="side"]')
    const side=await snap()
    assert(side.angle>1&&side.covered>.015)
    await click('[data-view="back"]')
    const back=await snap()
    assert(Math.abs(back.angle)>2.7)
    if(key==='desktop')await shot('back')
    const parts=[]
    for(const p of ['HERO','BLUE','DOME','PLINTH','ALL']){
      await click('[data-part="'+p+'"]')
      const s=await snap()
      assert.equal(s.part,p); assert(s.covered>.02)
      assert.equal(s.visible.length,p==='ALL'?5:p==='HERO'?2:1)
      if(p!=='ALL')assert(s.visible.includes(p))
      parts.push(s)
      if((key==='desktop'&&p!=='ALL')||(key==='phone'&&p==='DOME'))await shot(key+'-'+p)
    }
    const macro=[]
    for(const id of (key==='desktop'?['HERO','BLUE','DOME','PLINTH']:['HERO','DOME'])){
      await click('[data-part="'+id+'"]')
      for(const num of [0,1]){
        await click('#macro')
        const d=await snap()
        assert(d.part===id && d.face!=='front' && d.covered>.015,JSON.stringify(d))
        macro.push(d)
        await shot(key+'-'+id+'-'+num)
      }
    }
    await click('[data-part="ALL"]')
    await click('#in')
    assert((await snap()).zoom>1.1)
    await click('#out')
    assert(Math.abs((await snap()).zoom-1)<.0001)
    await click('#turn')
    await page.waitForFunction(()=>Math.abs(window.assetRead().angle)>.018)
    await click('#turn')
    const spun=await snap()
    assert(!spun.spinning)
    await click('#reset')
    const reset=await snap()
    assert(Math.abs(reset.angle-first.angle)<1e-4&&Math.abs(reset.zoom-1)<1e-4)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&Array.from(document.querySelectorAll('button')).every(b=>b.getBoundingClientRect().left>=0&&b.getBoundingClientRect().right<=innerWidth+1)))
    assert.deepEqual(errors,[])
    evidence.views.push({width,height,first,moved,zoomed,side,back,parts,macro,spun,reset,errors})
    await page.close()
 }
}finally{await browser.close()}
write(path.join(work,'web.json'),JSON.stringify(evidence,null,2),{flag:'wx'})
console.log('Verified offline',evidence.browser,evidence.views.length)
