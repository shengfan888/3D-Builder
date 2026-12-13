const sending=new Map()
const labelFor=g=>!g.closed?'拍摄中':g.delivered?'已写入文件夹':sending.has(g.base)?'正在写入':g.dir?'待写入':'已存本机'
function sectionFor(g){
 return '<div class="receipt"><div class="statusMark">'+icon(g.dir&&!g.delivered?'folder17':'tick')+'</div><bdi class="rollTitle">'+textSafe(g.title)+'</bdi><span>'+g.count+' 张</span></div>'+
 '<div class="names"><bdi>'+textSafe(g.first)+'</bdi>'+(g.count>1?'<bdi>'+textSafe(g.last)+'</bdi>':'')+'</div>'
}
async function countPending(){
 const drafts=(await roll.list()).filter(g=>g.closed&&g.dir&&!g.delivered&&!sending.has(g.base))
 $('#pending').hidden=!drafts.length;textAt('#pending',drafts.length+' 组待写入')
}
function receipt(g,err=''){
 const pending=!!g.dir&&!g.delivered,progress=sending.get(g.base)
 const detail=progress?'正在写入 '+progress.n+' / '+g.count+' 张，请先保持页面打开。':
  pending?(err||'尚未写入完成。')+' 本机保留了全部照片。':
  g.delivered?'已核对「'+g.dir.name+'」里的 '+g.count+' 张。云端同步请在网盘查看。':
  g.demo?'试拍只使用示例图，未发送到网盘。':'已保存在这个浏览器里。清除网站数据前请先导出。'
 openSheet(labelFor(g),sectionFor(g)+'<p id="status17" class="note" role="status">'+textSafe(detail)+'</p>'+
 (pending&&!progress?'<button class="primary wide" id="retry17">继续写入</button>':'')+
 '<button class="'+(pending&&!progress?'flat':'primary')+' wide" id="again">'+(group?'返回':'拍下一组')+'</button>'+
 (!progress?'<button class="flat wide" id="export17">整组导出</button>':''))
 $('#again').onclick=()=>{dismiss();if(!group)focus17('#start')}
 const el=$('#status17')
 el.dataset.group=g.base
 if($('#retry17'))$('#retry17').onclick=()=>deliver17(g,true)
 if($('#export17'))$('#export17').onclick=()=>extra(g)
}
const looking=g=>$('#status17')?.dataset.group===g.base
async function deliver17(g,permission=false){
 if(sending.has(g.base))return
 const state={n:0}
 sending.set(g.base,state)
 receipt(g)
 let err=''
 try{
   if(permission&&g.dir.requestPermission&&await g.dir.requestPermission({mode:'readwrite'})!=='granted')throw Error('没有目录写入权限。')
   g=await roll.deliver(g,n=>{
     state.n=n
     if(looking(g))textAt('#status17','正在写入 '+n+' / '+g.count+' 张，请先保持页面打开。')
   })
 }catch(e){
   err=/^[\u4e00-\u9fff]/.test(e.message)?e.message:'文件夹暂时不可写，已核对 '+state.n+' / '+g.count+' 张。'
   g=await roll.latest(g)||g
 }finally{
   sending.delete(g.base)
   if(looking(g))receipt(g,err)
   else if($('#rows17'))library17()
   countPending().catch(()=>{})
 }
}
async function finish(){
 if(!group||writing||isTaking)return
 writing=true;ready();enable(false)
 try{
   const closed=await roll.close(group)
   ri=group.initial??0;version=group.initialSkin??0
   clearCamera();dropLast();group=null
   one.value='';sourceMode=''
   overview()
   if(!closed)return
   if(closed.dir)deliver17(closed)
   else receipt(closed)
 }catch(e){toast(explain(e))}
 finally{writing=false;enable(true);if(mode()==='shoot')ready()}
}
$('#end').onclick=$('#stopPaused').onclick=finish
function extra(g){
 const maySet=availableDir()&&!g.delivered&&!g.demo
 openSheet('整组导出','<p class="caption">'+textSafe(g.title)+' · '+g.count+' 张</p>'+
 (maySet?'<button class="row" id="another">'+icon('folder17')+'<div>选择文件夹<small>只用于这一组</small></div>'+icon('right')+'</button>':'')+
 '<button class="row" id="share17" hidden>'+icon('photos')+'系统分享'+icon('right')+'</button>'+
 '<button class="row" id="zip17" disabled>'+icon('save')+'下载整组 ZIP</button><p id="outInfo" role="status" class="note">正在读取本机文件…</p>'+
 '<button class="flat wide" id="clear17">移除本机副本</button>')
 const out=$('#outInfo'),zip=$('#zip17'),share=$('#share17'),rem=$('#clear17'),dir=$('#another')
 const ctrl=new AbortController()
 cleanup=()=>ctrl.abort()
 const lock=b=>{for(const k of [zip,share,rem,dir])if(k)k.disabled=b}
 if(dir)dir.onclick=async()=>{
   lock(true)
   try{
     const root=await showDirectoryPicker({mode:'readwrite',id:'frames17'})
     if(!out.isConnected)return
     const updated=await roll.point(g,root)
     deliver17(updated)
   }catch(e){if(out.isConnected)out.textContent=e.name==='AbortError'?'位置没有改变。':explain(e)}
   finally{lock(false)}
 }
 rem.onclick=()=>{
   openSheet('移除本机副本？','<p class="tip">'+textSafe(g.title)+' 的 '+g.count+' 张照片将从这个浏览器移除。此操作无法撤销。请先核对已导出的文件。</p><div class="sheetbuttons"><button class="flat" id="keep">保留</button><button class="primary" id="remove17">确认移除</button></div>')
   $('#keep').onclick=()=>receipt(g)
   $('#remove17').onclick=async()=>{
     if(sending.has(g.base))return
     try{await roll.remove(g);await countPending();library17()}catch(e){dismiss();toast(explain(e))}
   }
 }
 roll.plan(g).then(p=>{
   if(!out.isConnected)return
   const files=p.rows.map(r=>r.source)
   try{share.hidden=!(navigator.share&&navigator.canShare?.({files}))}catch{}
   zip.disabled=false;out.textContent='按拍摄顺序导出，不会修改本机照片。'
   share.onclick=async()=>{
     lock(true)
     try{await navigator.share({files});out.textContent='已交给系统。请在接收方查看。'}
     catch(e){out.textContent=e.name==='AbortError'?'已取消，本机照片仍在。':'无法分享，请改用 ZIP。'}
     finally{lock(false)}
   }
   zip.onclick=async()=>{
     lock(true)
     try{
       const blob=await batchFiles.zip(p,ctrl.signal,n=>{out.textContent='正在打包 '+n+' / '+g.count})
       if(ctrl.signal.aborted)return
       const a=document.createElement('a'),url=URL.createObjectURL(blob)
       a.download=g.base+'.zip';a.href=url;contents.append(a);a.click();a.remove()
       setTimeout(()=>URL.revokeObjectURL(url),60000)
       out.textContent='已请求下载。请在下载位置确认。'
     }catch(e){out.textContent='打包未完成，请尝试系统分享或写入文件夹。'}
     finally{lock(false)}
   }
 }).catch(e=>out.textContent=explain(e))
}
async function library17(){
 openSheet('照片组','<div id="rows17"></div><button class="flat wide" id="manual17">'+icon('plus')+'导入已有照片</button>')
 $('#manual17').onclick=()=>archiveSheet(true)
 const host=$('#rows17')
 const rows=await roll.list()
 if(!host.isConnected)return
 if(!rows.length)host.innerHTML='<p class="caption">拍下第一张后，就能在这里找到整组照片。</p>'
 for(const g of rows){
   const date=new Date(g.start)
   const when=(date.getMonth()+1)+' 月 '+date.getDate()+' 日 '+date.toTimeString().slice(0,5)
   const b=document.createElement('button');b.className='row'
   b.innerHTML=icon('stack17')+'<div>'+textSafe(g.title)+'<small>'+when+' · '+g.count+' 张 · '+(g.demo?'试拍 · ':'')+labelFor(g)+'</small></div>'+icon('right')
   b.onclick=async()=>{
     if(!g.closed){dismiss();group=g;showShoot();return}
     const now=await roll.latest(g)
     if(host.isConnected&&now)receipt(now)
   }
   host.append(b)
 }
}
$('#library').onclick=library17
async function boot17(){
 enable(false)
 const practice=location.hash==='#practice'
 if(practice)learn()
 try{
   await roll.open()
   folder=await roll.root()||null
   group=(await roll.list()).find(g=>!g.closed)||null
   if(group&&!practice){ri=group.routeIndex;version=group.skin}
   storeReady=true
   if(!practice)overview()
   else enable(true)
   await countPending()
 }catch(e){
   textAt('#problem','此浏览器不能保存照片，请换用支持本机存储的浏览器。仍可看示范。')
   enable(false)
 }
 if(location.hash==='#archive')archiveSheet()
}
boot17()

