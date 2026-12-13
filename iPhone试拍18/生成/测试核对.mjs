import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const root=fileURLToPath(new URL('../',import.meta.url)),out=path.join(root,'检查')
fs.mkdirSync(out,{recursive:true})
const app=process.argv[2]||path.join(root,'FrameKit')
const page=pathToFileURL(path.join(app,'先打开我.html')).href
const exe=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync)
const browser=await chromium.launch({headless:true,executablePath:exe,chromiumSandbox:true})
try{
 const p=await browser.newPage({offline:true,viewport:{width:1260,height:1000}})
 const issues=[],cases=[],screens=[[1260,1000],[390,844],[320,588],[1024,768]]
 p.on('pageerror',e=>issues.push(e.message))
 p.on('request',r=>{if(!r.url().startsWith('file:'))issues.push(r.url())})
 p.on('console',m=>{if(m.type()==='error')issues.push(m.text().slice(0,250))})
 p.setDefaultTimeout(4000)
 await p.goto(page)
 for(const [width,height] of screens){
  await p.setViewportSize({width,height})
  for(const name of ['install','test','verify']){
   await p.locator('[data-panel='+name+']').click()
   await p.locator('#'+name).waitFor({state:'visible'})
   if(!process.argv[2]&&width===1260&&name!=='verify')await p.screenshot({path:path.join(out,name+'.png'),fullPage:true})
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth+1))
   assert(await p.evaluate(()=>Array.from(document.images).every(i=>i.naturalWidth>0)))
  }
 }
 const photos=Array.from({length:6},(_,i)=>({buffer:fs.readFileSync(path.join(app,'FrameKit/Examples/arch'+i+'.jpg')),name:'试拍一_20261213_143052_00'+(i+1)+'.JPG',mimeType:'image/jpeg'}))
 const record={schema:'FrameKit-1',group:'试拍一_20261213_143052',frames:photos.map(({name,buffer},i)=>({name,number:i+1,bytes:buffer.length,width:820,height:898,guideVisible:i!==1,sha256:createHash('sha256').update(buffer).digest('hex')}))}
 const put=async r=>p.locator('#json').setInputFiles({name:'模拟手机.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(r))})
 const check=async (items,msg)=>{
  await p.locator('#photos').setInputFiles(items)
  await p.waitForFunction(x=>document.querySelector('#out').textContent.includes(x),msg)
  cases.push(await p.locator('#out').textContent())
 }
 await p.setViewportSize({width:1250,height:930})
 await put(record);await check([...photos].reverse(),'全部 6 张')
 if(!process.argv[2])await p.screenshot({path:path.join(out,'核对演练.png'),fullPage:true})
 await check(photos.slice(0,4),'4 / 6')
 const changed=Buffer.from(photos[0].buffer);changed[55]^=43
 await check([{...photos[0],buffer:changed},...photos.slice(1)],'5 / 6')
 assert((await p.locator('#list').textContent()).includes('内容改变'))
 await check([...photos,{...photos[0],name:'other.jpg'}],'额外文件')
 await check([...photos,photos[0]],'同名文件')
 await put({schema:'FrameKit-1',frames:[]})
 await p.waitForFunction(()=>document.querySelector('#out').textContent.includes('记录无效'))
 await put(record);await check(photos,'全部 6 张')
 console.log(screens.length,cases,issues)
 if(!process.argv[2])fs.writeFileSync(path.join(out,'Mac核对页测试.json'),JSON.stringify({screens,cases,issues,input:'6 original guide renders and locally generated test JSON'},null,2))
 assert.equal(issues.length,0)
}finally{await browser.close()}
