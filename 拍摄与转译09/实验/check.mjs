import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {existsSync,readFileSync as read,writeFileSync as write,mkdirSync,copyFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import assert from 'node:assert/strict'
const base=path.dirname(fileURLToPath(import.meta.url)),dir=path.join(base,'网页核验')
mkdirSync(dir,{recursive:true})
const local=path.join(base,'../补拍机位.html')
const sandbox=path.join(dir,'single')
mkdirSync(sandbox,{recursive:true})
const dest=path.join(sandbox,'机位.html')
copyFileSync(local,dest)
const file=pathToFileURL(dest).href,output=[]
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
try{
for(const [width,height] of [[1440,940],[390,844]]){
 const p=await browser.newPage({viewport:{width,height},offline:true,deviceScaleFactor:1,acceptDownloads:true,reducedMotion:'reduce'})
 p.setDefaultTimeout(60000)
 const errors=[]
 p.on('pageerror',err=>errors.push(err.message))
 p.on('request',r=>{if(!/^(blob:|data:)/.test(r.url())&&r.url()!==file)errors.push('network')})
 await p.goto(file,{timeout:80000})
 await p.waitForFunction(()=>window.diagnoseShot||window.assetError)
 assert.equal(await p.evaluate(()=>window.assetError),undefined)
 const shot=name=>p.screenshot({path:path.join(dir,width+'-'+name+'.png'),fullPage:true})
 const stat=()=>p.evaluate(()=>[window.currentShot().id,...window.diagnoseShot(),document.documentElement.scrollWidth-innerWidth,document.querySelector('canvas').dataset.shot])
 await shot('start')
 const shots=[]
 for(const [plan,n] of [['main',16],['short',4],['more',6],['scan',72]]){
   await p.locator('[data-plan="'+plan+'"]').click()
   assert.equal(await p.locator('#jump option').count(),n)
   const test=plan==='scan'?[0,1,23,24,47,48,71]:Array.from({length:n},(_,i)=>i)
   for(const i of test){
     await p.selectOption('#jump',{index:i})
     const res=await stat()
     shots.push(res)
     assert(res[0]===res[5]&&res[1]>.004&&res[2]===564554&&res[3]===0&&res[4]<=0,JSON.stringify(res))
     if(width>400&&['B01','B02','B03','B04','B05','B06','D03','A05'].includes(res[0]))await shot(res[0])
     if(width<400&&res[0]==='B01')await shot('face')
   }
   const wait=p.waitForEvent('download')
   await p.click('#export')
   const d=await wait;const csv=read(await d.path(),'utf8').trim().split(/\r?\n/)
   assert.equal(csv.length,n+1)
   if(plan==='main'){assert.equal(csv.filter(l=>l.includes('禁止')).length,2)}
   if(width===1440)await d.saveAs(path.join(base,'../'+({main:'补拍16张',short:'先拍4张',scan:'扫描72张',more:'专项近照'})[plan]+'清单.csv'))
 }
 await p.click('[data-plan=short]');await p.click('#done')
 assert.equal((await stat())[0],'A02')
 await p.click('#prev');assert.equal(await p.textContent('#done'),'撤销已拍')
 await p.click('[data-plan=main]');assert.equal((await stat())[0],'A02')
 await p.reload();await p.waitForFunction(()=>window.diagnoseShot||window.assetError)
 assert.equal(await p.textContent('#done'),'撤销已拍')
 await p.click('#done');assert.equal(await p.locator('#bar').evaluate(n=>n.value),0)
 await p.locator('#next').click();await p.keyboard.press('ArrowRight');assert.equal((await stat())[0],'A03')
 assert.deepEqual(errors,[])
 console.log(width,shots.length,'ok',Math.min(...shots.map(t=>t[1])))
 output.push({width,height,shots,errors})
 await p.close()
}
const page=await browser.newPage({offline:true,viewport:{width:390,height:844}})
await page.addInitScript(()=>{const old=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return t.startsWith('webgl')?null:old.call(this,t,...a)}})
await page.goto(file)
await page.waitForFunction(()=>!!window.assetError)
await page.click('#next')
assert.equal(await page.evaluate(()=>window.currentShot().id),'A02')
await page.close()
write(path.join(dir,'tested.json'),JSON.stringify({browser:browser.version(),sha256:createHash('sha256').update(read(local)).digest('hex'),output,noWebGL:true},null,2))
}finally{await browser.close()}
