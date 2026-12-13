// Run in ./web with node visibility/run.mjs
import { inBrowser } from '../browser.mjs';
import { createHash } from 'node:crypto';
import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import sharp from 'sharp';
const names=['reference','omit_fine','raw_12','s16_to_182'];
const paths=names.map(x=>'../geometry/artifacts/'+x+'.glb');
const cross=process.argv.includes('--cross');
const output='visibility'+(cross?'/cross':'');
mkdirSync(output+'/screens',{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex');
const results={begin:new Date().toISOString(),sources:paths.map(file=>({file,sha256:hash(readFileSync(file))})),frames:[],pairs:[],failures:[]};
await inBrowser(paths,async(page,env)=>{
 results.env=env;
 await page.evaluate(async()=>{
  const T=await import('three');
  const {GLTFLoader}=await import('/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
  const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  const scene=new T.Scene();scene.background=new T.Color(0x18263a);
  const fill=new T.AmbientLight(0xffffff,.7);
  const key=new T.DirectionalLight(0xffffff,2.3);
  scene.add(key,fill);
  const items={};
  const mat=new T.MeshStandardMaterial({color:0xe9b45e,metalness:0,roughness:1,flatShading:true});
  window.frame=async(i,width,tilt,side)=>{
    if(!items[i]) {
      const glb=await new GLTFLoader().loadAsync('/'+i+'.glb');
      glb.scene.traverse(o=>{if(o.isMesh)o.material=mat});
      items[i]=glb.scene;
      scene.add(glb.scene);
    }
    for(const [k,o] of Object.entries(items))o.visible=Number(k)===i;
    const w=width*1.125,h=width*.75;
    renderer.setSize(w,h,false);
    const a=T.MathUtils.degToRad(tilt);
    const cam=new T.OrthographicCamera(-.03375,.03375,.0225,-.0225,.001,.25);
    cam.position.set(0,.1*Math.sin(a),.1*Math.cos(a));cam.lookAt(0,0,0);
    key.position.set(0,side?2:0,1);key.intensity=side?4.8:2.3;
    renderer.render(scene,cam);
    function roi(x,y,z,xr,yr){
      const p=new T.Vector3(x*.001,y*.001,z*.001).project(cam);
      const ix=(p.x+1)*w/2,iy=(1-p.y)*h/2;
      return [Math.floor(ix-xr*width/60),Math.floor(iy-yr*width/60),Math.ceil(ix+xr*width/60),Math.ceil(iy+yr*width/60)];
    }
    return {width,tilt,side,w,h,png:renderer.domElement.toDataURL('image/png').split(',')[1],
      triangles:renderer.info.render.triangles,
      fine:roi(0,-4,2,18.5,1),bore:roi(20,9,2,1,1)};
  };
 });
 for(const width of [128,512,1024])for(const tilt of [0,38]){
   const frames=[],side=cross?tilt===0:tilt!==0;
   for(const [i,id] of names.entries()){
     try{
       const {png,...meta}=await page.evaluate(args=>window.frame(...args),[i,width,tilt,side]);
       const file='screens/'+id+'_'+width+'_'+tilt+'.png';
       const bytes=Buffer.from(png,'base64');writeFileSync(output+'/'+file,bytes);
       const raw=await sharp(bytes).removeAlpha().raw().toBuffer();
       frames[i]={id,meta,raw}; results.frames.push({id,file,sha256:hash(bytes),...meta});
     }catch(e){results.failures.push({id,width,tilt,error:e.message});console.error(e.message)}
   }
   for(const [i,j] of [[0,1],[0,2],[0,3],[2,3]]) {
     const x=frames[i],y=frames[j];if(!x||!y)continue;
     const {w,h,fine,bore}=x.meta;
     const metric=(bounds)=>{
       let n=0,delta=0,max=0,over=0,any=0;
       for(let iy=bounds[1];iy<bounds[3];iy++)for(let ix=bounds[0];ix<bounds[2];ix++){
         let peak=0;
         for(let c=0;c<3;c++){
           const k=3*(iy*w+ix)+c,d=Math.abs(x.raw[k]-y.raw[k]);delta+=d;peak=Math.max(peak,d)
         }
         n++;max=Math.max(max,peak);if(peak>=8)over++;if(peak>0)any++;
       }
       return {pixelCount:n,rgbMAE:delta/(n*3),max,any,over8:over,percent:100*over/n};
     };
     const row={ref:x.id,candidate:y.id,width,tilt,side,triangles:y.meta.triangles};
     for(const [label,area] of [['full',[0,0,w,h]],['fine',fine],['bore',bore]])for(const [key,value] of Object.entries(metric(area)))row[label+'_'+key]=value;
     results.pairs.push(row);
     console.log(x.id,y.id,width,tilt,'changed8',row.full_over8,'MAE',row.full_rgbMAE,'fine',row.fine_rgbMAE,'bore',row.bore_rgbMAE);
   }
 }
});
results.end=new Date().toISOString();
writeFileSync(output+'/results.json',JSON.stringify(results,null,2)+'\n');
const cols=Object.keys(results.pairs[0]??{});
writeFileSync(output+'/results.csv',[cols.join(','),...results.pairs.map(r=>cols.map(k=>r[k]).join(','))].join('\n')+'\n');
console.log('frames',results.frames.length,'pairs',results.pairs.length,'errors',results.failures.length);
if(results.failures.length)process.exitCode=1;
