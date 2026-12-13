const el=id=>document.getElementById(id),storeKey='sample14.proto.v1'
const empty=()=>({i:0,adopt:{},postpone:{},attempt:{}})
let state={scene:0,level:2,sets:cfg.scenes.map(empty)},pending=false,undo=null,okStore=true
try{const old=JSON.parse(localStorage.getItem(storeKey));if(old&&cfg.scenes[old.scene]&&old.sets.length===cfg.scenes.length&&old.sets.every((v,i)=>v.adopt&&v.attempt&&v.postpone&&cfg.scenes[i].slots[v.i])&&[0,1,2].includes(old.level))state=old}catch{}
const cur=()=>state.sets[state.scene],route=()=>cfg.scenes[state.scene],shot=()=>route().slots[cur().i]
const controls=['change','select','clear','save','toggle']
const pop=t=>{el('notice').textContent=t+(okStore?'':' 仅会话内有效。')}
function save(){try{localStorage.setItem(storeKey,JSON.stringify(state));okStore=true}catch{okStore=false}}
const marks={fit:'建模候选',holdout:'独立留验',reference:'局部参考',light:'变光参考'}
const imgs={group:7,glass:6}
const roles={group:'正面原片 · 位置参考',glass:'侧面原片 · 罩沿参考'}
const art={
 orbit:'<path d="M112 83H188L184 117Q184 129 202 144Q239 178 218 280L205 322Q150 339 95 322L82 280Q61 178 98 144Q116 129 116 117Z" fill="#c0cfbf"/><ellipse cx="150" cy="83" rx="38" ry="7" fill="#537067"/><path d="M79 215Q150 238 221 215M80 227Q150 250 220 227M92 279Q150 296 208 279M110 167Q86 205 108 265" fill="none"/>',
 label:'<path d="M53 84L203 76L247 101V316L205 330L53 317Z" fill="#b89f83"/><path d="M53 84L205 94V330M205 94L247 101" fill="none"/><path d="M70 136H190V248H70Z" fill="#ece7de"/><text x="81" y="175" font-size="17" font-weight="700" stroke="none" fill="#283834">TYPE 024</text><path d="M82 188H172M82 197H152M82 217H100M110 217H165M82 228H179" fill="none"/>',
 relief:'<path d="M54 298Q32 245 53 181L50 89Q90 54 155 82T247 79L254 306Q204 343 145 310T54 298" fill="#a3acb5"/>'+Array.from({length:8},(_,i)=>'<path d="M'+(58+i*24)+' 98q-27 48 3 101t0 93" fill="none" stroke="'+(i%2?'#6c7985':'#354352')+'" stroke-width="'+(i%2?6:3)+'"/>').join(''),
 macro:'<g transform="translate(150 187)"><circle r="70" fill="#b9bbb2"/>'+Array.from({length:16},(_,i)=>'<rect x="-8" y="-84" width="16" height="18" transform="rotate('+i*22.5+')" fill="#b9bbb2"/>').join('')+'<circle r="23" fill="#505755"/><circle r="49" fill="none"/></g><path d="M44 295H256V324H44Z" fill="#d0c4b0"/>'+Array.from({length:21},(_,i)=>'<path d="M'+(50+i*10)+' 295v'+(i%5?9:18)+'"/>').join(''),
 space:'<path d="M0 0H300V400H0" fill="#b9b9ad"/><path d="M188 0V283L0 362V0" fill="#ded7ca"/><path d="M0 362L188 283 300 321V400H0Z" fill="#8e806f"/><path d="M35 129L120 149 153 143V284L119 299 35 275Z" fill="#596f68"/><path d="M119 149V299M35 198L119 218 153 209M75 138V207M52 126L87 133 96 109 64 102Z" fill="none"/><path d="M224 80L300 59V208L224 210Z" fill="#eff1ed"/>'}
