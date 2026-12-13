// Keep the original exercise independent. Only the shutter below can append a file.
Object.assign(glyphs,{
 camera17:'<path d="M8 5 9.5 3h5L16 5h3.6A2.4 2.4 0 0 1 22 7.4v10.2a2.4 2.4 0 0 1-2.4 2.4H4.4A2.4 2.4 0 0 1 2 17.6V7.4A2.4 2.4 0 0 1 4.4 5Z"/><circle cx="12" cy="12.5" r="4.3"/>',
 play17:'<circle cx="12" cy="12" r="9.5"/><path d="M10 8.3v7.4l5.6-3.7z"/>',
 folder17:'<path d="M2 7.7V5a2 2 0 0 1 2-2h5l2 2h9a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2Z"/><path d="M2 8h20"/>',
 stack17:'<path d="m3 9 9-5 9 5-9 5-9-5Zm0 4 9 5 9-5M3 17l9 5 9-5"/>'
})
$$('[data-i$="17"]').forEach(n=>n.innerHTML=icon(n.dataset.i))
const roll=cameraRoll,mode=()=>document.body.dataset.mode,availableDir=()=>isSecureContext&&typeof showDirectoryPicker==='function'
const modeSet=m=>{document.body.dataset.mode=m;window.scrollTo(0,0)}
const textAt=(s,t)=>{$(s).textContent=t}
const focus17=s=>$(s)?.focus({preventScroll:true})
const explain=e=>e?.name==='QuotaExceededError'?'本机空间不足，刚才的操作没保存。请先腾出空间。':
 (e?.message&&/^[\u4e00-\u9fff]/.test(e.message)?e.message:'操作没完成，请检查本机存储后再试。')
