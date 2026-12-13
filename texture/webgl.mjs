import {chromium} from '../web/node_modules/playwright-core/index.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
const styles=['reference','line6','line6dot7'];
const images = Object.fromEntries(styles.map(k=>[k,'data:image/png;base64,'+readFileSync(new URL('out/'+(k=='reference'?'reference_png':k)+'.png',import.meta.url)).toString('base64')]));
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try{
const page=await browser.newPage();
console.log(new Date().toISOString(),browser.version());
const result=await page.evaluate(async(images)=>{
 const c=document.createElement('canvas'); c.width=128; c.height=128;
 const g=c.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 g.disable(g.DITHER);
 const ext=g.getExtension('WEBGL_debug_renderer_info');
 const renderer=g.getParameter(ext.UNMASKED_RENDERER_WEBGL);
 const p=g.createProgram();
 for(const [type,source] of [
  [g.VERTEX_SHADER,'#version 300 es\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}'],
  [g.FRAGMENT_SHADER,'#version 300 es\nprecision highp float; uniform sampler2D src; uniform vec2 delta; uniform float size; out vec4 color; void main(){ color=texture(src,(gl_FragCoord.xy-delta)/size); }']
 ]){
  const s=g.createShader(type); g.shaderSource(s,source); g.compileShader(s);
  if(!g.getShaderParameter(s,g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(s)); g.attachShader(p,s);
 }
 g.linkProgram(p); if(!g.getProgramParameter(p,g.LINK_STATUS)) throw Error(g.getProgramInfoLog(p)); g.useProgram(p);
 const delta=g.getUniformLocation(p,'delta'), size=g.getUniformLocation(p,'size');
 const data=[];
 for(const [style,uri] of Object.entries(images)){
  const img=new Image(); img.src=uri; await img.decode();
  g.bindTexture(g.TEXTURE_2D,g.createTexture());
  g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL,g.NONE);
  g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,g.RGBA,g.UNSIGNED_BYTE,img);
  g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);
  for (const dir of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D,dir,g.CLAMP_TO_EDGE);
  g.generateMipmap(g.TEXTURE_2D);
  for(const width of style==='reference'?[32,64,128]:[32,64]){
   g.viewport(0,0,width,width); g.uniform1f(size,width);
   for(let dx=-4;dx<4;dx++) for(let dy=-4;dy<4;dy++){
    g.uniform2f(delta,dx/8,dy/8);
    g.drawArrays(g.TRIANGLES,0,3);
    const buf=new Uint8Array(width*width*4);
    g.readPixels(0,0,width,width,g.RGBA,g.UNSIGNED_BYTE,buf);
    if(g.getError()!==g.NO_ERROR) throw Error('WebGL read error');
    data.push({style,width,dx,dy,rgb:[...buf.filter((_,j)=>j%4!==3)]});
   }
  }
 }
 return {renderer,data};
},images);
console.log(result.renderer,result.data.length);
writeFileSync(new URL('webgl.json.gz',import.meta.url),gzipSync(JSON.stringify(result)));
}finally{await browser.close()}
