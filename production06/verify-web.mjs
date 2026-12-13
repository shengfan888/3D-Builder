// Trusted, local verifier. No file routes or web server. A known HTML template consumes binary data.
import { readFileSync as read, writeFileSync as write, existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath,pathToFileURL } from 'node:url'
import { createRequire } from 'node:module'
import { createHash } from 'node:crypto'
import { chromium } from '../web/node_modules/playwright-core/index.mjs'
import assert from 'node:assert/strict'
const require=createRequire(import.meta.url)
const validator=require('../web/node_modules/gltf-validator')
const src=path.dirname(fileURLToPath(import.meta.url))
const work=path.resolve(process.argv[2])
const root=path.join(src,'..','web','node_modules','three')
const raw=read(path.join(work,'sealed','cup.glb'))
const sha=b=>createHash('sha256').update(b).digest('hex')
const report=await validator.validateBytes(new Uint8Array(raw),{maxIssues:200})
write(path.join(work,'validation.json'),JSON.stringify(report,null,2),{flag:'wx'})
assert.equal(report.issues.numErrors,0)
const files={model:raw.toString('base64')}
for(const [id,name] of Object.entries({module:'build/three.module.js',core:'build/three.core.js',
    utils:'examples/jsm/utils/BufferGeometryUtils.js',rig:'examples/jsm/utils/SkeletonUtils.js',
    loader:'examples/jsm/loaders/GLTFLoader.js',orbit:'examples/jsm/controls/OrbitControls.js'}))
    files[id]=read(path.join(root,name)).toString('base64')
const content=read(path.join(src,'viewer.html'),'utf8')
 .replace('@@CSS@@',()=>read(path.join(src,'..','开源验证03','indexing','ui.css'),'utf8'))
 .replace('@@FILES@@',()=>JSON.stringify(files))
 .replace('@@LICENSE@@',()=>read(path.join(root,'LICENSE'),'utf8'))
const target=path.join(work,'viewer.html')
write(target,content,{flag:'wx'})
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
assert(executablePath)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,
 args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
const evidence={browser:browser.version(),glb:sha(raw),html:sha(read(target)),errors:report.issues.numErrors,warnings:report.issues.numWarnings,views:[]}
try{
 for(const [width,height,key] of [[1152,820,'desktop'],[390,844,'phone']]){
    const page=await browser.newPage({viewport:{width,height},offline:true,deviceScaleFactor:1})
    const errors=[]
    page.setDefaultTimeout(16000)
    page.on('pageerror',e=>errors.push(e.message))
    page.on('request',req=>{if(!req.url().startsWith('blob:')&&req.url()!==pathToFileURL(target).href)errors.push(req.url().slice(0,100))})
    await page.goto(pathToFileURL(target).href)
    await page.waitForFunction(()=>window.assetRead||window.assetError)
    assert.equal(await page.evaluate(()=>window.assetError),undefined)
    const snapshot=()=>page.evaluate(()=>window.assetRead())
    const first=await snapshot()
    assert(first.hasVessel&&first.covered>4&&first.handleX>0)
    await page.screenshot({path:path.join(work,key+'.png')})
    await page.mouse.move(width*.35,height*.52)
    await page.mouse.down()
    await page.mouse.move(width*.66,height*.52,{steps:5})
    await page.mouse.up()
    const moved=await snapshot()
    assert(Math.abs(moved.handleX-first.handleX)>.04&&moved.covered>4)
    if(key==='desktop')await page.screenshot({path:path.join(work,'rotated.png')})
    await page.mouse.wheel(0,-120)
    await page.waitForFunction(()=>window.assetRead().zoom>1)
    const zoomed=await snapshot()
    await page.locator('#reset').click()
    await page.locator('#turn').click()
    await page.waitForFunction((from)=>Math.abs(window.assetRead().angle-from)>.025,first.angle)
    await page.locator('#turn').click()
    const spun=await snapshot()
    await page.locator('#reset').click()
    const reset=await snapshot()
    assert(Math.abs(reset.angle-first.angle)<1e-4&&Math.abs(reset.handleX-first.handleX)<1e-4&&reset.zoom===1)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    assert.deepEqual(errors,[])
    evidence.views.push({width,height,first,moved,zoomed,spun,reset,errors})
    await page.close()
 }
}finally{await browser.close()}
write(path.join(work,'web.json'),JSON.stringify(evidence,null,2),{flag:'wx'})
console.log('Web verified',evidence.browser,evidence.errors,evidence.views.length)
