import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {existsSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=fileURLToPath(new URL('../',import.meta.url))
const b=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
 const p=await b.newPage({offline:true,viewport:{width:1344,height:1100}})
 p.on('pageerror',e=>console.log('Page error',e.message));p.on('console',m=>{if(m.type()==='error')console.log('Error',m.text().slice(0,150))})
 await p.goto(pathToFileURL(path.join(root,'inspect/overview.html')).href)
 for(const [mode,name] of Object.entries({color:'01-实拍与模型',clay:'02-同机位灰模',gain:'03-深度改善区域',extra:'04-容差补测',loss:'05-深度退步案例',eye:'06-眼部细节'})){
  await p.evaluate(async mode=>{draw(mode);await Promise.all([...document.images].map(img=>img.decode()));await document.fonts.ready},mode)
  await p.locator('body').screenshot({path:path.join(root,'交付',name+'.png')})
 }
}finally{await b.close()}
