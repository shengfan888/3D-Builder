// Practice mode. State represents gestures on examples only. Never creates production observations.
const tasks=[
 ['group','三件手办','手办、摆件',[[7,'正面','从正面拍全这三件','all'],[6,'右前方','往右走，拍到透明罩侧面'],[5,'背面','绕到背后，拍清飘带','all'],[4,'左后方','换到另一侧，拍清带子根部']],'要做旋转模型，还需要高处和细节照。'],
 ['orbit','花瓶','花瓶、玩具等单件',[[0,'正面','拍全瓶口和瓶底','all'],[0,'侧面','绕到旁边，拍清侧面','all'],[0,'背面','走到背面，再拍一张','all'],[0,'顶部','抬高手，拍清瓶口']],'做旋转模型时，还需要把每个方向之间的照片补齐。'],
 ['label','包装','盒子、标签上的字',[[0,'整个盒子','把盒子和标签一起拍','all'],[0,'正面的字','摆正手机，拍全这行字','type'],[0,'字的侧面','侧移一点，避开反光']],'放大照片，确认第一和最后一个字都清楚。'],
 ['glass','透明罩','玻璃、亮面物品',[[7,'外形','先拍全透明罩的外沿'],[6,'侧面','往旁边挪，避开亮斑']],'换个角度后，亮斑下面的边缘也要看得清。'],
 ['relief','布纹','布纹、浮雕',[[0,'原来的光','架稳手机，先拍一张'],[0,'左侧光','手机别动，把灯放左边'],[0,'右侧光','只把灯换到右边']],'还看得见同一条纹路吗？确认动的是光，物品没有移位。'],
 ['macro','小零件','首饰、小零件',[[0,'大小','在旁边放把尺子','all'],[0,'细节','靠近一点，拍清每个齿'],[0,'厚度','放低手机，拍出厚度']],'放大照片，检查齿数和刻度是否清楚。'],
 ['space','房间','家具、房间',[[0,'起点','站稳后，先拍到墙角','line'],[0,'旁边','横移一步，留住同一个角'],[0,'底部','蹲低一点，拍清柜脚']],'前后照片都要能认出同一个墙角。']
]
const id=k=>document.getElementById(k),click=(k,f)=>id(k).onclick=f
const trace={all:'M16 39V21h18M266 21h18v18M16 361v18h18M266 379h18v-18',type:'M55 186h35m120 0h35M55 236h35m120 0h35',line:'M38 30V370'}
const blank=()=>({step:0,picks:[],trail:[],review:false})
const key='sample-tutorial.v1'
let memo={n:0,sets:tasks.map(blank)},edit=null,recover=null,storeOK=true
try{const t=JSON.parse(localStorage.getItem(key))
 if(t&&tasks[t.n]&&t.sets.length===tasks.length&&t.sets.every((v,i)=>tasks[i][3][v.step]&&Array.isArray(v.picks)&&Array.isArray(v.trail)))memo=t}catch{}
