// Load the pre-defined pigment swatches once per document.
const mapColor=(()=>{ const ink=getComputedStyle(document.documentElement)
 return Array.from({length:88},(_,i)=>ink.getPropertyValue('--pigment-'+i).trim()) })()
// Orthographic projection of the matching Blender camera. Ground plane z = 0.
// Models are reduced to landmarks, the phone is enlarged for readability.
const plus=(a,b)=>a.map((x,i)=>x+b[i]), add=(a,b,t=1)=>a.map((x,i)=>x+t*b[i]),diff=(a,b)=>add(a,b,-1)
const norm=v=>Math.hypot(...v),unit=a=>a.map(t=>t/(norm(a)||1))
const mix=(a,b,t)=>add(a,diff(b,a),t)
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
function interpolate(a,b,t,kind){
 let eye=mix(a[1],b[1],t)
 if(kind==='orbit'||kind==='lift'){
   const o=b[2],q=diff(a[1],o),v=diff(b[1],o)
   let h1=Math.atan2(q[0],-q[1]),h2=Math.atan2(v[0],-v[1])
   let az=h1+t*(h2-h1),e=(1-t)*Math.asin(q[2]/norm(q))+t*Math.asin(v[2]/norm(v))
   eye=add(o,[Math.sin(az)*Math.cos(e),-Math.cos(az)*Math.cos(e),Math.sin(e)],norm(v))
 }
 return [b[0],eye,mix(a[2],b[2],t)]
}
function paintMap(cvs,a,b,action,kind,t){
 const W=cvs.clientWidth,H=cvs.clientHeight;if(!H||!W)return
 const dpr=Math.min(window.devicePixelRatio||1,2.5)
 if(cvs.width!==Math.round(W*dpr)||cvs.height!==Math.round(H*dpr)){cvs.width=W*dpr;cvs.height=H*dpr}
 const g=cvs.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H)
 const cam=interpolate(a,b,t,action)
 const orbit=kind==='around',room=kind==='inside',wall=kind==='along',detail=kind==='detail'
 const item=b[0],seat=item==='seat',tau=2*Math.PI,ca=Math.cos,si=Math.sin
 let az=(room?.49:wall?.34:orbit?Math.min(1.355,Math.atan2(b[1][0],-b[1][1])+.875):(seat?.648:.86))
 // Keep both views of the selected action in the frame, even for a steep viewpoint.
 let tilt=room?.55:wall?.47:action==='lift'?.295:.38,cs=ca(az),sn=si(az)
 const proj=([x,y,z])=>[x*cs+y*sn,(x*sn-y*cs)*si(tilt)-z*ca(tilt)]
 let boxes=room?[[-2.8,2.63,2.76],[2.6,3.4,0],[4.2,-1.35,0],[4.2,3.4,2.53],[-2,-1.712,1.53]]:wall?[[-2.85,3.36,3.1],[2.84,3.36,3.1],[2.84,2.55,0],[-2.84,2.55,0]]:[[-1.28,0,0],[1.28,0,0],[-1.1,0,2],[1.1,0,2],[0,0,2.47],[1.17,.52,.19],[0,-.83,0]]
 const pts=boxes.concat([a[1],b[1],a[2],b[2]]).map(proj)
 let axes=[0,1].map(j=>{let z=pts.map(v=>v[j]);return [Math.min(...z),Math.max(...z)]})
 let factor=Math.min((W-Math.min(86,W*.23))/(axes[0][1]-axes[0][0]),(H-Math.min(56,H*.33))/(axes[1][1]-axes[1][0]))
 if(factor<=0)return
 const shift=axes.map(([x,y],i)=>(i?H*.512:W*.51)-factor*(x+y)/2)
 const boundTop=Math.min(proj(a[1])[1],proj(b[1])[1])*factor+shift[1]
 shift[1]+=Math.max(0,Math.min(32,H*.18+2)-boundTop)
 const P=q=>add(shift,proj(q),factor)
 const path=(pts,fill,line,width=1,close=true,dash=[])=>{
    if(!pts.length)return
    g.beginPath();g.moveTo(...pts[0]);pts.slice(1).forEach(p=>g.lineTo(...p))
    if(close)g.closePath();g.lineJoin=g.lineCap='round';g.setLineDash(dash)
    if(fill){g.fillStyle=fill;g.fill()}
    if(line){g.strokeStyle=line;g.lineWidth=width;g.stroke()}g.setLineDash([])
 }
 const grad=(p,q,cols)=>{let c=g.createLinearGradient(...p,...q);cols.forEach((x,i)=>c.addColorStop(i/(cols.length-1),x));return c}
 const line=(u,v,col,s=1,dash=[])=>path([P(u),P(v)],null,col,s,false,dash)
 const disc=(o,r,bg,edge,line=1)=>{g.beginPath();g.arc(...o,r,0,tau);g.fillStyle=bg;g.fill();if(edge){g.strokeStyle=edge;g.lineWidth=line;g.stroke()}}
 const fill=(p,c,bd=null)=>path(p.map(P),c,bd,.8)
 const cube=(x,y,z,w,d,h,c,l,r)=>{
    let f=[[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],top=f.map(p=>add(p,[0,0,h]))
    if(sn>0)fill([f[1],f[2],top[2],top[1]],r)
    else fill([f[3],f[0],top[0],top[3]],r)
    if(cs>0)fill([f[0],f[1],top[1],top[0]],c)
    else fill([f[2],f[3],top[3],top[2]],c)
    fill(top,l)
 }
 const arc=(center,r,k=1,z=0,begin=0,end=tau,steps=48)=>Array.from({length:steps+1},(_,j)=>{let u=begin+(end-begin)*j/steps;return plus(center,[r*ca(u),r*k*si(u),z])})
 const plate=(o,w,d,h,colors)=>{
    let circle=arc(o,w,d),top=arc(o,w,d,h)
    let u=proj([w,0,0]),v=proj([0,w*d,0]),x=Math.atan2(v[0],u[0]),side=arc(o,w,d,0,x-Math.PI,x)
    fill(side.concat(side.map(p=>add(p,[0,0,h])).reverse()),grad(P(side[0]),P(side.at(-1)),colors.slice(1)))
    fill(top,colors[0])
 }
 const amber=mapColor[0],oak=mapColor[1],sea=mapColor[2]
 if(orbit||detail){
    let shadow=P([0,0,0]);g.save();g.translate(...shadow);g.scale(1,si(tilt)*.88)
    let shade=g.createRadialGradient(0,0,0,0,0,1.77*factor)
    shade.addColorStop(0,mapColor[3]);shade.addColorStop(1,mapColor[4]);disc([0,0],factor*1.77,shade);g.restore()
    if(!seat){
      plate([0,0,0],1.23,.69,.129,[mapColor[5],mapColor[6],mapColor[7],mapColor[8]])
      plate([0,0,.129],1.235,.7,.216,[mapColor[9],mapColor[10],mapColor[11],mapColor[12]])
      const profile=(y,r,start,end)=>Array.from({length:41},(_,i)=>{const a=start+(end-start)*i/40;return [r*ca(a),y,1.429+r*si(a)]})
      const face=y=>[[1.01,y,.345],...profile(y,1.01,0,Math.PI),[-1.01,y,.345],[-.498,y,.345],...profile(y,.498,Math.PI,0),[.498,y,.345]]
      const front=cs>0?-.385:.385,back=-front
      fill(face(back),mapColor[13])
      const support=face(front);for(let j=0;j<support.length-1;j++){
        let p=support[j],q=support[j+1],v=unit(diff(q,p))
        if(j>42)continue
        fill([p,q,[q[0],back,q[2]],[p[0],back,p[2]]],'hsl(174 44% '+(29+19*-v[0])+'%)')
      }
      plate([0,0,.34],.403,1,.277,[mapColor[14],mapColor[10],mapColor[11],mapColor[12]])
      line([0,0,.53],[0,0,1.991],mapColor[15],Math.max(.8,factor*.052))
      let mid=P([0,0,1.226]),r=.384*factor
      let glaze=g.createRadialGradient(mid[0]-r*.35,mid[1]-r*.42,.1,mid[0],mid[1],r);glaze.addColorStop(0,mapColor[16]);glaze.addColorStop(.4,mapColor[17]);glaze.addColorStop(1,mapColor[18]);disc(mid,r,glaze)
      fill(support,grad(P([0,0,0]),P([0,0,2.44]),[mapColor[19],mapColor[20],mapColor[21]]))
      for(let r of [.61,.75,.89])path([P([r,front,.345]),...profile(front,r,0,Math.PI).map(P),P([-r,front,.345])],null,mapColor[22],.825,false)
      disc(P([.75,front,.73]),factor*.134,mapColor[23],mapColor[24],1.45)
    }else{
      for(let x of [-1,1])for(let y of [-1,1]){
        line([x*.68,y*.632,0],[x*.482,y*.429,1.09],y===1?mapColor[25]:oak,factor*.103)
        if(y===1)line([x*.51,.44,1],[x*.606,.535,2.091],oak,factor*.108)
      }
      for(let j=-3;j<=3;j++)line([j*.139,.505,1.13],[j*.165,Math.sqrt(.894**2-(j*.165)**2)-.128,2.028],oak,factor*.054)
      plate([0,0,.99],.836,.939,.158,[mapColor[26],mapColor[27],mapColor[28],mapColor[29]])
      plate([0,-.018,1.15],.804,.935,.164,[mapColor[30],mapColor[31],mapColor[32],mapColor[33]])
      let f=arc([0,-.128,1.82],.883,1,0,.408,2.734)
      fill(f.concat(f.map(p=>add(p,[0,0,.349])).reverse()),grad(P(f.at(-1)),P(f[0]),[mapColor[34],mapColor[35],mapColor[36]]))
    }
 }else{
    let s=room?2.99:3.14
    if(room){
        fill([[-2.833,3.44,0],[4.28,3.44,0],[4.28,-1.35,0],[-2.833,-1.35,0]],mapColor[37])
        cube(4.16,-1.32,0,.095,4.77,s,mapColor[38],mapColor[39],mapColor[40])
        cube(3,-1.26,0,1.12,2.75,.59,mapColor[41],mapColor[42],mapColor[43])
        cube(3.82,-1.26,.59,.24,2.75,.473,mapColor[44],mapColor[45],mapColor[46])
    }
    cube(-2.83,3.366,0,room?7.1:5.66,.08,s,mapColor[47],mapColor[48],mapColor[49])
    cube(-2.74,2.6,.134,5.48,.74,.78,mapColor[50],mapColor[51],mapColor[52])
    for(let i=1;i<6;i++)line([-2.74+i*.91,2.596,.134],[-2.74+i*.91,2.596,.914],mapColor[53],.8)
    for(let j=0;j<3;j++){
      let x=[-1.18,.236,1.635][j],z=[2.13,2.21,1.985][j],w=[1.285,1.046,1.181][j],h=[1.65,1.22,1.49][j]
      cube(x-w/2,3.268,z-h/2,w,.062,h,mapColor[54],mapColor[55],mapColor[56])
      cube(x-w*.414,3.238,z-h*.425,w*.828,.022,h*.85,[mapColor[57],sea,mapColor[58]][j],mapColor[59],mapColor[60])
      disc(P([x,3.237,z+.12]),factor*.197,[sea,mapColor[61],mapColor[62]][j])
    }
    for(let j=0;j<7;j++)cube(-.42+j*.112,2.71,.923,.103,.226,.387+.094*si(j),[sea,mapColor[63],mapColor[64]][j%3],mapColor[65],mapColor[66])
    plate([-2.14,2.861,.91],.18,1,.31,[mapColor[67],mapColor[68],mapColor[69],mapColor[70]])
    for(let j=-2;j<=2;j++)line([-2.14,2.861,1.17],[-2.14+j*.113,2.861,1.94-.115*Math.abs(j)],mapColor[71],factor*.083)
    line([2.162,2.928,.971],[2.162,2.928,1.58],oak,factor*.08)
    disc(P([2.162,2.928,1.585]),factor*.277,mapColor[72])
 }
 const pathAt=k=>interpolate(a,b,k,action)[1]
 if(orbit&&!detail&&action!=='lift'){
    let arcPts=arc([0,0,b[1][2]],Math.hypot(b[1][0],b[1][1]),1,0,Math.atan2(a[1][1],a[1][0])-.15,Math.atan2(b[1][1],b[1][0])+.18)
    path(arcPts.map(P),null,mapColor[73],1.1,false,[2,4])
 }
 const start=P(a[1]),end=P(b[1]),way=Array.from({length:26},(_,j)=>P(pathAt(j/25)))
 const u=unit(diff(end,start)),n=[-u[1],u[0]],ds=norm(diff(start,end))
 if(ds>5){
    path(way,null,mapColor[74],1.8,false,[3,3]);disc(start,3.1,mapColor[75],amber,1.4);disc(end,3.8,amber,mapColor[75],1.5)
 }
 function handset(pose,alpha){
    const center=pose[1],z=unit(diff(pose[2],center)),x=unit(cross(z,[0,0,1])),y=unit(cross(x,z))
    const h=Math.min(Math.max(H*.252,25),53)/factor
    const q=(i,j,k=0)=>add(add(add(center,x,h*i),y,h*j),z,h*k)
    const face=(w,r,h0,d)=>[q(-w,-r,d),q(w,-r,d),q(w,h0,d),q(-w,h0,d)]
    g.save();g.globalAlpha=alpha
    let fg=face(.278,.502,.502,-.052),bg=face(.278,.502,.502,.054)
    if(alpha===1){
      let l=P(pose[2]),fr=P(q(0,.28,.02))
      path([P(q(0,.4)),l,P(q(0,-.4))],grad(fr,l,[mapColor[76],mapColor[77]]))
      path([P(center),l],null,mapColor[78],1.3,false,[3,3])
      disc(l,4.2,mapColor[79],mapColor[75],1.6)
    }
    fill(bg,mapColor[80]);fill([bg[0],fg[0],fg[1],bg[1]],mapColor[81]);fill([bg[1],fg[1],fg[2],bg[2]],mapColor[82])
    fill([bg[2],fg[2],fg[3],bg[3]],mapColor[83])
    path(fg.map(P),mapColor[84],mapColor[85],2.85,true)
    fill(face(.226,.416,.411,-.055),mapColor[86])
    const dot=P(q(0,.003,-.056));disc(dot,Math.min(3,h*factor*.099),mapColor[87])
    g.restore()
 }
 if(ds>9)handset(a,.24)
 handset(cam,1)
 if(ds>9){
   const dir=unit(diff(end,start));let side=Math.sign(n[1])||1
   let off=Math.min(34,H*.185)
   const place=(dist,sign)=>add(add(start,dir,dist),n,-sign*side*off)
   const sign=place(0,1)[1]<7||place(ds,1)[1]<7?-1:1
   const l=place(1,sign),r=place(ds-1,sign)
   path([l,r],null,amber,2.25,false)
   path([add(add(r,u,-5),n,4),r,add(add(r,u,-5),n,-4)],null,amber,2.2,false)
 }
}

