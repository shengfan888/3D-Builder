const $=s=>document.getElementById(s),on=(k,f)=>$(k).onclick=f,scenes=data.scenes
const glyph={
 group:'M7 20v-2a5 5 0 0 1 10 0v2H7ZM9 8a3 3 0 1 0 6 0 3 3 0 1 0-6 0M4 9a2.4 2.4 0 0 0 1 4M20 9a2.4 2.4 0 0 1-1 4M2 19q0-3 3-4m17 4q0-3-3-4',
 orbit:'M7 11V6l5-3 5 3v5l-5 3-5-3ZM7 6l5 3 5-3m-5 3v5M4 12Q-2 18 12 20q14-1 8-8M8 17l4 3-4 2',
 label:'M3 5h18v14H3ZM7 9h10M7 13h6m-6 3h4',
 relief:'M3 8q5 0 9-5l9 5-9 5-9-5M3 12l9 5 9-5M3 16l9 5 9-5',
 glass:'M9 3h6l-1 5q9 8 3 13H7Q1 16 10 8ZM3 5h4M5 3v4M18 7h4m-2-2v4',
 macro:'M9 2a7 7 0 1 0 0 14 7 7 0 1 0 0-14m5 12 7 7M6 9h6M9 6v6',
 space:'M3 6l9-3 9 3v14l-9-3-9 3ZM12 3v14m3-8 3 1v8',
 ink:'M3 9V4h5m8 0h5v5M3 15v5h5m13-5v5h-5M9 12h6m-3-3v6',
 off:'M3 9V4h5m8 0h5v5M3 15v5h5m13-5v5h-5M3 2l18 20',
 grid:'M3 3h7v7H3ZM14 3h7v7h-7ZM3 14h7v7H3ZM14 14h7v7h-7Z',
 later:'M5 18v-4q0-6 6-6h9m-5-5 5 5-5 5',
 check:'m5 12 4 4 10-10',close:'m6 6 12 12M6 18 18 6',
 more:'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M9 10q0-3 3-3c3 0 4 3 1 5q-1 .6-1 2m0 3h.01',
 right:'M3 16Q9 6 21 12m-4-6 4 6-6 2M6 20h2m3 0h2',
 left:'M21 16Q15 6 3 12m4-6-4 6 6 2m9 6h-2m-3 0h-2',
 back:'M5 17C1 12 5 5 12 5s11 6 6 12M19 11l-1 6 5-1M9 20h6',
 up:'M5 20h14M12 16V3m-6 6 6-6 6 6',
 down:'M5 21h14M12 3v13m-6-6 6 6 6-6',
 eye:'M2 12Q12-2 22 12 12 26 2 12ZM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0',
 side:'M3 12h18m-4-4 4 4-4 4M7 8l-4 4 4 4',
 lock:'M6 10h12v10H6ZM8 10V7a4 4 0 0 1 8 0v3m-4 4v2',
 fit:'M3 9V4h6m6 0h6v5M3 15v5h6m6 0h6v-5',
 align:'M3 5h18M3 19h18M8 15l3-6h2l3 6m-7-2h6',
 anchor:'M3 12h5m8 0h5m-9-9v5m0 8v5M5 12a7 7 0 1 0 14 0 7 7 0 1 0-14 0',
 dark:'M19 15a8 8 0 1 1-9-11q-4 11 9 11Z',
 light:'M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M19 5l-1 1',
 ruler:'M3 8h18v8H3Zm4 0v5m3-5v3m4-3v5m3-5v3',
 near:'M3 5h5m-5 0v5m18-5h-5m5 0v5M6 16h12m-15 3h18',
 level:'M6 4v16m12-16v16M3 5h18M3 19h18',
 lamp:'M2 11a5 5 0 1 1 8 4q-1 1-1 2H5q0-1-1-2a5 5 0 0 1-2-4ZM5 20h4m-3 2h2M15 11h7m-3-3 3 3-3 3M7 2v1'
}
function icon(key){
 const angle={lampL:0,lampU:90,lampR:180,lampD:270}[key]
 if(angle!=null)return '<svg class="symbol" aria-hidden="true" viewBox="0 0 24 24"><g transform="translate(12 12) rotate('+angle+')"><path transform="translate(-7 0) rotate('+(-angle)+') scale(.7) translate(-7 -12)" d="M1 10a6 6 0 1 1 10 4q-2 2-2 4H5q0-2-2-4a6 6 0 0 1-2-4ZM5 21h4"/><path d="M0 0h10M6-4l4 4-4 4"/></g></svg>'
 return '<svg class="symbol" aria-hidden="true" viewBox="0 0 24 24"><path d="'+glyph[key]+'"/></svg>'
}
function lines(t){
 const corner=(x,y,w,h,k=18)=>'<path d="M'+x+' '+(y+k)+'v-'+k+'h'+k+' M'+(x+w-k)+' '+y+'h'+k+'v'+k+'M'+(x+w)+' '+(y+h-k)+'v'+k+'h-'+k+'M'+(x+k)+' '+(y+h)+'h-'+k+'v-'+k+'"/>'
 return ({outside:corner(15,20,270,360,15),type:'<path d="M56 186h34m120 0h34M56 235h34m120 0h34"/>',vertical:'<path d="M42 28V371" stroke-dasharray="12 6"/>',none:''})[t]
}
const fresh=()=>({i:0,choices:{},later:{},log:[],waiting:{}})
const code='lens14.1.2',init=()=>({index:0,ink:true,sets:scenes.map(fresh),table:false,speed:false})
let state=init(),undo=null,stage='live',returnFocus=null,storeOK=true
const here=()=>state.sets[state.index],scene=()=>scenes[state.index],slot=()=>scene().slots[here().i]
try{const st=JSON.parse(localStorage.getItem(code))
 if(st&&scenes[st.index]&&st.sets.length===scenes.length&&st.sets.every((v,i)=>v.choices&&v.later&&Array.isArray(v.log)&&scenes[i].slots[v.i]))state=st
}catch{}
const persist=()=>{try{localStorage.setItem(code,JSON.stringify(state));storeOK=true}catch{storeOK=false}}
const chosen=()=>Object.keys(here().choices).length
const caption=q=>q.role==='holdout'?'单独留作检查':q.role==='light'?'光线参考':q.role==='reference'?'细节参考':'整体拍摄'
const active=()=>stage==='live'
const used=q=>here().choices[q.id]
const notice=()=>!storeOK?'进度仅本次保留，可导出记录':stage==='end'?'可以回到清单补拍':stage==='confirm'?'回看已隐藏所有辅助线':'样图演练，不调用相机'
function render(msg=''){
 persist()
 const s=scene(),r=here(),q=slot(),m=q.mobile,i=r.i,n=s.slots.length,selected=chosen(),repeat=used(q),finished=stage==='end'
 const ref=s.id==='glass'?6:s.id==='group'?(['A02','A06','A07','B06','C02'].includes(q.id)?5:7):null
 $('actual').hidden=!ref;$('art').toggleAttribute('hidden',!!ref)
 if(ref){if($('actual').dataset.index!==String(ref)){$('actual').src=photos[ref];$('actual').dataset.index=ref}}
 else if($('art').dataset.kind!==s.id){$('art').innerHTML=illustration(s.id);$('art').dataset.kind=s.id}
 $('sceneName').textContent=s.name
 $('ink').innerHTML=icon(state.ink?'ink':'off');$('ink').setAttribute('aria-pressed',String(state.ink))
 $('drawing').innerHTML=lines(m.ink);$('drawing').toggleAttribute('hidden',!(state.ink&&active()&&m.ink!=='none'))
 $('ink').disabled=!active();$('scene').disabled=stage==='confirm'
 $('ink').title=state.ink?'隐藏构图辅助':'显示构图辅助'
 $('queueOpen').setAttribute('aria-label','打开清单，已选 '+selected+' 张，共 '+n+' 张')
 $('count').textContent=selected+' / '+n;$('skipText').textContent=repeat||r.waiting[q.id]?'下一张':'稍后拍'
 $('live').hidden=!active();$('confirm').hidden=stage!=='confirm';$('end').hidden=!finished
 $('hint').disabled=!active()
 let action=m.cue,symbol=m.icon,topic=s.id==='orbit'?['低处','中间','高处'][Math.floor(i/24)]+'一圈 · 第 '+(i%24+1)+' 张':q.name
 if(s.id==='orbit'&&state.table){action=i%24===0?'手机固定，先拍这一圈':'转台转一格，停稳再拍';symbol='orbit';topic='转台 · '+topic}
 if(s.id==='relief'&&i>0)topic='手机和物体别动'
 if(s.id==='glass')topic=i===1||i===2?'只换背景':'观察外边缘'
 if(s.id==='space')topic=['起点','沿边走','转角','接地处','回到起点'][i]
 if(s.id==='group'&&i<8)topic=i<4?'拍全这三件':'从高处拍'
 if(s.id==='group'&&i>=8&&i<14)topic=['主角的脸','主角侧面','蓝发小像','透明罩','透明罩','背篮'][i-8]
 if(q.role==='holdout')topic='单独留作检查'
 if(s.id==='macro')topic='小零件'
 if(repeat)topic+=' · 已选，可重拍'
 if(stage==='confirm'||stage==='decide'){action=m.check;topic=stage==='decide'?'回看这一张':'看一眼再选';symbol='eye'}
 if(stage==='decide'){$('ink').disabled=true;$('scene').disabled=true;$('confirm').hidden=false}
 if(finished){action=Object.keys(r.waiting).length?'清单里还有照片待看':selected===n?'这组拍完了':'还剩 '+(n-selected)+' 张可以补拍';topic='已选 '+selected+' / '+n;symbol=selected===n?'check':'later'}
 $('where').textContent=topic;$('where').className=q.role==='holdout'?'test':''
 $('saying').textContent=action;$('pict').innerHTML=icon(symbol)
 $('more').hidden=!active()
 const pending=Object.keys(r.waiting).length
 $('safety').textContent=pending&&active()?'已存待看 '+pending+' 张 · 演练':msg||notice()
 const rad=s.id==='orbit'?Math.floor(i/24)*24:0
 $('trail').innerHTML=s.slots.slice(rad,rad+24).map((v,j)=>'<span class="'+(i===rad+j?'now':used(v)?'picked':r.waiting[v.id]?'saved':'')+'"></span>').join('')
 $('trail').style.visibility=active()?'visible':'hidden'
 document.querySelectorAll('#quick button').forEach((b,k)=>{b.disabled=['confirm','decide'].includes(stage);b.setAttribute('aria-pressed',String(k===state.index))})
}
function chooseIndex(index){
 if(['confirm','decide'].includes(stage))return
 state.index=index;stage='live';undo=null;hide();render()
}
function next(){
 const r=here(),s=scene()
 for(let off=1;off<=s.slots.length;off++){
  const j=(r.i+off)%s.slots.length,k=s.slots[j].id
  if(!r.choices[k]&&!r.later[k]&&!r.waiting[k]){r.i=j;stage='live';return}
 }
 stage='end'
}
function advance(keep,pending=false){
 if(keep&&!['confirm','decide'].includes(stage)||!keep&&!active())return
 undo=null
 const s=here(),q=slot()
 const oldIndex=s.i
 if(pending){s.log.push(q.id);s.waiting[q.id]=s.log.length;delete s.later[q.id]}
 else if(keep){if(!s.waiting[q.id])s.log.push(q.id);s.choices[q.id]=s.waiting[q.id]||s.log.length;delete s.later[q.id];delete s.waiting[q.id]}
 else if(!used(q)&&!s.waiting[q.id]){s.later[q.id]=true}
 next();render(stage==='end'?notice():keep?'已选好上一张 · 样图演练':'已跳到下一张 · 样图演练')
 if(Object.keys(s.waiting).length&&(stage==='end'||Math.floor(s.i/24)!==Math.floor(oldIndex/24)))queue('点格子回看，确认后再采用。')
}
const dialog=$('panel')
function hide(){
 if(!dialog.open)return
 dialog.close()
 for(const b of $('camera').children)if(b!==dialog)b.inert=false
 $('quick').inert=false
 if(returnFocus&&!returnFocus.disabled)returnFocus.focus({preventScroll:true})
}
function sheet(title,content){
 if(!dialog.open)returnFocus=document.activeElement
 $('panelTitle').textContent=title;$('contents').innerHTML=content
 if(!dialog.open){
  for(const b of $('camera').children)if(b!==dialog)b.inert=true
  $('quick').inert=true
  dialog.show()
 }
 $('close').focus({preventScroll:true});dialog.scrollTop=0
}
const row=(label,note,img,attr,current=false)=>'<button class="choice" '+attr+'>'+icon(img)+'<span><b>'+label+'</b><small>'+note+'</small></span>'+(current?icon('check'):'')+'</button>'
function routes(){
 sheet('今天要拍什么？',scenes.map((s,i)=>row(s.name,s.why,s.id,'data-go="'+i+'"',i===state.index)).join('')+'<p>每个场景各自保留进度。演练只用固定样图。</p>')
}
function help(){
 const s=scene(),q=slot(),m=q.mobile,table=state.table&&s.id==='orbit'
 const action=table?'手机固定，转台带着标记一起转。每次停稳再拍。':m.why
 const pose=q.planAz==null?'':'<p>参考位置为从正面往右绕 '+q.planAz+'°，向下看 '+q.planDown+'°。这是拍摄计划，手机没有测量角度。</p>'
 const toggle=s.id==='orbit'?'<button class="minor" data-action="turn">'+(table?'换成我绕着拍':'换成转台拍')+'</button>':''
 const explanation={outside:'四角以内留住整件，别切掉边角。',type:'短线用来放平字行，不会自动识别。',vertical:'用短竖线和门框比一比。它没有测量水平。',none:'这一张保留干净画面，避免挡住细节。'}[m.ink]
 sheet('这张怎么拍', '<div class="hintArt">'+icon(table?'orbit':m.icon)+'</div><h3>'+action+'</h3><p>'+m.check+'</p>'+toggle+'<p>'+explanation+'</p><details><summary>查看拍摄计划</summary><p>'+q.id+' · '+caption(q)+' · '+q.name+'</p>'+pose+'<p>'+s.stop+'</p></details>')
}
function queue(note=''){
 const s=scene(),r=here(),n=s.slots.length
 const opts=s.id==='orbit'?row(state.table?'转台拍':'我绕着拍','点这里切换拍法','orbit','data-action="turn2"')+row('拍完一圈再看',state.speed?'已开 · 每圈首张仍单独确认':'已关 · 每张都单独确认','grid','data-action="speed" aria-pressed="'+state.speed+'"',state.speed):''
 const wait=Object.keys(r.waiting)
 const batch=[...new Set(wait.map(id=>id[0]))].map(c=>'<button class="minor" data-action="adopt" data-circle="'+c+'">已看过，采用'+({L:'低位',M:'中位',H:'高位'}[c])+'待看的 '+wait.filter(id=>id[0]===c).length+' 张</button>').join('')
 const list=s.slots.map((v,j)=>'<button aria-current="'+(j===r.i)+'" data-slot="'+j+'">'+v.id+'<small>'+(used(v)?'已选':r.waiting[v.id]?'待看':r.later[v.id]?'稍后':v.role==='holdout'?'检查':'待拍')+'</small></button>').join('')
 sheet('已选 '+chosen()+' / '+n,'<p role="status">'+(note||'点任一格继续。拍过的也可以重拍。')+'</p>'+batch+opts+'<div class="plan">'+list+'</div><p>'+s.stop+'</p><button class="minor" data-action="export">导出演练记录</button><button class="minor" data-action="reset">'+(undo?'撤销这次重置':'重置这个场景')+'</button>')
}
function download(){
 const a=document.createElement('a')
 const payload={kind:'simulation-only',version:data.displayVersion,state}
 a.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}))
 a.download='采样演练记录.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function selectSlot(i){here().i=i;stage=here().waiting[slot().id]?'decide':'live';undo=null;hide();render()}
