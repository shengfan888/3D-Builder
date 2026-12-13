 floor.position.y=-.0782;foot.position.set(0,-.0781,0);foot.scale.set(1,.92,1)
 const camera=new T.PerspectiveCamera(41,1,.025,16)
 renderer.shadowMap.needsUpdate=true
 const G=new T.Vector3()
 // Fit the actual projected vertices of the assembled group for whole shots.
 group.updateMatrixWorld(true)
 const sample=[]
 group.traverse(node=>{
   if(!node.isMesh)return
   const v=node.geometry.attributes.position
   for(let i=0;i<v.count;i+=7){G.fromBufferAttribute(v,i).applyMatrix4(node.matrixWorld);sample.push(G.x,G.y,G.z)}
 })
 const vv=new Float32Array(sample)
 window.frameShot=o=>{
   const w=stage.clientWidth,h=stage.clientHeight
   if(!w||!h)return
   const ar=w/h
   renderer.setSize(w,h)
   const [x,y,z,hh,ww,d]=o.frame||[0,.4,0,1.32,1.22,1.65]
   const a=o.y*Math.PI/180,b=o.e*Math.PI/180
   const p=new T.Vector3(x,y,z)
   camera.position.set(Math.sin(a)*Math.cos(b),Math.sin(b),Math.cos(a)*Math.cos(b)).multiplyScalar(d).add(p)
   camera.lookAt(p);camera.updateMatrixWorld();camera.aspect=ar
   let tan=Math.max(hh,ww/ar)/(2*d)
   if(!o.frame){
      const m=camera.matrixWorldInverse.elements
      let mx=.01
      for(let j=0;j<vv.length;j+=3){
         const u=vv[j],v=vv[j+1],t=vv[j+2]
         const xx=m[0]*u+m[4]*v+m[8]*t+m[12],yy=m[1]*u+m[5]*v+m[9]*t+m[13],zz=m[2]*u+m[6]*v+m[10]*t+m[14]
         mx=Math.max(mx,Math.max(Math.abs(xx)/ar,Math.abs(yy))/-zz)
      }
      tan=mx*1.10
   }
   camera.fov=2*Math.atan(tan)*180/Math.PI
   camera.updateProjectionMatrix()
   scene.background=o.id==='D06'?new T.Color(0x484850):null
   renderer.render(scene,camera)
   canvas.setAttribute('aria-label',o.id+' '+o.h+'，方位'+o.y+'度，俯角'+o.e+'度')
   canvas.dataset.shot=o.id
   window.diagnoseShot=()=>{
      const gl=renderer.getContext(),W=gl.drawingBufferWidth,H=gl.drawingBufferHeight
      const pix=new Uint8Array(W*H*4);gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,pix)
      let solid=0
      for(let i=3;i<pix.length;i+=64)if(pix[i]>190)solid++
      return [solid*16/(W*H),triangles,gl.getError()]
   }
 }
 new ResizeObserver(()=>window.frameShot(window.currentShot())).observe(stage)
 window.frameShot(window.currentShot())
 status.hidden=true
}catch(e){status.textContent='三维示意未加载，机位说明和导出仍可用。请用支持 WebGL 2 的浏览器打开。';window.assetError=String(e);console.error(e)}
