import {chromium} from '../../web/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import {fileURLToPath,pathToFileURL} from 'node:url'
import path from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import validator from '../../web/node_modules/gltf-validator/index.js'
const root=fileURLToPath(new URL('../',import.meta.url)),work=path.resolve(root,'..'),src=path.join(work,'大件实测11'),dest=path.join(root,'结果')
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'))
const items=read(path.join(src,'交付/data/center.json')),stats=read(path.join(dest,'平均与文件.json'))
const probe=read(path.join(dest,'深度回放.json'))
const guardStats=read(path.join(dest,'薄边开关.json'))
for(const k of Object.keys(stats))for(const a of 'FL')stats[k][a]=guardStats[k][a]
for(const k of Object.keys(stats))for(const a of 'PTU')stats[k][a]=probe[k][a]
const browser=await chromium.launch({executablePath:['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(fs.existsSync),headless:true,chromiumSandbox:true})
const checks=[]
try{
 const page=await browser.newPage({viewport:{width:1720,height:1100},offline:true})
 page.on('pageerror',e=>{throw e})
 await page.goto(pathToFileURL(path.join(src,'src/overview.html')).href)
 await page.setContent('<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{background:#f7f7f3;color:#1d312d;width:1720px;margin:0;padding:24px 38px;font-family:"Microsoft YaHei",sans-serif}header,footer,aside{display:flex;justify-content:space-between;align-items:baseline;gap:8px}header{border-bottom:2px solid #1d312d;padding-bottom:13px;margin-bottom:14px;font-weight:700;font-size:33px}header span{font-size:17px;letter-spacing:1px;color:#477066}main{display:grid;gap:16px 12px;margin:0 auto 18px}h2{font-size:21px;margin:0 0 5px}h2 i{font:700 22px Consolas;color:#007d72;margin-right:9px}small,aside,footer{font-size:16px;color:#566861}aside{padding-top:6px}aside strong{color:#273e37}aside span{font-family:Consolas;font-size:17px;font-weight:bold;color:#245c52}.pic{background:#e5e7e1;display:grid;place-items:center;position:relative;overflow:hidden;width:100%;aspect-ratio:1}img{position:absolute}canvas{display:block;width:100%;height:100%}footer{border-top:1px solid #bcc6bf;padding-top:12px}footer b{font-size:14px;font-weight:400}</style><header></header><main></main><footer></footer>')
 await page.addScriptTag({content:'const MODELS={};\n'+fs.readFileSync(path.join(src,'src/renderer.js'),'utf8')})
 await page.evaluate(({items,stats,probe,guardStats})=>{window.items=items;window.stats=stats;window.probe=probe;window.guardStats=guardStats}, {items,stats,probe,guardStats})
 for(const [k,map] of Object.entries(stats)){
  for(const [a,o] of Object.entries(map)){
   const data=fs.readFileSync(path.join(work,o.glb))
   assert.equal(createHash('sha256').update(data).digest('hex'),o.sha256)
   const rep=await validator.validateBytes(new Uint8Array(data),{uri:k+'-'+a+'.glb'})
   checks.push([k,a,rep.issues.numErrors,rep.issues.numWarnings])
   assert.equal(rep.issues.numErrors+rep.issues.numWarnings,0)
   await page.evaluate(({a,k,x})=>{MODELS[k+'-'+a]=x;let it=items.find(v=>v.k===k);it.rigs[a]=it.rigs.W}, {a,k,x:data.toString('base64')})
  }
 }
 await page.evaluate(x=>{MODELS['drill-V']=x},fs.readFileSync(path.join(src,'交付/models/drill-V.glb')).toString('base64'))
 for(const [mode,name] of [['control','01-同一网格不同表面'],['look','02-颜色与几何'],['depth','03-把已知表面重新输入'],['gate','04-薄边保护开关']]){
  await page.evaluate(async mode=>{
   const q=s=>document.querySelector(s),gate=mode==='gate',depth=mode==='depth'||gate,control=mode!=='look'
   const cols=gate?[['','实拍局部','主测图像，仅供对照'],['S','已知表面','从 S 渲染模拟深度'],['T','模拟 · 保护开','容差 0.50 mm'],['F','模拟 · 保护关','仅关闭额外的薄边保护'],['U','实测 · 保护开','容差 0.50 mm'],['L','实测 · 保护关','仅关闭额外的薄边保护']]:depth?[['','实拍局部','主测图像，仅供对照'],['S','已知表面','用此模型生成模拟深度'],['P','模拟深度','原规则，容差 3.45 mm'],['T','模拟深度','仅收紧容差到 0.50 mm'],['W','真实光场深度','原规则，容差 3.45 mm'],['U','真实光场深度','仅收紧容差到 0.50 mm']]:control?[['','实拍局部','未参与建模'],['W','原薄边保护版','轮廓与深度修剪'],['N','关闭末段平滑','只停用网格顶点平滑'],['X','加密网格','每轴间隔数 × 1.5'],['G','同网格结构光','与 W 同格距、同末段处理'],['S','原结构光版','原点云建面，格距 0.30 mm']]:[['','实拍局部','原始颜色'],['','顶点色','32 张照片加权上色'],['','灰模','同一网格，统一光照'],['','另一版顶点色','前两行为 S，末行为 V 全貌'],['','另一版灰模','前两行为 S，末行为 V 全貌']]
   q('header').innerHTML=(gate?'薄边保护也会阻止内部凹槽成形吗？':depth?'把已知有褶皱的模型转成深度图，原算法能还原吗？':control?'轮廓相近，衣褶和龙眉在哪里丢了？':'原色可见的纹路，在灰模上还在吗？')+'<span>细节诊断　/　12　　'+(gate?'04':depth?'03':control?'01':'02')+'</span>'
   const main=q('main');main.style.gridTemplateColumns='repeat('+cols.length+',1fr)'
   main.innerHTML=cols.map(([a,h,t])=>'<div><h2>'+(a?'<i>'+a+'</i>':'')+h+'</h2><small>'+t+'</small></div>').join('')
   const plan=control?[[0,0,[282,205,146],'雕像 · 裙摆'],[1,2,[225,187,136],'盘龙 · 眉脊与下颌']]:[[0,0,[279,104,144],'雕像 · 手臂和头部'],[1,2,[345,242,174],'盘龙 · 鳞片'],[2,4,[301,139,109],'电钻 · 印刷与沟槽']]
   for(const [i,j,c,title] of plan){
    const it=items[i],key=it.k,f=it.shots[j]
    for(let z=0;z<cols.length;z++){
     const div=document.createElement('div'),pic=document.createElement('div');pic.className='pic';div.appendChild(pic);main.appendChild(div)
     const cap=document.createElement('aside');div.appendChild(cap)
     if(!z){
      const img=new Image();const width=(i===2?640:583)*100/c[2]
      img.style='width:'+width+'%;left:'+(50-c[0]*100/c[2])+'%;top:'+(50-c[1]*100/c[2])+'%'
      img.src='../交付/rgb/'+f.tag+'.png';pic.appendChild(img);cap.innerHTML='<strong>'+title+'</strong><span>#'+f.frame+'</span>'
     }else{
      const canvas=document.createElement('canvas');pic.appendChild(canvas)
      const a=control?cols[z][0]:(i===2?'V':z<=2?'W':'S')
      renderGLB(canvas,it,a,j,i===2&&z>=3?f.crop:c,control||z%2===0?'clay':'color',0,0,660)
      const numbers=stats[key]?.[a]
      cap.innerHTML=depth?'<strong>轮廓 '+(gate?guardStats:probe)[key][a].iou.toFixed(1)+'%</strong><span>内部 '+(gate?guardStats:probe)[key][a].overlap_rgb.toFixed(1)+'%</span>':control?'<strong>'+numbers.faces.toLocaleString('en-US')+' 面</strong><span>'+numbers.overlap15.toFixed(1)+'%</span>':'<strong>'+a+'　'+(z%2?'顶点颜色':'灰模')+'</strong><span>'+(numbers||it.info[a]).faces.toLocaleString('en-US')+' tris</span>'
     }
    }
   }
   q('footer').innerHTML=(gate?'下方为六视角平均轮廓 IoU 与内部强变化位置重合率。两组只切换薄边保护，保留原有轮廓边界和三视角要求。':depth?'下方为六视角平均轮廓 IoU 与实拍内部强变化位置重合率。模拟深度由 S 在 32 个建模机位生成，只用于定位损失。':control?'下方为三角面数和六视角内部强变化位置重合率。数值统计共同可见内部，非截图局部。G 和 S 使用另一次实测。':'颜色和灰模来自同一份 GLB。上两行比较轮廓修剪与结构光，末行是同一电钻的局部与全貌。')+'<b>Vodianyk 等'+(control?'':' · Hinterstoisser 等')+'　CC BY 4.0</b>'
   await Promise.all([...document.images].map(x=>x.decode()));await document.fonts.ready
  },mode)
  await page.locator('body').screenshot({path:path.join(dest,name+'.png')})
 }
 fs.writeFileSync(path.join(dest,'格式检查.json'),JSON.stringify(checks))
 console.log('Checked',checks.length,'models')
}finally{await browser.close()}