function corners(x,y,w,h){return '<path d="M'+x+' '+(y+22)+'v-22h22 M'+(x+w-22)+' '+y+'h22v22M'+(x+w)+' '+(y+h-22)+'v22h-22M'+(x+22)+' '+(y+h)+'h-22v-22"/>'}
function guide(q){
 const g=q.guide
 if(g==='test')return '<path d="M12 20h32m-16-7v14 M256 380h32m-16-7v14"/>'
 if(g==='anchor'||g.startsWith('lamp')){
  const angle={lampL:0,lampU:90,lampR:180,lampD:270}[g]
  return '<path d="M135 200h30m-15-15v30"/>'+corners(58,75,184,248)+(angle==null?'':'<path transform="rotate('+angle+' 150 200)" stroke-width="3" d="M19 200h82m-13-13 13 13-13 13"/>')
 }
 if(g==='vertical')return '<path d="M60 22V378M241 22V378M8 297H292" stroke-dasharray="8 6"/>'
 if(g==='overlap')return '<path d="M102 32V369" stroke-dasharray="8 4"/><path d="M17 65H89m-12-10 12 10-12 10"/>'
 if(g==='label')return corners(63,131,135,124)+'<path d="M72 181H190M72 236H190" stroke-dasharray="5 4"/>'
 if(g==='glass')return corners(115,181,120,109)+'<path d="M130 250h26m8 0h25m9 0h22" stroke-dasharray="4 3"/>'
 if(g==='detail'&&route().id==='group')return q.id==='B03'?corners(35,211,96,74):['B04','B05'].includes(q.id)?corners(169,183,88,72):q.id==='B06'?corners(138,120,100,188):corners(99,27,73,71)
 if(g==='detail')return corners(55,90,190,195)
 if(g==='orbit')return corners(55,53,190,290)+'<path d="M31 337H269" stroke-dasharray="6 6"/>'
 return corners(15,17,270,365)
}
function draw(){
 const s=route(),q=shot(),id=s.id,photo=imgs[id],src=photo?(id==='group'&&['A02','A06','A07','B06','C02'].includes(q.id)?5:photo):0
 el('reference').hidden=!photo;el('drawing').toggleAttribute('hidden',!!photo)
 if(src){if(el('reference').dataset.n!==String(src)){el('reference').src=images[src];el('reference').dataset.n=src}el('refname').textContent=src===5?'背面原片 · 位置参考':roles[id]}
 else{el('drawing').innerHTML='<g stroke="#283632" stroke-width="2.1" stroke-linejoin="round">'+art[id]+'</g>';el('refname').textContent=s.subject+' · 示意图'}
 el('level').textContent='辅助线 · '+['关','淡','开'][state.level]
 el('guides').dataset.show=pending?0:state.level
 el('guides').innerHTML=guide(q)
 el('purpose').textContent=marks[q.role];el('location').textContent=q.id+'　'+(pending?'模拟回看':q.planAz===null?q.name:'计划 '+q.planAz+'°　俯角 '+q.planDown+'°')
 el('action').textContent=pending?q.check.split(/[。；]/)[0]+'。':q.cue
 const a=(q.planAz||0)*Math.PI/180
 el('map').toggleAttribute('hidden',q.planAz===null||pending||state.level===0)
 el('map').innerHTML='<circle cx="37" cy="34" r="24" fill="none" stroke="currentColor" stroke-dasharray="2 4"/><path stroke="currentColor" d="M37 34L'+(37+24*Math.sin(a))+' '+(34+24*Math.cos(a))+'"/><circle cx="'+(37+24*Math.sin(a))+'" cy="'+(34+24*Math.cos(a))+'" r="5" fill="currentColor"/><circle cx="37" cy="34" r="7" fill="currentColor"/><text x="37" y="72" font-size="10" fill="currentColor" text-anchor="middle">正面</text>'
}
function render(msg=''){
 const s=route(),r=cur(),q=shot(),a=Object.keys(r.adopt).length,n=s.slots.length,wait=Object.keys(r.postpone).length
 const done=a===n
 save();draw()
 controls.forEach(k=>el(k).disabled=pending)
 el('level').disabled=pending
 el('select').value=s.id;el('legend').textContent=s.legend
 el('check').textContent=q.check;el('stop').textContent=s.stop
 el('slotName').textContent=q.id+'　'+q.name+'　·　'+(r.adopt[q.id]?'已采用':r.postpone[q.id]?'稍后拍':'待拍')
 el('slots').textContent=a+' / '+n+'　清单'
 el('progress').textContent=done?'本路线已选齐':'已采用 '+a+' / '+n
 el('scale').firstElementChild.style.width=(100*a/n)+'%'
 el('summary').textContent='待补 '+(n-a)+' 项，含稍后拍 '+wait+' 项。'+(s.id==='orbit'?'过渡和验收另计。':'再次进入已采用机位可复拍。')
 el('queue').innerHTML=s.slots.map((v,j)=>'<button data-ix="'+j+'" '+(pending?'disabled ':'')+'aria-current="'+(r.i===j)+'" class="'+(r.adopt[v.id]?'used':'')+'">'+v.id+'<small>'+(r.adopt[v.id]?'已选':r.postpone[v.id]?'稍后':v.role==='holdout'?'留验':'待拍')+'</small></button>').join('')
 el('clear').textContent=undo?'撤销重置':'重置此路线'
 el('review').hidden=!pending;el('shoots').hidden=pending
 el('later').textContent=r.adopt[q.id]?'下一项':'稍后拍'
 el('foot').textContent=pending?'回看隐藏辅助线 · 原记录保留至新选择确认':done?'本路线演练完成 · 未产生照片或测量结果':'模拟快门 · 不调用相机 · 不保存照片'
 pop(msg)
}
function advance(){
 const r=cur(),s=route(),n=s.slots.length
 for(const retry of [false,true]){
  for(let offset=1;offset<=n;offset++){const i=(r.i+offset)%n,k=s.slots[i].id;if(!r.adopt[k]&&(retry||!r.postpone[k])){r.i=i;return}}
 }
 r.i=(r.i+1)%n
}
const show=b=>{el('queue').hidden=!b;el('toggle').textContent=b?'收起机位':'查看机位';el('toggle').setAttribute('aria-expanded',String(b))}
const topView=()=>{window.scrollTo(0,0);el('shutter').focus({preventScroll:true})}
const click=(id,f)=>el(id).addEventListener('click',f)
el('select').innerHTML=cfg.scenes.map(s=>'<option value="'+s.id+'">'+s.title+' · '+s.slots.length+' 项</option>').join('')
el('select').onchange=e=>{if(!pending){state.scene=cfg.scenes.findIndex(v=>v.id===e.target.value);undo=null;show(false);render();topView()}}
click('change',()=>{el('select').focus({preventScroll:true});el('select').scrollIntoView({block:'center'})})
click('level',()=>{state.level=(state.level+2)%3;render()})
click('later',()=>{undo=null;if(!cur().adopt[shot().id])cur().postpone[shot().id]=true;advance();render('已定位下一个机位。')})
click('shutter',()=>{if(pending)return;pending=true;undo=null;render();el('keep').focus({preventScroll:true})})
click('reject',()=>{pending=false;render('保持原记录。');topView()})
click('keep',()=>{if(!pending)return;const r=cur(),k=shot().id;r.adopt[k]=(r.attempt[k]||0)+1;r.attempt[k]=r.adopt[k];delete r.postpone[k];pending=false;advance();render(k+' 已采用。');topView()})
click('clear',()=>{if(undo){state.sets[state.scene]=undo;undo=null;render('已恢复。')}else{undo=cur();state.sets[state.scene]=empty();render('可立即撤销。')}})
click('toggle',()=>show(el('queue').hidden))
click('slots',()=>{show(true);el('toggle').focus({preventScroll:true});el('toggle').scrollIntoView({block:'center'})})
el('queue').onclick=e=>{const btn=e.target.closest('button');if(!btn||pending)return;cur().i=+btn.dataset.ix;undo=null;render();topView()}
click('back',()=>{if(pending){window.scrollTo(0,0);el('keep').focus({preventScroll:true})}else topView()})
click('save',()=>{
 const a=document.createElement('a'),payload={kind:'simulation-only',guide:cfg.version,scenes:cfg.scenes.map((s,i)=>({id:s.id,...state.sets[i]}))}
 const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));a.href=url;a.download='演练记录.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);pop('已请求下载演练记录。')
})
render()
