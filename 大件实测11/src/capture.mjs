import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import path from 'node:path'
import {existsSync} from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
const root=fileURLToPath(new URL('../',import.meta.url))
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync),headless:true,chromiumSandbox:true})
try{
 const p=await browser.newPage({offline:true,viewport:{width:1520,height:1100}})
 p.on('pageerror',e=>console.log('Page error',e.message))
 await p.goto(pathToFileURL(path.join(root,'inspect/overview.html')).href)
 for(const [mode,name] of Object.entries({shape:'01-实拍与灰模',color:'02-原色模型',lens:'03-分辨率与内参',fix:'04-保护薄边',extra:'05-新角度复测',detail:'06-局部放大',direct:'08-结构光成模',zoom:'09-局部与结构光'})){
  await p.evaluate(async(m)=>{draw(m);await Promise.all([...document.images].map(img=>img.decode()));await document.fonts.ready},mode)
  await p.locator('body').screenshot({path:path.join(root,'交付',name+'.png')})
 }
 await p.evaluate(async()=>{
  draw('fix')
  $('title').textContent='扫描复核　举手方向和龙首是否对得上？'
  $('sub').textContent='实物重建对照　/　11　　07'
  $('info').textContent='两件扫描都先去底面，再分别按原轴和局部 X 反向做刚性配准。图示配准到 W，点距为各模型单独配准后整件双向均值。'
  const g=$('main').children
  g[1].innerHTML='<h2>扫描 · 原轴</h2><small>同一台独立扫描仪</small>'
  g[2].innerHTML='<h2>扫描 · 换轴</h2><small>仅反转扫描坐标的局部 X 轴</small>'
  for(let i=0;i<2;i++){
   const it=ITEMS[i]
   for(let f=0;f<2;f++){
    const stat=(f?it.scan:it.rawScan).scores
    g[6+5*i+f].innerHTML='<div class="pic"><img style="width:260px" src="../交付/views/'+it.k+(f?'-axis':'-scanner')+'.png"></div><aside>J　'+stat.J.geometry_mean.toFixed(2)+' mm<span>W　'+stat.W.geometry_mean.toFixed(2)+' mm</span></aside>'
   }
  }
  g[3].querySelector('small').textContent='轮廓 IoU ／换轴点距'
  g[4].querySelector('small').textContent='轮廓 IoU ／换轴点距'
  await Promise.all([...document.images].map(img=>img.decode()))
 })
 await p.locator('body').screenshot({path:path.join(root,'交付','07-扫描与朝向.png')})
}finally{await browser.close()}
