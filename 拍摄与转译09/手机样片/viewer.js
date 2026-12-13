'use strict'
const el=s=>document.getElementById(s)
function choose(depth){
 const path='3DRecorder/00000012_'+(depth?'depth.png':'image.jpg')
 el('img').src=el('raw').href=path
 el('img').alt=depth?'同一帧的深度可视化':'桌面、电脑和木柜的彩色原图'
 el('label').textContent=depth?'深度　240 × 180':'彩照　1440 × 1080'
 el('rgb').setAttribute('aria-pressed',String(!depth))
 el('depth').setAttribute('aria-pressed',String(depth))
}
el('rgb').onclick=()=>choose(false)
el('depth').onclick=()=>choose(true)
const c=el('cloud'),ctx=c.getContext('2d',{alpha:false})
const data=window.observations
if(ctx&&data?.length===37361*6){
 let yaw=.52,pitch=.35,zoom=1,prev=null,id=0
 let pixels,buffer,zbuffer
 const clamp=(x,min,max)=>Math.max(min,Math.min(max,x))
 function draw(){
  id=0
  let width=Math.min(1560,Math.round(c.clientWidth*Math.min(2,devicePixelRatio||1)))
  let height=Math.round(width*.75)
  if(!width)return
  if(!pixels||c.width!==width){
   c.width=width;c.height=height
   pixels=ctx.createImageData(width,height)
   buffer=new Uint32Array(pixels.data.buffer)
   zbuffer=new Float32Array(width*height)
  }
  buffer.fill(0xff2b1f1e);zbuffer.fill(Infinity)
  let cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch)
  let scale=zoom*width*.59
  let radius=Math.max(1,Math.floor(width/470))
  for(let i=0;i<data.length;i+=6){
   let x=data[i]+.045,y=data[i+1],z=data[i+2]-.83
   let xx=cy*x+sy*z,zz=cy*z-sy*x,yy=cp*y-sp*zz,d=sp*y+cp*zz
   let u=Math.round(width*.5+scale*xx),v=Math.round(height*.5+scale*yy)
   if(u<radius||v<radius||u>=width-radius||v>=height-radius)continue
   let col=0xff000000|(data[i+5]<<16)|(data[i+4]<<8)|data[i+3]
   for(let j=-radius;j<=radius;j++){
    for(let k=(v+j)*width+u-radius,end=k+2*radius;k<=end;k++){
     if(d<zbuffer[k]){buffer[k]=col;zbuffer[k]=d}
    }
   }
  }
  ctx.putImageData(pixels,0,0)
 }
 function update(){if(!id)id=requestAnimationFrame(draw)}
 function turn(dx,dy){yaw+=dx;pitch=clamp(pitch+dy,-1.52,1.52);update()}
 function magnify(f){zoom=clamp(zoom*f,.6,3);update()}
 el('static').hidden=true;c.hidden=false
 el('face').onclick=()=>{yaw=pitch=0;zoom=1;update()}
 el('home').onclick=()=>{yaw=.52;pitch=.35;zoom=1;update()}
 el('plus').onclick=()=>magnify(1.2)
 el('minus').onclick=()=>magnify(1/1.2)
 c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);prev=[e.clientX,e.clientY]}
 c.onpointermove=e=>{if(prev){turn((e.clientX-prev[0])*.009,(e.clientY-prev[1])*.009);prev=[e.clientX,e.clientY]}}
 c.onlostpointercapture=c.onpointercancel=c.onpointerup=()=>{prev=null}
 c.onkeydown=e=>{
  let m={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.12],ArrowDown:[0,.12]}[e.key]
  if(m){turn(...m);e.preventDefault()}else if(e.key==='+'||e.key==='=')magnify(1.2)
  else if(e.key==='-')magnify(1/1.2)
 }
 new ResizeObserver(update).observe(c)
 draw()
}
