import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const root=fileURLToPath(new URL('../',import.meta.url)),work=path.join(root,'工作'),base=process.argv[2]||root
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
const page=await browser.newPage({offline:true,hasTouch:true,reducedMotion:'reduce',acceptDownloads:true,viewport:{width:390,height:844}})
page.setDefaultTimeout(4000)
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())})
await page.goto(pathToFileURL(path.join(base,'02-产品/移动取景样机.html')).href)
const tap=s=>page.locator(s).tap(),read=s=>page.locator(s).textContent(),sn=k=>page.screenshot({path:path.join(work,'simple-'+k+'.png')})
const widths=[[390,844],[320,568],[375,667],[430,932],[768,1024],[844,390],[568,320],[1024,768],[1440,900]]
for(const [width,height] of widths){
 await page.setViewportSize({width,height})
 if([390,320,844,1440].includes(width))await sn(width)
 const bad=await page.evaluate(()=>{const out=[],r=sel=>document.querySelector(sel).getBoundingClientRect()
 const home=r('#simulate')
 for(let j=0;j<tasks.length;j++){
 memo.n=j
 for(let i=0;i<steps().length;i++){
 cur().step=i;render()
 const b=r('#simulate'),p=r('#paper')
 if(Math.abs(p.width/p.height-.75)>.005||Math.abs(b.y-home.y)>.2||r('#status').bottom>innerHeight||b.bottom>innerHeight||document.documentElement.scrollWidth>innerWidth||r('#step').bottom>r('#cue').top+1||r('#cue').bottom>b.top||b.height<44)out.push([j,i])
 }
 }
 memo={n:0,sets:tasks.map(blank)};render();return out})
 assert.deepEqual(bad,[],String(width)+JSON.stringify(bad.slice(0,3)))
}
await page.setViewportSize({width:390,height:844})
await tap('#toggle');assert.equal(await page.locator('#lines path').count(),0);await tap('#toggle');assert.equal(await page.locator('#lines path').count(),1)
const urls=new Set()
for(let i=0;i<4;i++){urls.add(await page.locator('#photo').getAttribute('src'));await tap('#simulate');if(i===0)await sn('next')}
assert.equal(urls.size,4);assert.equal(await read('#result'),'已记录 4 张示例')
await sn('end')
const [dl]=await Promise.all([page.waitForEvent('download'),tap('#next')])
assert(fs.readFileSync(await dl.path(),'utf8').includes('透明罩'))
await tap('[data-edit="0"]');await tap('#last');assert.equal(await read('#result'),'已记录 4 张示例')
await tap('[data-edit="1"]');await tap('#simulate');assert.equal(await read('#result'),'已记录 4 张示例')
await tap('#again');await tap('#again');assert.equal(await read('#result'),'已记录 4 张示例')
await tap('#again');await tap('#return');await tap('#simulate');await tap('#last');assert.match(await read('#progress'),/已拍 0/)
await tap('#simulate');await tap('#later');await page.reload();assert.match(await read('#step'),/第 3/)
await tap('#simulate');await tap('#simulate');assert.match(await read('#result'),/补 1/);await sn('missing')
await tap('#next');await tap('#simulate');assert.match(await read('#result'),/已记录 4/)
for(let j=1;j<7;j++){
 await tap('#swap')
 if(j===1)await sn('objects')
 await tap('[data-pick="'+j+'"]')
 const n=await page.evaluate(()=>steps().length)
 for(let i=0;i<n;i++)await tap('#simulate')
 assert.equal(await read('#result'),'已记录 '+n+' 张示例')
}
await tap('#swap');await tap('[data-pick="0"]')
assert.match(await read('#result'),/已记录 4/)
await page.locator('a').click()
await page.waitForSelector('#saying')
assert.equal(errors.length,0)
const report={browser:browser.version(),widths,offline:true,examples:7,groupOriginals:urls.size,actionsToSummary:4,checks:['七组正常完成','上一步','重新开始可撤销','跳过和补拍','重载续拍','重拍与取消','保存文本','进阶入口'],errors}
if(!process.argv[2])fs.writeFileSync(path.join(root,'05-核验/直接拍实测.json'),JSON.stringify(report,null,2))
console.log('PASS',report.actionsToSummary,report.examples,report.widths.length)
}finally{await browser.close()}
