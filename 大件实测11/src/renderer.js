/* Self-contained CPU renderer tailored to the indexed, uncompressed GLBs in this experiment.
   GLB Y-up -> Blender Z-up -> calibrated CV camera. No screen-space displacement or generative filling. */
const store3d=new Map()
const bytes=s=>{const text=atob(s),t=new Uint8Array(text.length);for(let i=0;i<t.length;i++)t[i]=text.charCodeAt(i);return t}
function readModel(key){
 if(store3d.has(key))return store3d.get(key)
 const buf=bytes(MODELS[key]).buffer,v=new DataView(buf)
 if(v.getUint32(0,true)!==0x46546c67)throw Error('GLB')
 const n=v.getUint32(12,true),g=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,n))),base=28+n
 const pr=g.meshes[0].primitives[0],a=pr.attributes
 function access(i){
  const ac=g.accessors[i],b=g.bufferViews[ac.bufferView],off=base+(ac.byteOffset||0)+(b.byteOffset||0)
  if(b.byteStride||ac.sparse)throw Error('layout')
  const Type=({5126:Float32Array,5123:Uint16Array,5125:Uint32Array})[ac.componentType]
  return new Type(buf,off,ac.count*(ac.type==='SCALAR'?1:3))
 }
 const pos=access(a.POSITION),normal=access(a.NORMAL),idx=access(pr.indices)
 const color=access(a.COLOR_0).map(x=>255*(x<.0031308?12.92*x:1.055*x**(1/2.4)-.055))
 const m={pos,normal,idx,color,projected:new Float32Array(pos.length),lit:new Float32Array(pos.length)}
 store3d.set(key,m);return m
}
function renderGLB(canvas,item,a,index,crop,mode,yaw=0,pitch=0,size=480,zoom=1){
 const rig=item.rigs[a],cam=rig.cameras[index],pivot=(item.rigs.B||item.rigs.C).cameras[index].t
 const mesh=readModel(item.k+'-'+a),{pos,normal,idx,color,projected:p,lit}=mesh
 canvas.width=canvas.height=size
 const ctx=canvas.getContext('2d'),im=ctx.createImageData(size,size),rgba=im.data
 const r=cam.R,t=cam.t,K=cam.K,sc=rig.mm_per_asset_m
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cx=Math.cos(pitch),sx=Math.sin(pitch)
 const rot=[[cy,0,sy],[sx*sy,cx,-sx*cy],[-cx*sy,sx,cx*cy]]
 const mat=rot.map(q=>[0,2,1].map(j=>(j===1?-1:1)*(q[0]*r[0][j]+q[1]*r[1][j]+q[2]*r[2][j])))
 const [tx,ty,tz]=rot.map((q,i)=>pivot[i]+q.reduce((s,x,j)=>s+x*(t[j]-pivot[j]),0))
 const [[m0,m1,m2],[m3,m4,m5],[m6,m7,m8]]=mat
 const zbuf=new Float32Array(size*size),scale=size*zoom/crop[2],fx=K[0]*scale,fy=K[4]*scale
 const ox=size/2+(K[2]+.5-crop[0])*scale-.5,oy=size/2+(K[5]+.5-crop[1])*scale-.5
 const clay=mode==='clay',c=clay?lit:color
 for(let i=0;i<pos.length;i+=3){
  let x=pos[i]*sc,y=pos[i+1]*sc,z=pos[i+2]*sc
  const d=1/(m6*x+m7*y+m8*z+tz)
  const u=(m0*x+m1*y+m2*z+tx)*d,v=(m3*x+m4*y+m5*z+ty)*d
  const r2=u*u+v*v,L=cam.dist,fac=L?1+r2*(L[0]+r2*(L[1]+r2*L[4])):1
  p[i]=fx*u*fac+ox;p[i+1]=fy*v*fac+oy;p[i+2]=d
  if(clay){
   x=normal[i];y=normal[i+1];z=normal[i+2]
   let nx=m0*x+m1*y+m2*z,ny=m3*x+m4*y+m5*z,nz=m6*x+m7*y+m8*z
   const l=.31+.59*Math.max(0,-.42*nx-.60*ny-.68*nz)+.10*Math.max(0,-nz)
   lit[i]=240*l;lit[i+1]=227*l;lit[i+2]=207*l
  }
 }
 for(let i=0;i<idx.length;i+=3){
  const j=idx[i]*3,k=idx[i+1]*3,l=idx[i+2]*3
  const x=p[j],y=p[j+1],u=p[k],v=p[k+1],s=p[l],t=p[l+1]
  const ax=u-x,ay=v-y,bx=s-x,by=t-y,det=ax*by-ay*bx
  if(Math.abs(det)<1e-7)continue
  const x0=Math.max(0,Math.ceil(Math.min(x,u,s))),x1=Math.min(size-1,Math.floor(Math.max(x,u,s)))
  const y0=Math.max(0,Math.ceil(Math.min(y,v,t))),y1=Math.min(size-1,Math.floor(Math.max(y,v,t)))
  const za=p[j+2],zb=p[k+2],zc=p[l+2],q=1/det
  for(let iy=y0;iy<=y1;iy++)for(let ix=x0;ix<=x1;ix++){
   const beta=((ix-x)*by-(iy-y)*bx)*q,gamma=(ax*(iy-y)-ay*(ix-x))*q,alpha=1-beta-gamma
   if(alpha<-.000002||beta<-.000002||gamma<-.000002)continue
   const a=alpha*za,b=beta*zb,d=gamma*zc,z=a+b+d,h=iy*size+ix
   if(z<=zbuf[h])continue
   zbuf[h]=z;const o=h*4
   rgba[o]=(c[j]*a+c[k]*b+c[l]*d)/z;rgba[o+1]=(c[j+1]*a+c[k+1]*b+c[l+1]*d)/z
   rgba[o+2]=(c[j+2]*a+c[k+2]*b+c[l+2]*d)/z;rgba[o+3]=255
  }
 }
 ctx.putImageData(im,0,0)
}