const route=()=>tasks[memo.n],cur=()=>memo.sets[memo.n],steps=()=>route()[3],number=()=>cur().picks.filter(x=>x==='ok').length
function keep(){try{localStorage.setItem(key,JSON.stringify(memo));storeOK=true}catch{storeOK=false}}
function imageFor(k,ix,uid){
 const r=tasks[k],v=r[3][ix]
 if(v[0])return '<img src="'+photos[v[0]]+'" alt="'+v[1]+'示例">'
 const markup=illustration(r[0]).replaceAll('id="','id="'+uid).replaceAll('url(#','url(#'+uid)
 return '<svg viewBox="0 0 300 400" aria-hidden="true">'+markup+'</svg>'
}
function render(){
 const t=cur(),r=route(),p=steps()[t.step],n=steps().length,count=number(),missing=n-count
 keep()
 id('capture').hidden=t.review;id('done').hidden=!t.review
 if(t.review){
  document.querySelector('.links a').href='完整路线演练.html#'+r[0]
  id('result').textContent=missing?(count?'还可以补 '+missing+' 张':'还没拍，选一张开始'):'已记录 '+count+' 张示例'
  id('resultNote').textContent=missing?'点空格可以补拍，点图片可以重拍。':r[4]
  id('strip').innerHTML=steps().map((v,i)=>{
   const chosen=t.picks[i]==='ok'
   return '<button data-edit="'+i+'">'+(chosen?imageFor(memo.n,i,'shot'+i):'<div class="empty">+</div>')+'<b>'+v[1]+'<span>'+(chosen?'重拍':'补拍')+'</span></b></button>'
  }).join('')
  id('next').textContent=missing?'去拍'+steps()[steps().findIndex((v,i)=>t.picks[i]!=='ok')][1]:'保存练习记录'
  id('again').textContent=recover?'撤销重新开始':'重新练习'
  id('saved').textContent=storeOK?'记录只含拍摄清单，不含照片。':'当前进度无法自动保存，请下载记录。'
  id('saveNow').hidden=!missing
  id('return').textContent='‹　回到取景'
  id('done').scrollTop=0
  return
 }
 id('name').textContent=r[1]+' · 换示例'
 id('progress').textContent='已拍 '+count+' 张　›'
 id('step').textContent=edit!==null?(t.picks[t.step]==='ok'?'重拍':'补拍')+' · '+p[1]:'第 '+(t.step+1)+' 张 / 共 '+n+' 张'
 id('cue').textContent=p[2]
 id('go').textContent=edit===null?'模拟拍照':(t.picks[t.step]==='ok'?'确定重拍':'模拟补拍')
 id('status').textContent=storeOK?'用样图练习，不会打开相机':'只能临时记录，请在结束时保存清单'
 id('last').textContent=edit!==null?'取消':'上一步'
 id('last').style.visibility=edit!==null||t.trail.length?'visible':'hidden'
 id('later').style.visibility=edit===null?'visible':'hidden'
 id('photo').hidden=!p[0];id('example').toggleAttribute('hidden',!!p[0])
 if(p[0]){id('photo').src=photos[p[0]];id('photo').alt=p[1]+'示例'}else{id('example').innerHTML=illustration(r[0])}
 id('toggle').setAttribute('aria-pressed',String(!memo.clean))
 id('lines').innerHTML=p[3]&&!memo.clean?'<path d="'+trace[p[3]]+'"/>':''
}
function report(){
 const t=cur(),r=route()
 const lines=[r[1]+'拍摄练习 · 示例记录','本次为操作演练，没有拍摄或保存照片。','',...steps().map((v,i)=>(t.picks[i]==='ok'?'已练习':'待补')+'　'+v[1]+'　'+v[2]),'',r[4]]
 const a=document.createElement('a');a.download=r[1]+'-练习记录.txt';a.href=URL.createObjectURL(new Blob(['\uFEFF',lines.join('\r\n')],{type:'text/plain;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 id('saved').textContent='已请求保存清单，记录不含照片。'
}
function select(ix){edit=cur().step;cur().review=false;cur().step=ix;recover=null;render()}
function mark(ok){
 const s=cur()
 if(s.review)return
 recover=null
 const prev=s.picks[s.step]||null
 s.trail.push([s.step,prev])
 if(ok||prev!=='ok')s.picks[s.step]=ok?'ok':'later'
 if(edit!==null){s.step=edit;edit=null;s.review=true}
 else{
  let next=steps().findIndex((v,i)=>i>s.step&&!s.picks[i])
  if(next<0)next=steps().findIndex((v,i)=>!s.picks[i])
  if(next<0)s.review=true
  else s.step=next
 }
 render()
 if(s.review)id('next').focus({preventScroll:true})
}
function openMenu(){
 const sheet=id('choices')
 id('options').innerHTML=tasks.map((v,i)=>'<button data-pick="'+i+'">'+imageFor(i,0,'menu'+i)+v[2]+(i===memo.n?'<b>当前</b>':'')+'</button>').join('')
 id('capture').inert=true;id('done').inert=true;sheet.show();sheet.scrollTop=0
}
function closeMenu(){id('choices').close();id('capture').inert=false;id('done').inert=false;id('options').innerHTML=''}
click('objects',openMenu);click('swap',openMenu);click('dismiss',closeMenu)
click('toggle',()=>{memo.clean=!memo.clean;render();id('status').textContent=memo.clean?'辅助线已关':steps()[cur().step][3]?'辅助线已开':'当前角度不用辅助线'})
click('options',e=>{const b=e.target.closest('button');if(!b)return;closeMenu();if(edit!==null){cur().step=edit;cur().review=true}edit=null;recover=null;memo.n=+b.dataset.pick;render()})
click('progress',()=>{if(edit!==null)cur().step=edit;edit=null;cur().review=true;render()})
click('return',()=>{cur().review=false;render()})
click('simulate',()=>mark(true));click('later',()=>mark(false))
click('last',()=>{
 const s=cur()
 if(edit!==null){s.review=true;s.step=edit;edit=null}
 else if(s.trail.length){const [i,prev]=s.trail.pop();s.step=i;s.picks[i]=prev}
 render()
})
click('strip',e=>{const b=e.target.closest('button');if(b)select(+b.dataset.edit)})
click('next',()=>{if(number()===steps().length)report();else select(steps().findIndex((v,i)=>cur().picks[i]!=='ok'))})
click('saveNow',report)
click('again',()=>{if(recover){memo.sets[memo.n]=recover;recover=null}
 else{recover=cur();memo.sets[memo.n]=blank();cur().review=true}render()})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&id('choices').open){e.preventDefault();closeMenu()}})
render()
