// Camera and visibility checks using full GLB; no production files are overwritten.
import {readFileSync as read,writeFileSync as write,existsSync} from 'node:fs'
import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const root=path.dirname(fileURLToPath(import.meta.url)), dist=path.resolve(root,'../交付')
const open=name=>read(path.join(dist,name))
const html=open('打开三维预览.html').toString()
const packed=open('Figures07-web.glb').toString('base64'),full=open('Figures07.glb').toString('base64')
assert(html.includes(packed))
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
 window.trimCamera=()=>{
   for(const [k,n] of Object.entries(nodes))n.visible=k==='HERO'
   camera.clearViewOffset()
   const center=new T.Vector3(.093,.32,-.02)
   camera.position.set(.644,.29,.074)
   camera.lookAt(center);camera.fov=23;camera.aspect=.75;camera.updateProjectionMatrix()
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
      let changed=0
      for(let i=0;i<values.length;i+=4)if(values[i]!==raw[i]||values[i+1]!==raw[i+1]||values[i+2]!==raw[i+2])changed++
      return changed
   }
   if(!calf||!line)throw Error('Name mismatch')
 }
`
const final=html.replace(packed,()=>full).replace(' status.hidden=true',()=>code+'\n status.hidden=true').replace('</head>','<style>#stage{inset:0!important;width:1080px;height:1440px}header,footer,nav{display:none!important}</style></head>')
const executablePath=['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser=await chromium.launch({executablePath,headless:true,chromiumSandbox:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']})
const dirs=path.join(root,'evidence'),fit=JSON.parse(read(path.join(dirs,'cameras.json')))
try{
 const p=await browser.newPage({offline:true,viewport:{width:1080,height:1440},deviceScaleFactor:1})
 await p.setContent(final,{timeout:90000})
 await p.waitForFunction(()=>window.survey||window.assetError,null,{timeout:90000})
 assert.equal(await p.evaluate(()=>window.assetError),undefined)
 const shot=async name=>await p.screenshot({path:path.join(dirs,name+'.png')})
 const report={}
 for(const k of ['7','5','4','6']){
  const tips=await p.evaluate(params=>window.survey(params),fit[k].params)
  report[k]=tips;console.log(k,tips)
  await shot('fit-'+k)
 }
 await p.evaluate(()=>window.trimCamera())
 for(const status of ['normal','without','cutaway']){
   const value=await p.evaluate(s=>window.detail(s),status);console.log(status,value)
   report[status]=value
   await shot('trim-'+status)
 }
 write(path.join(dirs,'visibility.json'),JSON.stringify(report,null,2))
}finally{await browser.close()}