const textSafe=s=>{let b=document.createElement('bdi');b.textContent=s;return b.outerHTML}
const stage=$('.frame'),lens=$('#lens'),one=$('#one')
let storeReady=false,group=null,folder=null,writing=false,sourceMode='',grab=null,stream=null,epoch=0,lastURL='',isTaking=false
const canLive=()=>!!(isSecureContext&&navigator.mediaDevices?.getUserMedia&&window.ImageCapture?.prototype?.takePhoto)
const enable=(on)=>{for(const id of ['#start','#try','#resume','#stopPaused','#place','#library'])$(id).disabled=!on||!storeReady}
const destTxt=dir=>dir?'结束后自动存入「'+dir.name+'」':'仅存本机'
function homeText(){
 textAt('#placeLabel',folder?destTxt(folder):availableDir()?'仅存本机 · 可选同步文件夹':'仅存本机 · 可整组导出')
 const name=$('#groupName').value
 const clean=batchFiles.plan([],name,new Date()).prefix
 $('#filename').hidden=!name.trim()||!!clean&&name.trim()===clean
 textAt('#filename',clean?'文件名前缀　'+clean:'组名将使用开始时间')
}
$('#groupName').oninput=homeText
$('#groupName').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)e.target.blur()}
const routeOriginal=$('#route').onclick
const hideBadge=()=>{$('#badge').hidden=true}
function overview(){
 modeSet('prepare');at=group?.step||0;appearance()
 hideBadge()
 $('#config').hidden=!!group;$('#paused').hidden=!group
 $('#route').disabled=!!group
 if(group){textAt('#pName',group.title);textAt('#pCount','已存 '+group.count+' 张')}
 else $('#route').disabled=false
 homeText();if(storeReady)textAt('#problem','');enable(true)
}
function learn(){
 modeSet('learn')
 $('#route').disabled=false
 at=0;appearance();focus17('#next')
}
$('#learn').onclick=learn
$('#exitLearn').onclick=()=>{if(group){ri=group.routeIndex;version=group.skin}overview()}
function placeDialog(){
 const can=availableDir()
 openSheet('结束后存到哪里？','<p class="caption">拍一张，本机先存一张。'+(can?'选择网盘同步文件夹后，每组结束时自动复制。':'这里无法直接写入文件夹。结束后可整组分享或下载。')+'</p>'+
  '<button class="row" id="local">'+icon('photos')+'<div>仅存本机<small>浏览器中保留，清除网站数据会丢失</small></div>'+icon(!folder?'tick':'right')+'</button>'+
  (can?'<button class="row" id="setDir">'+icon('folder17')+'<div>选择同步文件夹<small>'+(folder?'正在使用 '+textSafe(folder.name):'选一次，之后的实拍组沿用')+'</small></div>'+icon('right')+'</button>':'')+
  '<p class="note" id="destMsg" role="status">示例试拍只存本机。网盘同步由对应客户端完成。</p>')
 const save=async dir=>{
   await roll.choose(dir);folder=dir;homeText()
   if($('#destMsg'))dismiss()
 }
 $('#local').onclick=()=>save(null).catch(e=>toast(explain(e)))
 if(can)$('#setDir').onclick=async()=>{
   try{const dir=await showDirectoryPicker({mode:'readwrite',id:'frames17'});await save(dir)}
   catch(e){if($('#destMsg'))textAt('#destMsg',e.name==='AbortError'?'位置没有改变。':'无法记住这个目录，请换一个可写的位置。')}
 }
}
$('#place').onclick=placeDialog
function clearCamera(){
 epoch++;grab=null
 if(stream)stream.getTracks().forEach(t=>t.stop())
 stream=null;lens.srcObject=null;lens.hidden=true
 $('#system').hidden=true;hideBadge();delete stage.dataset.camera
 for(const k of ['top','width','height','left'])$('#guide').style.removeProperty(k)
 $('#guide').removeAttribute('preserveAspectRatio')
}
function fitGuide(){
 if(lens.hidden||!lens.videoWidth||mode()!=='shoot')return
 const w=lens.clientWidth,h=lens.clientHeight,s=Math.min(w/lens.videoWidth,h/lens.videoHeight)
 const a=lens.videoWidth*s,b=lens.videoHeight*s
 Object.assign($('#guide').style,{top:(h-b)/2+'px',left:(w-a)/2+'px',width:a+'px',height:b+'px'})
 $('#guide').setAttribute('preserveAspectRatio','none')
}
new ResizeObserver(fitGuide).observe(lens);lens.onresize=fitGuide
function cameraHint(msg,title='使用系统相机'){
 clearCamera();sourceMode='system'
 stage.dataset.camera='system';$('#system').hidden=false
 textAt('#cameraNotice strong',title);textAt('#why',msg)
 ready()
}
function ready(){
 if(mode()!=='shoot')return
 const locked=writing||isTaking
 for(const k of ['#end','#pause','#route','#guideMap','#trouble','#last','#lines'])$(k).disabled=locked
 $('#last').disabled=locked||!group?.count
 $('#snap').disabled=locked||sourceMode==='loading'||mode()!=='shoot'
 $('#snap').setAttribute('aria-busy',String(locked))
}
async function startLens(){
 clearCamera()
 if(!group||mode()!=='shoot')return
 if(group.demo){sourceMode='demo';$('#badge').hidden=false;stage.dataset.camera='demo';ready();return}
 if(!canLive()){cameraHint('点快门调用设备拍照。部分浏览器会打开文件选择器。');return}
 sourceMode='loading';ready()
 const token=epoch
 stage.dataset.camera='system';$('#system').hidden=false
 textAt('#cameraNotice strong','正在打开相机');textAt('#why','允许后可以直接取景。')
 try{
   const s=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'}}})
   if(token!==epoch){s.getTracks().forEach(t=>t.stop());return}
   stream=s;const track=s.getVideoTracks()[0]
   grab=new ImageCapture(track)
   lens.srcObject=s;lens.hidden=false
   await lens.play()
   if(token!==epoch)return
   $('#system').hidden=true;stage.dataset.camera='live';sourceMode='live';fitGuide();ready()
   track.onended=()=>{if(token===epoch)cameraHint('相机预览已停止。点快门改用系统拍照。')}
 }catch(e){if(token===epoch)cameraHint('无法开启实时预览。点快门可调用系统相机或选择单张照片。','预览未开启')}
}
function dropLast(){if(lastURL)URL.revokeObjectURL(lastURL);lastURL='';$('#last').innerHTML=icon('photos')}
async function showLast(){
 dropLast()
 if(!group?.count)return
 const g=group,file=await roll.readFile(g,g.count)
 if(group!==g||mode()!=='shoot'||!file)return
 const img=new Image()
 lastURL=URL.createObjectURL(file.source)
 img.alt='上一张';img.onload=()=>{if(lastURL===img.src)$('#last').replaceChildren(img)}
 img.src=lastURL
}
// Progress only changes a suggestion. No positional inference, compulsory shot count or auto-finish.
function advise(){
 ri=group.routeIndex;version=group.skin;at=group.step
 appearance()
 textAt('#groupTitle',group.title)
 textAt('#count','已存 '+group.count+' 张')
 if(ri===0&&at===3){
   textAt('#heading','沿着同一方向继续绕')
   textAt('#copy','每次都带上刚才的一部分。想看上面，可以换到高处。')
 }else if(ri===1&&at===4){
   textAt('#heading','接着平移，拍到另一端')
   textAt('#copy','每张都带上前一段。遇到重复花纹，留个好认的边角。')
 }else if(ri===2&&at>=2){
   textAt('#heading','换个位置，站稳再拍')
   textAt('#copy','保留刚才的一部分。走到转角时，把两边一起拍进来。')
 }else if(ri===3&&at===2){
   textAt('#heading','停稳，拍清这处细节')
   textAt('#copy','模糊就稍微退一点。想看起伏，可以从斜侧再拍。')
 }
 $('#guideMap').innerHTML=icon(route().icon)+'看走位'
 $('#end').textContent=group.count?'结束':'取消'
 textAt('#destination',group.demo?'示例试拍 · 只存本机':destTxt(group.dir))
 $('#snap').setAttribute('aria-label',group.demo?'试拍一张':'拍一张')
 fitGuide();ready()
}
function showShoot(){
 modeSet('shoot');sourceMode='loading'
 $('#route').disabled=false
 advise();showLast().catch(()=>{});startLens()
}
async function begin(demo){
 if(group||writing)return
 writing=true;enable(false);textAt('#problem','')
 try{
   group=await roll.begin($('#groupName').value,ri,version,demo,folder)
   $('#groupName').value=''
   for(const d of records){d.done.fill(false);d.note=''}
   showShoot()
 }catch(e){textAt('#problem',explain(e));enable(true)}
 finally{writing=false;ready()}
}
$('#start').onclick=()=>begin(false);$('#try').onclick=()=>begin(true)
$('#resume').onclick=()=>{if(group)showShoot()}
function pause(){
 if(writing||isTaking)return
 clearCamera();dropLast();sourceMode='';one.value='';overview()
}
$('#pause').onclick=pause
// Hide the lens in background, never treat a lifecycle change as "finish".
document.addEventListener('visibilitychange',()=>{
 if(mode()!=='shoot'||group?.demo)return
 if(document.hidden&&(sourceMode==='live'||sourceMode==='loading')){
   clearCamera();sourceMode='asleep';ready()
 }else if(!document.hidden&&sourceMode==='asleep'){
   cameraHint('点快门重新打开预览，照片仍在同一组。','已暂停')
   sourceMode='wake'
 }
})
window.addEventListener('pagehide',()=>{clearCamera();dropLast()})
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
function sampleBlob(){
 const b=atob(shots[keyAt(at)].split(',')[1])
 return new Blob([Uint8Array.from(b,v=>v.charCodeAt(0))],{type:'image/jpeg'})
}
async function shoot(input){
 if(writing||isTaking||!group||mode()!=='shoot')return
 if(sourceMode==='wake'){startLens();return}
 if(sourceMode==='system'&&!input){one.click();return}
 if(!['demo','live','system'].includes(sourceMode))return
 const using=sourceMode
 isTaking=true;ready()
 try{
   let photo
   try{photo=input||(using==='demo'?sampleBlob():await grab.takePhoto())}
   catch(e){if(mode()==='shoot')cameraHint('本次没有拍成，编号未变。点快门改用系统相机。','请重新拍这一张');return}
   const next=Math.min(at+1,[at>=4?5:3,4,5,at>=3?3:2][ri])
   group=await roll.append(group,photo,next)
   advise();showLast().catch(()=>{})
 }catch(e){
   const msg=explain(e)
   openSheet('这一张没存下','<p class="tip">'+textSafe(msg)+'</p><p class="note">已存 '+group.count+' 张，编号没有前进。</p><div class="sheetbuttons"><button class="primary" id="ack">知道了</button></div>')
   $('#ack').onclick=dismiss
 }finally{isTaking=false;ready()}
}
$('#snap').onclick=()=>shoot()
one.onchange=()=>{const f=one.files[0];one.value='';if(f&&sourceMode==='system')shoot(f)}
async function guideChange(i,step=0){
 if(!group||writing||isTaking)return
 dismiss();writing=true;ready()
 try{group=await roll.routeChoice(group,i,lesson.routes[i].skins.length>1?version:0,step);advise()}
 catch(e){toast(explain(e))}
 finally{writing=false;ready()}
}
$('#route').onclick=()=>{
 if(mode()!=='shoot'){routeOriginal();return}
 routeOriginal()
 for(const b of $$('[data-r]'))b.onclick=()=>+b.dataset.r===ri?dismiss():guideChange(+b.dataset.r)
 const detail=ri===0||ri===3
 if(detail){
   const alt=ri===0?4:3,on=at>=alt
   contents.insertAdjacentHTML('beforeend','<button class="row" id="alternate">'+icon('plus')+(on?'回到起点提示':ri===0?'补拍高处':'从斜侧补拍')+'</button>')
   $('#alternate').onclick=()=>guideChange(ri,on?0:alt)
 }
 contents.insertAdjacentHTML('beforeend','<p class="note">切换拍法会继续用这一组的编号。</p>')
}
$('#guideMap').onclick=()=>$('#map').click()
function problems(){
 showHelp()
 for(const b of $$('[data-issue]')){
   const i=+b.dataset.issue,link=lesson.issues[i][3],ix=lesson.routes.findIndex(r=>r.key===link)
   b.onclick=()=>{
     remedy(i);$('#toHelp').onclick=problems
     const btn=$('#resolve')
     if(ix>=0&&ix!==ri)btn.onclick=()=>guideChange(ix)
     else if(link==='compare'&&group.count){btn.textContent='看刚拍的照片';btn.onclick=()=>{dismiss();$('#last').click()}}
     else{btn.textContent='继续拍摄';btn.onclick=dismiss}
   }
 }
}
$('#trouble').onclick=problems
$('#last').onclick=async()=>{
 const g=group
 if(!g?.count)return
 const indices=g.count===1?[1]:[g.count-1,g.count],urls=[]
 openSheet(g.count===1?'刚拍的照片':'两张都拍到了哪里？','<div id="recent" class="beforeafter"></div><p class="note">照片已自动归组。'+(g.count>1?'找不到同一处时，在中间补拍一张。':'')+'</p><div class="sheetbuttons"><button class="primary" id="backToLens">继续拍摄</button></div>')
 const box=$('#recent')
 $('#backToLens').onclick=dismiss
 cleanup=()=>urls.forEach(u=>URL.revokeObjectURL(u))
 for(const n of indices){
   const row=await roll.readFile(g,n)
   if(!box.isConnected)return
   const u=URL.createObjectURL(row.source);urls.push(u)
   const fig=document.createElement('figure'),img=new Image()
   img.src=u;img.alt='第 '+n+' 张';img.onerror=()=>{img.alt='当前格式暂不支持预览'}
   fig.append(img);box.appendChild(fig)
 }
 if(box.isConnected)box.insertAdjacentHTML('afterend','<p class="fileLine">'+textSafe(g.last)+'</p>')
}

