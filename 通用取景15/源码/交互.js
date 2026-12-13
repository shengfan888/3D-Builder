const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s))
const glyphs={
 photos:'<rect x="6.5" y="3" width="14.5" height="15.5" rx="2.5"/><path d="m7 15 4.2-4 3 3 2.3-2.2 4 4M3 7v12a2 2 0 0 0 2 2h12"/><circle cx="16.5" cy="7.7" r="1"/>',
 list:'<rect x="4.5" y="4" width="15" height="17" rx="3"/><path d="m8 12 2.6 2.6L16 9"/><rect x="9" y="2" width="6" height="4" rx="2" fill="var(--bg)"/>',
 orbit:'<path d="M8 6C3 8 1.4 10.4 2.2 13.4c1.4 4.9 13.5 5.7 18.2 1.3 3.5-3.2.7-6.8-4.1-8M6 2.5 9 6 5 8"/><circle cx="12" cy="11.5" r="2.1"/>',
 line:'<path d="M3 4h18M3 8h18M4 16h16m-4-4 4 4-4 4"/><circle cx="4" cy="16" r="1.5"/>',
 space:'<path d="M3 18V5l9-2 9 2v13l-9-2-9 2ZM12 3v13m-3 5 3-5 3 5"/>',
 focus:'<path d="M3 8V5a2 2 0 0 1 2-2h3m8 0h3a2 2 0 0 1 2 2v3m0 8v3a2 2 0 0 1-2 2h-3m-8 0H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="12" r="2.15"/>',
 grow:'<path d="M15 4h5v5M9 20H4v-5M20 4l-6 6m-4 4-6 6"/>',
 swap:'<path d="M3 8h17M16 4l4 4-4 4m5 4H4m4-4-4 4 4 4"/>',
 chevron:'<path d="m6 9 6 6 6-6"/>',right:'<path d="M4 12h16m-6-6 6 6-6 6"/>',left:'<path d="M20 12H4m6-6-6 6 6 6"/>',
 close:'<path d="M6 6l12 12M18 6 6 18"/>',tick:'<path d="m4 13 5 5L20 6"/>',
 replay:'<path d="M3 4v6h6M3 10a9 9 0 1 1 2.1 8"/>',plus:'<path d="M5 12h14M12 5v14"/>',
 layers:'<path d="m3 8 9-5 9 5-9 5-9-5Zm0 4 9 5 9-5m-18 4 9 5 9-5"/>',
 save:'<path d="M12 3v13m-5-5 5 5 5-5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>'
}
function icon(k){return '<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+glyphs[k]+'</svg>'}
$$('[data-i]').forEach(n=>n.innerHTML=icon(n.dataset.i))
let ri=0,at=0,version=0,lines=true,toastId,frameToken,cleanup=()=>{}
const route=()=>lesson.routes[ri],current=()=>route().steps[at]
const slot=()=>route().skins[version]
function keyAt(i){
 const k=slot()
 return k==='near'||k==='join' ? (i===0?(k==='near'?'arch2':'seat2'):k+(i-1)):k+i
}
function toast(txt){
 $('#toast').textContent=txt;$('#toast').style.opacity=1;clearTimeout(toastId);toastId=setTimeout(()=>$('#toast').style.opacity=0,2000)
}
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)')
function draw(t){
 const b=poses[keyAt(at)],a=poses[keyAt(Math.max(0,at-1))]
 for(let canv of [$('#mini'),$('#big')].filter(Boolean))paintMap(canv,a,b,current()[0],route().key,t)
}
function play(){
 cancelAnimationFrame(frameToken)
 if(!at||reduced.matches){draw(1);return}
 let t0=null
 function animate(t){
    if(t0===null)t0=t
    let p=Math.min(1,(t-t0)/1440)
    draw(.5-.5*Math.cos(Math.PI*p))
    if(p<1)frameToken=requestAnimationFrame(animate)
 }
 frameToken=requestAnimationFrame(animate)
}
new ResizeObserver(()=>draw(1)).observe($('#mini'))
window.addEventListener('resize',()=>{draw(1);updatePins()})
function overlay(){
 const k=current()[3]
 $('.frame').classList.toggle('boxed',k==='corners'&&lines)
 const marks={
   corners:'M18 48V24Q18 18 24 18H48 M352 18H376Q382 18 382 24V48 M382 390V414Q382 420 376 420H352 M48 420H24Q18 420 18 414V390',
   arc:'M269 390Q328 394 369 362M356 360L369 362L366 376',
   lift:'M361 277V169M351 180L361 169L371 180',
   edge:'M24 125V312 M24 125H35M24 312H35',
   pair:'M40 95H27V130 M27 298V333H40',
   vertical:'M68 151V286 M60 151H76M60 286H76',
   walk:'',clear:''
 }
 if(at===route().steps.length-1&&route().key==='along')marks.edge='M376 125V312 M376 125H365M376 312H365'
 $('#guide').innerHTML=lines&&marks[k]?'<path d="'+marks[k]+'"/>':''
 $('#lines').hidden=k==='clear';$('#lines').setAttribute('aria-pressed',String(lines))
}
function photo(){
 const i=at,n=keyAt(i)
 $('#preview').src=shots[n];$('#preview').alt=route().title+'的三维示意，第 '+(i+1)+' 步，'+route().steps[i][1]
 $('#peek').hidden=!at;$('#peek').removeAttribute('aria-pressed');$('#peek').setAttribute('aria-haspopup','dialog')
 $('#peek').innerHTML=icon('layers')+'对照上张'
 $('#switch').hidden=route().skins.length===1
 overlay()
}
function optionalAt(){return [4,0,0,3][ri]}
function appearance(){
 const r=route()
 $('#routeTitle').textContent=r.title;$('#routeIcon').innerHTML=icon(r.icon)
 const count=optionalAt(),opt=count>0&&at>=count,first=opt?count:0,last=opt||!count?r.steps.length:count
 $('#step').textContent=(opt?'加看 ':'')+(at-first+1)+' / '+(last-first)
 $('#ticks').innerHTML=r.steps.slice(first,last).map((_,i)=>'<b class="'+(i+first<at?'lit':i+first===at?'active':'')+'"></b>').join('')
 $('#heading').textContent=current()[1];$('#copy').textContent=current()[2]
 $('#next').innerHTML=(at===last-1?'看现场清单':'下一步')+icon('right')
 $('#back').disabled=!at
 photo();play()
}
const dialog=$('#sheet'),contents=$('#contents')
function dispose(){cleanup();cleanup=()=>{};contents.replaceChildren()}
function dismiss(){dialog.close();dispose()}
function openSheet(label,body){
 dispose();$('#sheetTitle').textContent=label;contents.innerHTML=body
 if(!dialog.open)dialog.showModal()
 dialog.scrollTop=0;$('#close').focus({preventScroll:true})
}
$('#close').onclick=dismiss
dialog.oncancel=e=>{e.preventDefault();dismiss()}
dialog.onclick=e=>{
 if(e.target!==dialog)return
 const q=dialog.getBoundingClientRect()
 if(e.clientX<q.left||e.clientX>q.right||e.clientY<q.top||e.clientY>q.bottom)dismiss()
}
function change(i){
 dismiss()
 if(ri!==i){ri=i;at=0;version=0}
 appearance()
}
function showRoutes(){
 openSheet('现场能怎么拍？',lesson.routes.map((r,i)=>'<button class="row '+(ri===i?'is-current':'')+'" data-r="'+i+'"><span class="plaque">'+icon(r.icon)+'</span><div>'+r.title+'<small>'+r.when+'</small></div>'+icon(ri===i?'tick':'right')+'</button>').join(''))
 $$('[data-r]').forEach(n=>n.onclick=()=>change(+n.dataset.r))
}
$('#route').onclick=showRoutes
$('#switch').onclick=()=>{version=(version+1)%route().skins.length;appearance()}
$('#lines').onclick=()=>{lines=!lines;overlay();toast(lines?'辅助线已打开':'辅助线已隐藏')}
function showExamplePair(){
 const a=keyAt(at-1),b=keyAt(at)
 const extra={arch4:'midArch',seat4:'midSeat',near1:'midNear',join1:'midJoin'}[b]
 const figure=(file,s,style='')=>'<figure class="'+style+'"><img alt="'+s+'" src="'+shots[file]+'"><figcaption>'+s+'</figcaption></figure>'
 openSheet('两张里都能看到哪里？','<p class="caption">试着找同一块边缘或花纹。只看背景容易认错。</p><div class="beforeafter">'+figure(a,'上一张')+figure(b,'这一张')+'</div>'+(extra?'<button id="midpoint">'+icon('plus')+'看中间怎么补</button>':'')+'<p class="note" id="compareHint">找不到就少挪一点，在两个位置之间再拍一张。</p><div class="sheetbuttons"><button class="primary" id="looked">回到练习</button></div>')
 if(extra)$('#midpoint').onclick=()=>{
    $('.beforeafter').classList.add('more');$('.beforeafter').children[0].insertAdjacentHTML('afterend',figure(extra,'中间补拍','mid'));$('#midpoint').hidden=true
    $('#compareHint').textContent=ri===0?'先抬高一点，拍到同一面，再继续向上。':'先靠近一半，留住周围的位置，再往前拍。'
    $('#looked').focus({preventScroll:true})
 }
 $('#looked').onclick=dismiss
}
$('#peek').onclick=showExamplePair
$('#next').onclick=()=>{if(at===optionalAt()-1||at===route().steps.length-1)checklist(true);else{at++;appearance()}}
$('#back').onclick=()=>{if(at){at--;appearance()}}
$('#map').onclick=()=>{
 const tool=at&&!reduced.matches?'<button class="return" id="replay" aria-label="重播">'+icon('replay')+'</button>':''
 const say=at?'浅色是起点，实色是下一步。':'手机对准橙点。拍之前先看四周是否方便移动。'
 openSheet('手机走位','<h3>'+current()[1]+'</h3><p class="tip">'+current()[2]+'</p><canvas id="big" role="img" aria-label="'+current()[1]+'"></canvas><p class="note">'+say+' 手机按示意放大，实际距离随现场调整。</p><div class="sheetbuttons">'+tool+'<button id="done" class="primary">返回取景</button></div>')
 $('#done').onclick=dismiss;if($('#replay'))$('#replay').onclick=play;play()
}
function showHelp(){
 openSheet('遇到了什么？','<div class="helpgrid">'+lesson.issues.map((q,i)=>'<button class="row" data-issue="'+i+'">'+q[0]+icon('right')+'</button>').join('')+'</div>')
 $$('[data-issue]').forEach(n=>n.onclick=()=>remedy(+n.dataset.issue))
}
function remedy(i){
 const [q,h,s,link]=lesson.issues[i],ix=lesson.routes.findIndex(r=>r.key===link)
 const text=ix<0?(link==='list'?'记在清单里':'对照照片'):(ix===ri?'继续练习':'换成「'+lesson.routes[ix].title+'」')
 openSheet(q,'<h3>'+h+'</h3><p class="tip">'+s+'</p><div class="sheetbuttons"><button id="toHelp" class="return" aria-label="其他情况">'+icon('left')+'</button><button class="primary" id="resolve">'+text+'</button></div>')
 $('#toHelp').onclick=showHelp
 $('#resolve').onclick=()=>{if(ix>=0)change(ix);else if(link==='list')checklist();else openPair()}
}
$('#help').onclick=showHelp
const records=lesson.routes.map(r=>({done:r.check.map(()=>false),note:''}))
function checklist(last=false){
 const r=route(),d=records[ri]
 const extra=optionalAt()>0&&at<optionalAt()?'<button id="topChoice">'+(ri===0?'上面没看清？看高处怎么拍':'想看清起伏？看斜侧怎么拍')+icon('right')+'</button>':''
 openSheet(r.title+' · 现场清单','<p class="caption">'+(last?r.close:'按现场需要勾选，拍不到的可以跳过。')+'</p>'+extra+r.check.map((s,i)=>'<label class="entry"><input type="checkbox" data-step="'+i+'" '+(d.done[i]?'checked':'')+'><span>'+s+'</span></label>').join('')+
 '<textarea rows="2" id="memo" aria-label="现场备注" placeholder="没拍到哪里？可选填"></textarea><p class="note">勾选只作提醒，刷新后清空。下载的文字清单不含照片。</p><div class="sheetbuttons"><button id="restart">'+(last?'从头看':'回到练习')+'</button><button class="primary" id="download">'+icon('save')+'保存清单</button></div>')
 if($('#topChoice'))$('#topChoice').onclick=()=>{dismiss();at=optionalAt();appearance()}
 $('#memo').value=d.note;$('#memo').oninput=e=>{d.note=e.target.value}
 $$('[data-step]').forEach(b=>b.onchange=()=>d.done[+b.dataset.step]=b.checked)
 $('#restart').onclick=()=>{dismiss();if(last){at=0;appearance()}}
 $('#download').onclick=()=>{
   const data=[r.title+' · 拍摄提醒',r.close,'',...r.check.map((s,i)=>(d.done[i]?'[已勾选] ':'[ ] ')+s),'','备注',d.note||'未填写','','手工清单，不包含照片或模型验收结果。'].join('\r\n')
   let u=URL.createObjectURL(new Blob(['\ufeff'+data],{type:'text/plain;charset=utf-8'})),a=document.createElement('a')
   a.href=u;a.download=r.title+'-现场清单.txt';contents.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),6000)
 }
}
$('#list').onclick=()=>checklist(false)
let photos=[]
function updatePins(){
 for(let f of photos){
  if(!f.xy)continue
  const b=f.img.getBoundingClientRect(),p=f.holder.getBoundingClientRect()
  f.pin.style.left=b.x-p.x+f.xy[0]*b.width+'px';f.pin.style.top=b.y-p.y+f.xy[1]*b.height+'px'
  f.pin.hidden=false
 }
}
function openPair(){
 openSheet('这两张能接上吗？','<p class="caption">选相邻的两张照片。在两张里各点一下同一个好认的地方，尽量选要拍的东西或固定边角。</p><div class="pair"></div><input type="file" id="twoFiles" accept="image/*" multiple hidden><div class="pairCtrl"><button id="openFiles">'+icon('photos')+'一次选两张</button><small>只在本机查看</small></div><p id="pairMsg" role="status"></p><p class="note">手动比对。关闭即释放照片，不保存标记，不判断建模质量。</p><div class="sheetbuttons"><button id="pairHelp">找不到同一处</button><button class="primary" id="pairDone">返回练习</button></div>')
 $('#pairHelp').onclick=()=>remedy(4);$('#pairDone').onclick=dismiss
 const status=s=>{if($('#pairMsg'))$('#pairMsg').textContent=s}
 function suggest(){
   if(photos.some(k=>!k.ready)){status('');return}
   if(photos.some(k=>!k.xy)){status('试着找同一处。单看背景相同，还不能说明主体接得上。');return}
   status('再看看共同位置的周围。两边都有一片能认出的细节吗？有疑问就在中间补拍一张。')
 }
 const ro=new ResizeObserver(updatePins)
 function set(i,file){
    let f=photos[i];if(!file||!f)return
    if(f.url)URL.revokeObjectURL(f.url)
    f.ready=false;f.xy=null;f.pin.hidden=true;f.img.hidden=true;f.url=URL.createObjectURL(file)
    f.img.onload=()=>{
        f.ready=true;f.img.hidden=false;f.pick.hidden=true;f.retry.hidden=false;suggest()
    }
    f.img.onerror=()=>{
        f.pick.hidden=false;f.retry.hidden=true;f.ready=false
        status('这张无法在此浏览器打开。换一张可预览的照片试试。')
    }
    f.img.src=f.url
 }
 for(let i of [0,1]){
    const art=document.createElement('article'),name=i?'后一张':'前一张'
    art.innerHTML='<div class="photo-slot"><input type="file" accept="image/*" hidden><button class="put">'+icon('plus')+name+'</button><img hidden alt="'+name+'" tabindex="0" role="button" aria-label="'+name+'，点一个共同位置，用方向键微调"><span class="pin" hidden></span></div><button class="retry" hidden>换'+name+'</button>'
    $('.pair').append(art)
    let [holder,input,pick,img,pin,retry]=['.photo-slot','input','.put','img','.pin','.retry'].map(k=>art.querySelector(k))
    const f={holder,input,pick,img,pin,retry};photos.push(f)
    pick.onclick=retry.onclick=()=>input.click();input.onchange=()=>{set(i,input.files[0]);input.value=''}
    img.onclick=e=>{let r=img.getBoundingClientRect();f.xy=[(e.clientX-r.x)/r.width,(e.clientY-r.y)/r.height];updatePins();suggest()}
    img.onkeydown=e=>{
        const delta={ArrowRight:[.04,0],ArrowLeft:[-.04,0],ArrowDown:[0,.04],ArrowUp:[0,-.04],Enter:[0,0],' ':[0,0]}[e.key]
        if(delta){e.preventDefault();f.xy=plus(f.xy||[.5,.5],delta).map(n=>Math.max(0,Math.min(1,n)));updatePins();suggest()}
    }
    ro.observe(img)
 }
 $('#openFiles').onclick=()=>$('#twoFiles').click()
 $('#twoFiles').onchange=e=>{
    const files=Array.from(e.target.files);e.target.value=''
    if(files.length!==2){status('请一次选两张，或分开点上方两个位置。');return}
    files.forEach((f,i)=>set(i,f))
 }
 cleanup=()=>{ro.disconnect();for(let f of photos){f.img.onload=f.img.onerror=null;f.img.removeAttribute('src');if(f.url)URL.revokeObjectURL(f.url)}photos=[]}
}
$('#compare').onclick=openPair
appearance()

