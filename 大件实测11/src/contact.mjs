import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {readFileSync as read,writeFileSync as write,existsSync,mkdirSync} from 'node:fs'
const root=fileURLToPath(new URL('../',import.meta.url)),dir=path.join(root,'inspect')
mkdirSync(dir,{recursive:true})
const b=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
const split=JSON.parse(read(path.join(root,'lm/source/test/000008/split.json')))
const photo=(url,layer='')=>'<div><img src="../'+url+'">'+(layer?'<img style="position:absolute;top:0;left:0;opacity:.42;mix-blend-mode:lighten" src="../'+layer+'">':'')+'</div>'
async function save(k,body,w,h,n){
 let f=path.join(dir,k+'.html')
 write(f,'<style>*{margin:0}body{line-height:0}div{position:relative;display:inline-block;outline:1px solid #fff5}div,img{width:'+w+'px;height:'+h+'px}</style>'+body.join(''))
 const p=await b.newPage({offline:true,viewport:{width:w*n,height:h*Math.ceil(body.length/n)}})
 await p.goto(pathToFileURL(f).href);await p.screenshot({path:path.join(dir,k+'.png')});await p.close()
}
const mask=process.argv.includes('mask')
for(let i=0;i<2;i++){
 let pages=split.fit.slice(i*16,i*16+16).map(j=>{const f=String(j).padStart(6,'0')+'.png';return photo('lm/fit/drill/rgb/'+f,mask?'lm/fit/drill/masks/'+f:'')})
 await save((mask?'mask':'shots')+i,pages,320,240,4)
}
if(!mask)await save('lf',['lucy','dragon'].flatMap(k=>[0,12,24,36,48,60].map(i=>photo('source/pro/'+k+'/rgb/'+k+'_'+i+'_rgb.png'))),378,250,3)
}finally{await b.close()}
