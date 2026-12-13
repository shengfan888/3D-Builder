import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {readFileSync as read,writeFileSync as write,existsSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=fileURLToPath(new URL('../',import.meta.url))
let html='<style>body{margin:0;line-height:0}img{width:320px;outline:1px solid #bbb}</style>'
for(let [id,k] of [[6,'cat'],[9,'duck'],[1,'ape']]){
 const ids=JSON.parse(read(path.join(root,'source/test/00000'+id+'/split.json'))).hold
 for(let i of ids)html+='<img src="../hold/'+k+'/rgb/'+String(i).padStart(6,'0')+'.png">'
 html+='<br>'
}
const f=path.join(root,'inspect/hold.html');write(f,html)
const b=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
const p=await b.newPage({offline:true,viewport:{width:1920,height:720}})
await p.goto(pathToFileURL(f).href);await p.screenshot({path:path.join(root,'inspect/hold.png')})
}finally{await b.close()}
