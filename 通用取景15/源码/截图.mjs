import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const base=fileURLToPath(new URL('../',import.meta.url))
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
try{
let page=await browser.newPage({offline:true,hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce'})
page.on('pageerror',e=>console.log(e.message))
page.setDefaultTimeout(3000)
const tap=s=>page.locator(s).tap(),snap=async n=>{await page.waitForTimeout(90);await page.screenshot({path:path.join(base,'工作',n+'.png'),fullPage:true})}
const size=(width,height)=>page.setViewportSize({width,height})
await page.goto(pathToFileURL(path.join(base,'打开取景练习.html')).href)
for(let [w,h] of [[1440,900],[1280,720],[844,390],[320,568],[390,844]]){
 await size(w,h);await snap(w+'');console.log(w,await page.evaluate(()=>[document.body.scrollWidth,document.body.scrollHeight]))
}
await tap('#next');await snap('步2');await tap('#map');await snap('大图');await tap('#close')
await tap('#switch');await snap('木椅');await page.evaluate(()=>{at=4;appearance()});await snap('高位')
await tap('#route');await snap('选择');await tap('[data-r="1"]');await tap('#next');await snap('沿拍')
await tap('#route');await tap('[data-r="2"]');await page.evaluate(()=>{at=3;appearance()});await snap('转角')
await tap('#route');await tap('[data-r="3"]');await page.evaluate(()=>{at=2;appearance()});await snap('近处')
await tap('#switch');await snap('木细');await tap('#help');await snap('遇到');await tap('#close')
await tap('#list');await snap('清单');await tap('#close')
await tap('#compare');await snap('照片')
}finally{await browser.close()}
