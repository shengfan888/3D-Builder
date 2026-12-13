import path from 'node:path'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {existsSync,mkdirSync,writeFileSync,readFileSync} from 'node:fs'
const root=fileURLToPath(new URL('../',import.meta.url)),out=path.join(root,'inspect')
mkdirSync(out,{recursive:true})
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
let mode=process.argv[2]||'input'
const page=await browser.newPage({viewport:{width:1280,height:960},offline:true})
try{
for(const [id,k] of [[1,'ape'],[6,'cat'],[9,'duck']]){
 const frames=JSON.parse(readFileSync(path.join(root,'source','test','00000'+id,'split.json'))).fit
 const rows=mode==='input'?[]:JSON.parse(readFileSync(path.join(root,'fit',k,'boxes.json')))
 for(let pass=0;pass<(mode==='input'?2:1);pass++){
 let w=mode==='input'?320:160,h=mode==='input'?240:160
 let q=frames.slice(pass*16,mode==='input'?pass*16+16:32).map((n,j)=>{
  const tag=n.toString().padStart(6,'0')+'.png',url='../fit/'+k+'/rgb/'+tag
  let [x,y]=rows[j]||[0,0]
  let maskfile=path.join(root,'fit',k,'masks',tag)
  const mask=mode!=='input'&&existsSync(maskfile)?'data:image/png;base64,'+readFileSync(maskfile).toString('base64'):''
  return '<div style="width:'+w+'px;height:'+h+'px"><img style="'+(mode==='input'?'width:320px':'width:640px;left:'+(80-x)+'px;top:'+(80-y)+'px')+'" src="'+url+'">'+(mode==='input'?'':'<i style="left:'+(80-x)+'px;top:'+(80-y)+'px;mask-image:url('+mask+')"></i>')+'<b>'+(j+pass*16)+'</b></div>'
 }).join('')
 const f=path.join(out,k+mode+pass+'.html')
 writeFileSync(f,'<meta charset=utf-8><style>body{margin:0;background:#fff;display:flex;flex-wrap:wrap;align-content:start}div{overflow:hidden;position:relative;outline:1px solid white}img,i{position:absolute;display:block}i{width:640px;height:480px;opacity:.4;background:lime;mask-mode:luminance}b{position:absolute;left:1px;background:white;font:12px Arial;color:#222;padding:2px}</style>'+q)
 await page.setViewportSize({width:1280,height:mode==='input'?960:640})
 await page.goto(pathToFileURL(f).href)
 await page.waitForTimeout(100)
 await page.screenshot({path:path.join(out,k+mode+pass+'.png')})
 }
}
}finally{await browser.close()}
