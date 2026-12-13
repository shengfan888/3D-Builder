import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
const root=fileURLToPath(new URL('../',import.meta.url)),target=path.join(root,'FrameKit/FrameKit')
const examples=path.join(target,'Examples'),assets=path.join(target,'Assets.xcassets')
const icons=path.join(assets,'AppIcon.appiconset')
fs.mkdirSync(examples,{recursive:true});fs.mkdirSync(icons,{recursive:true})
const exe=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync)
const browser=await chromium.launch({headless:true,executablePath:exe,chromiumSandbox:true})
try{
 const p=await browser.newPage({offline:true,viewport:{width:1100,height:1080},reducedMotion:'reduce'})
 await p.goto(pathToFileURL(path.join(root,'../通用取景15/打开取景练习.html')).href)
 const series=await p.evaluate(()=>{
   const c=document.createElement('canvas')
   c.style.cssText='width:900px;height:400px;background:#f0ece3;position:fixed;top:0'
   document.body.append(c)
   const out={}
   for(ri=0;ri<4;ri++){
     version=0
     for(at=0;at<route().steps.length;at++){
       const from=poses[keyAt(Math.max(0,at-1))],to=poses[keyAt(at)]
       paintMap(c,from,to,current()[0],route().key,1)
       const key=route().skins[0]+at
       out[key]=[shots[keyAt(at)],c.toDataURL('image/png')]
     }
   }
   return out
 })
 for(const [key,[photo,plan]] of Object.entries(series)){
   fs.writeFileSync(path.join(examples,key+'.jpg'),Buffer.from(photo.split(',')[1],'base64'))
   fs.writeFileSync(path.join(examples,key+'-map.png'),Buffer.from(plan.split(',')[1],'base64'))
 }
 const app=await browser.newPage({offline:true,viewport:{width:1024,height:1024}})
 await app.setContent('<style>body{margin:0;background:#faf8f3}</style><svg width="1024" height="1024" viewBox="0 0 32 32"><rect width="32" height="32" fill="#0b5950"/><g fill="none" stroke="#fffdf4" stroke-width="2.15" stroke-linecap="round"><path d="M5 11V8a3 3 0 013-3h3M21 5h3a3 3 0 013 3v3M27 21v3a3 3 0 01-3 3h-3M11 27H8a3 3 0 01-3-3v-3"/><ellipse cx="16" cy="16" rx="9.7" ry="4.15" transform="rotate(-34 16 16)" stroke-width="1.3"/></g><circle cx="16" cy="16" r="3.2" fill="#ff8751"/></svg>')
 await app.screenshot({path:path.join(icons,'FrameKit.png')})
 const info={author:'xcode',version:1}
 fs.writeFileSync(path.join(icons,'Contents.json'),JSON.stringify({images:[{filename:'FrameKit.png',idiom:'universal',platform:'ios',size:'1024x1024'}],info},null,2))
 fs.writeFileSync(path.join(assets,'Contents.json'),JSON.stringify({info},null,2))
 console.log(Object.keys(series).length,'examples and diagrams')
}finally{await browser.close()}

