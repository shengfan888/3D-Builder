// Synthetic visibility from the finished structure-light model S, rendered only for this diagnostic.
import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
const base=fileURLToPath(new URL('../',import.meta.url)),src=path.join(base,'../大件实测11')
const info=JSON.parse(fs.readFileSync(process.argv[2],'utf8')),k=info.k
const data=fs.readFileSync(path.join(src,'direct',k+'-S','model.glb'))
const buf=data.buffer.slice(data.byteOffset,data.byteOffset+data.length)
const n=new DataView(buf).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,n)))
const pr=g.meshes[0].primitives[0]
function ac(i){const a=g.accessors[i],v=g.bufferViews[a.bufferView];if(v.byteStride||a.sparse)throw Error('unexpected stride');return new ({5123:Uint16Array,5125:Uint32Array,5126:Float32Array})[a.componentType](buf,28+n+(a.byteOffset||0)+(v.byteOffset||0),a.count*(a.type==='VEC3'?3:1))}
const p=ac(pr.attributes.POSITION),f=ac(pr.indices),q=new Float64Array(p.length)
for (const [section,cams] of Object.entries(info.cameras)){
 const w=section==='fit'?408:640,h=section==='fit'?408:480
 const z=new Float32Array(w*h*cams.length)
 for(const [i,cam] of cams.entries()){
  const K=cam.K,R=cam.R.flat(),T=cam.t
  for(let j=0;j<p.length;j+=3){
   const x=1000*p[j],y=-1000*p[j+2],v=1000*p[j+1];
   const d=1/(R[6]*x+R[7]*y+R[8]*v+T[2]),a=(R[0]*x+R[1]*y+R[2]*v+T[0])*d,b=(R[3]*x+R[4]*y+R[5]*v+T[1])*d
   const e=a*a+b*b,dist=cam.dist,rad=dist?1+e*(dist[0]+e*(dist[1]+e*dist[4])):1
   q[j]=K[0]*a*rad+K[2];q[j+1]=K[4]*b*rad+K[5];q[j+2]=d
  }
  for(let t=0;t<f.length;t+=3){
   const j=f[t]*3,k=f[t+1]*3,l=f[t+2]*3
   const x=q[j],y=q[j+1],u=q[k],v=q[k+1],s=q[l],r=q[l+1]
   const ax=u-x,ay=v-y,bx=s-x,by=r-y,det=ax*by-ay*bx
   if(Math.abs(det)<1e-10)continue
   const x0=Math.max(0,Math.ceil(Math.min(x,u,s))),x1=Math.min(w-1,Math.floor(Math.max(x,u,s)))
   const y0=Math.max(0,Math.ceil(Math.min(y,v,r))),y1=Math.min(h-1,Math.floor(Math.max(y,v,r)))
   for(let iy=y0;iy<=y1;iy++)for(let ix=x0;ix<=x1;ix++){
    const b=((ix-x)*by-(iy-y)*bx)/det,c=(ax*(iy-y)-ay*(ix-x))/det,a=1-b-c
    if(Math.min(a,b,c)<-1e-7)continue
    const pos=(i*h+iy)*w+ix,d=1/(a*q[j+2]+b*q[k+2]+c*q[l+2])
    if(z[pos]===0||d<z[pos])z[pos]=d
   }
  }
 }
 fs.writeFileSync(process.argv[2]+'.'+section,Buffer.from(z.buffer))
}
