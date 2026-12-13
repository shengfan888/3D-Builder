// Camera and visibility checks using full GLB; no production files are overwritten.
import {mkdirSync,readFileSync as read,writeFileSync as write,existsSync} from 'node:fs'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const root=path.dirname(fileURLToPath(import.meta.url))
const [job,pack,web]=process.argv.slice(2)
const runs=path.resolve(root,'../../../3D-Builder-Runs/jobs/figures-08')
for (const name of [job,pack,web]) assert(/^[a-z0-9-]+$/.test(name))
const dist=path.join(runs,'review',pack)
const html=read(path.join(dist,web,'viewer.html'),'utf8')
const packed=read(path.join(dist,'web.glb')).toString('base64'),full=read(path.join(runs,job,'sealed','figures.glb')).toString('base64')
assert(html.includes(packed))
const hashes=JSON.parse(read(path.join(dist,'pack.json')))
const digest=str=>createHash('sha256').update(Buffer.from(str,'base64')).digest('hex')
assert.equal(hashes.source,job)
assert.equal(digest(full),hashes.original.sha256)
assert.equal(digest(packed),hashes.web.sha256)
const code=String.raw`
 window.survey=p=>{
    const [yaw,el,d,s,x,y]=p,a=yaw*Math.PI/180,b=el*Math.PI/180
    const pos=new T.Vector3(Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b))
    const center=new T.Vector3(0,.4,0)
    camera.position.copy(pos.multiplyScalar(d*.001).add(center))
    camera.lookAt(center)
    camera.fov=2*Math.atan(720/(s*d))*180/Math.PI
    camera.setViewOffset(1080,1440,540-x,720-y,1080,1440)
    camera.updateProjectionMatrix();draw()
    const tips=[]
    nodes.REGALIA.traverse(o=>{
      if(!o.isMesh||!o.name.includes('V-tail')||!o.name.includes('long'))return
      const v=o.geometry.attributes.position
      let low
      for(let i=0;i<v.count;i++){
       const t=new T.Vector3().fromBufferAttribute(v,i).applyMatrix4(o.matrixWorld)
       if(!low||t.y<low.y)low=t
      }
      const q=low.project(camera)
      tips.push([o.name,(1+q.x)*540,(1-q.y)*720])
    })
    return tips
 }
 window.trimCamera=(reduced=false)=>{
   for(const [k,n] of Object.entries(nodes))n.visible=k==='HERO'
   camera.clearViewOffset()
   const center=new T.Vector3(.093,.32,-.02)
   camera.position.set(.644,.29,.074)
   camera.lookAt(center);camera.fov=23;camera.aspect=.75;camera.updateProjectionMatrix()
   window.redCoverage=indices=>{
      renderer.shadowMap.needsUpdate=true;draw()
      const ctx=renderer.getContext(),v=new Uint8Array(1080*1440*4)
      ctx.readPixels(0,0,1080,1440,ctx.RGBA,ctx.UNSIGNED_BYTE,v)
      let matched=0
      for(const i of indices)if(v[i]>v[i+1]+20&&v[i]>v[i+2]+8)matched++
      return {sampled:indices.length,matched,ratio:matched/Math.max(1,indices.length)}
   }
   if(reduced)return
   let calf,line
   nodes.HERO.traverse(o=>{if(o.isMesh){
     if(o.name.includes('raised_boot_shin_scarlet'))line=o
     if(o.name.includes('raised_boot_calf'))calf=o
   }})
   window.detail=(status)=>{
      calf.visible=status!=='cutaway';line.visible=status!=='without'
      renderer.shadowMap.needsUpdate=true;draw()
      const ctx=renderer.getContext(),values=new Uint8Array(1080*1440*4)
      ctx.readPixels(0,0,1080,1440,ctx.RGBA,ctx.UNSIGNED_BYTE,values)
      if(status==='normal'){window.raw=values;return [calf.name,line.name]}
      let changed=0,strong=0,red=0;const mask=[]
      for(let i=0;i<values.length;i+=4){
        const d=Math.max(Math.abs(values[i]-raw[i]),Math.abs(values[i+1]-raw[i+1]),Math.abs(values[i+2]-raw[i+2]))
        if(d>0)changed++
        if(d>=10){strong++; if(raw[i]>raw[i+1]+20&&raw[i]>values[i]+12){red++;mask.push(i)}}
      }
      if(status==='without')window.trimPixels=mask
      return {changed,strong,red}
   }
   if(!calf||!line)throw Error('Name mismatch')
 }
`
const final=html.replace(packed,()=>full).replace(' status.hidden=true',()=>code+'\n status.hidden=true').replace('</head>','<style>#stage{inset:0!important;width:1080px;height:1440px}header,footer,nav{display:none!important}</style></head>')
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
const dirs=path.join(root,'../evidence',job),fit=JSON.parse(read(path.join(root,'../angles.json')))
mkdirSync(dirs,{recursive:true})
try{
 const p=await browser.newPage({offline:true,viewport:{width:1080,height:1440},deviceScaleFactor:1})
 await p.setContent(final,{timeout:90000})
 await p.waitForFunction(()=>window.survey||window.assetError,null,{timeout:90000})
 assert.equal(await p.evaluate(()=>window.assetError),undefined)
 const shot=async name=>await p.screenshot({path:path.join(dirs,name+'.png')})
 const report={fullSHA:hashes.original.sha256,packedSHA:hashes.web.sha256}
 for(const k of ['7','5','4','6']){
  const tips=await p.evaluate(params=>window.survey(params),fit[k])
  report[k]=tips;console.log(k,tips)
  await shot('fit-'+k)
 }
 await p.evaluate(()=>window.trimCamera())
 for(const status of ['normal','without','cutaway']){
   const value=await p.evaluate(s=>window.detail(s),status);console.log(status,value)
   report[status]=value
   await shot('trim-'+status)
 }
 const mask=await p.evaluate(()=>window.trimPixels)
 assert(mask.length>250)
 await p.close()
 const packedPage=await browser.newPage({offline:true,viewport:{width:1080,height:1440},deviceScaleFactor:1})
 await packedPage.setContent(final.replace(full,()=>packed),{timeout:90000})
 await packedPage.waitForFunction(()=>window.trimCamera||window.assetError,null,{timeout:90000})
 report.packedOverlap=await packedPage.evaluate(ids=>{window.trimCamera(true);return window.redCoverage(ids)},mask)
 console.log('packed',report.packedOverlap)
 await packedPage.screenshot({path:path.join(dirs,'trim-web.png')})
 assert(report.packedOverlap.ratio>.7)
 write(path.join(dirs,'visibility.json'),JSON.stringify(report,null,2))
}finally{await browser.close()}
