// Use an in-memory copy of the actual offline app for a paired test. Neither GLB nor the app is changed.
import {readFileSync as read,writeFileSync as write,existsSync,mkdirSync} from 'node:fs'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {createHash} from 'node:crypto'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const root=path.dirname(fileURLToPath(import.meta.url)), dist=path.resolve(root,'../交付')
const open=name=>read(path.join(dist,name))
for(const line of open('SHA256SUMS.txt').toString().trim().split(/\r?\n/)){
 const [expected,f]=line.split('  ');assert.equal(createHash('sha256').update(open(f)).digest('hex'),expected)
}
const html=open('打开三维预览.html').toString()
const packed=open('Figures07-web.glb').toString('base64'),full=open('Figures07.glb').toString('base64')
assert(html.includes(packed))
const code=String.raw`
 const readModel=(who,view)=>{
   part=who;pose(view)
   const ctx=renderer.getContext(), size=renderer.getDrawingBufferSize(new T.Vector2())
   const pixels=new Uint8Array(size.x*size.y*4)
   ctx.readPixels(0,0,size.x,size.y,ctx.RGBA,ctx.UNSIGNED_BYTE,pixels)
   let b=''
   for(let i=0;i<pixels.length;i+=8192)b+=String.fromCharCode(...pixels.subarray(i,i+8192))
   return {image:btoa(b),w:size.x,h:size.y,triangles,cam:[...camera.position.toArray(),...controls.target.toArray(),camera.fov]}
 }
 window.audit=readModel
`
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
const dirs=path.join(root,'evidence')
mkdirSync(dirs,{recursive:true})
const report={browser:browser.version(),hashes:'match',views:{}}
const result={}
const cases=[['ALL','front'],['ALL','side'],['ALL','back'],['HERO','front'],['BLUE','front'],['DOME','front'],['PLINTH','front']]
try{
 for(const [mode,src] of [['full',html.replace(packed,()=>full)],['web',html]]){
  const p=await browser.newPage({offline:true,viewport:{width:960,height:810},deviceScaleFactor:1})
  const errors=[]
  p.on('pageerror',err=>errors.push(String(err)))
  await p.setContent(src.replace(' status.hidden=true',()=>code+'\n status.hidden=true').replace('</head>','<style>#stage{inset:0!important;width:640px;height:768px}header,footer,nav{display:none!important}</style></head>'),{timeout:90000})
  await p.waitForFunction(()=>window.audit||window.assetError,null,{timeout:90000})
  assert.equal(await p.evaluate(()=>window.assetError),undefined)
  for(const [who,angle] of cases){
   const key=who+'-'+angle
   const {image,w,h,triangles,cam}=await p.evaluate(([who,angle])=>window.audit(who,angle),[who,angle])
   const data=Buffer.from(image,'base64')
   await p.screenshot({path:path.join(dirs,mode+'-'+key+'.png'),clip:{x:0,y:0,width:w,height:h}})
   if(mode==='full'){result[key]={data,cam,w,h,triangles};continue}
   const a=result[key].data,b=data;assert.deepEqual(result[key].cam,cam);assert.equal(a.length,b.length)
   let union=0,overlap=0,sum=0,big=0,changed=0,soft=0,softOverlap=0
   for(let i=0;i<a.length;i+=4){
    if(a[i+3]>50||b[i+3]>50){soft++;if(a[i+3]>50&&b[i+3]>50)softOverlap++}
    if(a[i+3]<205&&b[i+3]<205)continue
    union++
    if(a[i+3]>=205&&b[i+3]>=205)overlap++
    const delta=(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]))/3
    sum+=delta;if(delta>=12)big++;if(delta>0)changed++
   }
   const pct=(v,n=union)=>Number((v*100/n).toFixed(3))
   report.views[key]={w,h,cam,maskUnion:union,maskIoU:pct(overlap),looseMaskIoU:pct(softOverlap,soft),meanDiff:Number((sum/union).toFixed(3)),diff12:pct(big),anyDiff:pct(changed),fullTriangles:result[key].triangles,webTriangles:triangles}
   console.log(key,report.views[key].maskIoU,report.views[key].meanDiff,report.views[key].diff12)
  }
  assert.deepEqual(errors,[])
  await p.close()
 }
}finally{await browser.close()}
write(path.join(dirs,'same-view.json'),JSON.stringify(report,null,2))