function pick(e){
 const b=e.target.closest('button');if(!b)return
 if(b.hasAttribute('data-go'))return chooseIndex(+b.dataset.go)
 if(b.hasAttribute('data-slot'))return selectSlot(+b.dataset.slot)
 const a=b.dataset.action
 if(a==='speed'){state.speed=!state.speed;render();queue(state.speed?'每圈第一张先确认。之后自己按快门，拍完再看。':'恢复每张确认。')}
 if(a==='adopt'){
  const r=here();for(const k of Object.keys(r.waiting))if(k[0]===b.dataset.circle){r.choices[k]=r.waiting[k];delete r.waiting[k]}undo=null;hide()
  if(chosen()===scene().slots.length)stage='end'
  else if(!active()||used(slot()))next()
  render('已采用待看照片 · 演练')
 }
 if(a==='reset'){if(undo){state.sets[state.index]=undo;undo=null}else{undo=here();state.sets[state.index]=fresh()}stage='live';render();queue(undo?'已清空演练进度，可撤销。':'进度已恢复。')}
 if(a==='export'){download();queue('已请求保存演练记录。')}
 if(a==='turn'||a==='turn2'){state.table=!state.table;render();a==='turn'?help():queue()}
}
$('quick').innerHTML=scenes.map((s,i)=>'<button data-go="'+i+'">'+icon(s.id)+s.name+'</button>').join('')
$('miniIcon').innerHTML=icon('grid');$('skipIcon').innerHTML=icon('later');$('more').innerHTML=icon('more');$('close').innerHTML=icon('close')
on('quick',pick);on('contents',pick);on('scene',routes);on('close',hide);on('hint',help)
on('queueOpen',()=>queue());on('checkQueue',()=>queue())
on('resume',()=>{const i=scene().slots.findIndex(v=>!used(v));selectSlot(i>=0?i:0)})
on('ink',()=>{state.ink=!state.ink;render(state.ink?(slot().mobile.ink==='none'?'本张不用框 · 其他场景已开启':'构图辅助已开'):'构图辅助已关')})
on('shoot',()=>{if(!active())return
 if(scene().id==='orbit'&&state.speed&&here().i%24!==0&&used(scene().slots[Math.floor(here().i/24)*24])&&!used(slot())){advance(false,true);return}
 stage='confirm';undo=null;render();$('use').focus({preventScroll:true})})
on('again',()=>{if(stage==='decide')delete here().waiting[slot().id];stage='live';render();$('shoot').focus({preventScroll:true})})
on('use',()=>{advance(true);$(active()?'shoot':'checkQueue').focus({preventScroll:true})})
on('skip',()=>advance(false))
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&dialog.open){e.preventDefault();hide()}})
$('camera').addEventListener('click',e=>{if(e.target===$('camera')&&dialog.open)hide()})
const requested=scenes.findIndex(v=>v.id===location.hash.slice(1))
if(requested>=0)state.index=requested
render()
