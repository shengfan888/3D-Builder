(()=>{
const $=id=>document.getElementById(id)
const rows=@@SHOTS@@
const key='jb-photo09-v1'
const sense=y=>y===0?'正面':y===90?'透明罩侧':y===180?'正背面':y===270?'蓝发侧':y<90?'透明罩侧前方':y<180?'透明罩侧后方':y<270?'蓝发侧后方':'蓝发侧前方'
const series=[]
for(const [i,e] of [5,25,40].entries()){
 for(let j=0;j<24;j++){
   const y=j*15,code=['L','M','H'][i]
   series.push({id:code+String(j+1).padStart(2,'0'),n:['平视圈','中位圈','高位圈'][i],y,e,h:sense(y)+' · 第 '+(j+1)+' 帧',
    doit:(j===0?'先拍这一高度的空背景作辅助。回到正面，留足所有带尖和底座边缘。':'沿同一方向前进约 15°，保持镜头、高度、曝光、白平衡和主体大小。')+'整组刚性不动，移步后停稳拍摄。',
    check:(j===23?'核对首尾重叠，补一张回到 0° 的闭环检查照。':'和上一张检查相同主体纹理，争取约七成重叠。有遮挡时补中间角。')+' 检查指尖和两只小像都清楚。',frame:null})
 }
}
const plans={short:rows.filter(o=>['A01','A02','A04','A05'].includes(o.id)),main:rows.slice(0,16),more:rows.slice(16),scan:series}
const desc={
short:'只为改现有模型。按 15 个局部等权比较 70 种组合，优先补这四个方向。它们与「补拍 16 张」共享编号和进度，不能单靠这几张做连续扫描。',
main:'8 张全景补遮挡，6 张近景核对表情和结构，最后 2 张留作验收。若本次摆位与原片不同，先加拍新的正面全景，分开记录两次摆位。',
more:'只补仍有疑问的部位。D05 和 D06 用同一机位，分别保留原来的材质条件和单一变化后的样子。背景变化仅作示意。',
scan:'自动建图另拍连续序列。每圈 24 张，先检查平视圈，再补 25° 和 40°。不足处补中间角。空背景、回位检查照、近照和独立验收片不计在 72 张内。'}
let plan='main',i=0,chosen=new Set(),saved=true
try{chosen=new Set(JSON.parse(localStorage.getItem(key)||'[]'))}catch{saved=false}
function save(){try{localStorage.setItem(key,JSON.stringify([...chosen]));saved=true}catch{saved=false}}
const type=o=>({A:'整组补拍',B:'局部近照',C:'留出验收',D:'专项参考'})[o.id[0]]||o.n
const name=o=>(o.id[0]==='C'?'check':o.id[0]==='B'?'detail':o.id[0]==='D'?'look':o.id[0]==='A'?'whole':'scan')+'/'+o.id+'_az'+String(o.y).padStart(3,'0')+'_el'+String(o.e).padStart(2,'0')
const act=()=>plans[plan][i]
window.currentShot=act
function draw(){
 const list=plans[plan],o=act(),n=list.filter(k=>chosen.has(k.id)).length
 document.querySelectorAll('[data-plan]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.plan===plan)))
 $('jump').replaceChildren(...list.map(x=>new Option((chosen.has(x.id)?'已拍 · ':'')+x.id+'　'+x.n+'　'+x.y+'° / '+x.e+'°',x.id)))
 $('jump').selectedIndex=i
 $('step').textContent='已拍 '+n+' / '+list.length
 $('bar').max=list.length;$('bar').value=n
 $('kind').textContent=o.id+'　'+type(o)
 $('title').textContent=o.h
 $('angles').textContent='方位 '+o.y+'°　向下 '+o.e+'°　'+(o.frame?'局部':'全景')
 $('direction').textContent=sense(o.y)
 $('pointer').setAttribute('transform','rotate('+(-o.y)+' 60 60)')
 $('how').textContent=o.doit
 const b=document.createElement('b');b.textContent='核对　'
 $('check').replaceChildren(b,document.createTextNode(o.check))
 $('file').textContent='建议文件名　'+name(o)
 $('preview').classList.toggle('dark',o.id==='D06')
 $('prev').disabled=i===0;$('next').disabled=i===list.length-1
 $('done').textContent=chosen.has(o.id)?'撤销已拍':n===list.length-1?'标记完成':'已拍，下一张'
 $('done').setAttribute('aria-pressed',String(chosen.has(o.id)))
 $('info').textContent=desc[plan]
 $('feedback').textContent=(n===list.length?'本组已完成，可导出清单。 ':'')+(saved?'':'浏览器未启用本地保存，请导出清单。')
 if(window.frameShot)window.frameShot(o)
}
document.querySelectorAll('[data-plan]').forEach(b=>b.onclick=()=>{plan=b.dataset.plan;i=Math.max(0,plans[plan].findIndex(x=>!chosen.has(x.id)));draw()})
$('prev').onclick=()=>{if(i>0)i--;draw()}
$('next').onclick=()=>{if(i<plans[plan].length-1)i++;draw()}
$('jump').onchange=()=>{i=$('jump').selectedIndex;draw()}
$('done').onclick=()=>{
 const id=act().id
 if(chosen.has(id)){chosen.delete(id)}else{
   chosen.add(id)
   const list=plans[plan],next=list.findIndex((x,j)=>j>i&&!chosen.has(x.id))
   const other=list.findIndex(x=>!chosen.has(x.id))
   if(next>=0)i=next
   else if(other>=0)i=other
 }
 save();draw()
}
function csv(items){
 return '\uFEFF'+items.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n'
}
$('export').onclick=()=>{
 const entries=[['机位','已拍','用途','方位度','俯角度','文件名建议','拍法','检查','实际文件','状态批次','实测或偏差','是否允许参与拟合']]
 for(const o of plans[plan])entries.push([o.id,chosen.has(o.id)?'是':'否',type(o),o.y,o.e,name(o),o.doit,o.check,'','','',o.id[0]==='C'?'禁止':o.id[0]==='B'?'局部参考':o.id[0]==='D'?'诊断参考':'按任务核验'])
 const a=document.createElement('a')
 a.download='组像拍摄-'+plan+'.csv';a.href=URL.createObjectURL(new Blob([csv(entries)],{type:'text/csv;charset=utf-8'}))
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
 $('feedback').textContent='已生成 '+(entries.length-1)+' 个机位的 CSV 文件，包含已拍状态和实际文件名栏。'
}
document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT'||e.isComposing)return;if(e.key==='ArrowLeft')$('prev').click();if(e.key==='ArrowRight')$('next').click()})
draw()
})()
