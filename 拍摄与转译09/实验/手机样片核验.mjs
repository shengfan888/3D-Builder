import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {existsSync,readFileSync,writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const src=new URL('../手机样片/打开样片.html',import.meta.url)
const target=fileURLToPath(new URL('./网页核验/',import.meta.url))
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
for(const width of [1360,390,320]){
 const p=await browser.newPage({viewport:{width,height:920},offline:true})
 const errors=[]
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 p.on('pageerror',e=>errors.push(e.message))
 await p.goto(src.href)
 const links=await p.evaluate(()=>[...document.links].filter(a=>a.protocol==='file:').map(a=>a.href.split('#')[0]))
 for(const url of links)assert.ok(existsSync(fileURLToPath(url)))
 const check=await p.evaluate(()=>[document.body.scrollWidth,document.querySelector('#cloud').width,[...document.images].every(i=>i.naturalWidth>0)])
 console.log(width,check,errors)
 assert.equal(width,check[0]);assert.ok(check[2]);assert.deepEqual(errors,[])
 assert.ok(await p.isVisible('#cloud'))
 if(width===1360)await p.screenshot({path:target+'samples-top.png'})
 await p.locator('nav a[href="#room"]').click()
 const hash=async()=>{await p.waitForTimeout(100);return createHash('sha256').update(await p.evaluate(()=>document.querySelector('canvas').toDataURL())).digest('hex')}
 const a=await hash()
 await p.locator('#depth').click();await p.waitForFunction(()=>document.querySelector('#img').naturalWidth===240)
 await p.locator('#face').click()
 assert.notEqual(await hash(),a)
 await p.locator('#home').click();assert.equal(await hash(),a)
 await p.locator('#plus').click();assert.notEqual(await hash(),a)
 await p.locator('#minus').click();assert.equal(await hash(),a)
 await p.locator('#cloud').press('ArrowRight');assert.notEqual(await hash(),a)
 await p.locator('#rgb').click();await p.waitForFunction(()=>document.querySelector('#img').naturalWidth===1440)
 await p.locator('#home').click()
 await p.locator('nav a[href="#room"]').click()
 await p.waitForTimeout(100)
 if(width!==320)await p.screenshot({path:target+'samples-room-'+width+'.png'})
 assert.deepEqual(errors,[])
 await p.close()
}
}finally{await browser.close()}
