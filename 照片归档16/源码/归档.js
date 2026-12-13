// The exercise, its sample photos and "照片对照" are not sources for this action.
function archiveSheet(pickImmediately=false){
  openSheet('照片归档',
    '<input id="batchInput" type="file" aria-label="要归档的照片" multiple accept="image/*,.heic,.heif,.dng,.tiff,.avif,.cr2,.cr3,.arw,.raf,.nef,.orf,.rw2" hidden>'+
    '<div id="batchZone"><div id="batchEmpty"><p>选一组照片，自动按顺序命名。</p><button id="batchPick" class="primary">'+icon('photos')+'选择照片</button><div class="note">可多选，相册里的照片保持原样。</div></div>'+
    '<div id="batchSelected" hidden><div class="bt-row"><div id="btThumb" aria-hidden="true"></div><div class="bt-count"><strong id="btTotal"></strong><small id="btSize"></small></div><button id="batchReplace">重新选择</button></div>'+
    '<label class="bt-name" for="batchName">这组叫什么？<small>选填</small></label><input id="batchName" type="text" maxlength="28" placeholder="留空就用日期和时间" enterkeyhint="done" autocomplete="off" spellcheck="false">'+
    '<div class="bt-example"><span id="btCaption">文件名预览</span><bdi id="btFirst"></bdi><bdi id="btLast"></bdi></div>'+
    '<div class="bt-place"><p id="btHint" class="caption"></p><button id="btChange" hidden>换位置</button></div><p id="btState" role="status"></p>'+
    '<button id="batchSend" class="primary"></button><button id="batchZip">改用 ZIP 下载</button></div></div>')
  const $b=k=>contents.querySelector('#'+k)
  const picker=$b('batchInput'),input=$b('batchName'),send=$b('batchSend'),other=$b('batchZip'),status=$b('btState'),pick=$b('batchReplace')
  const ctl=new AbortController(),signal=ctl.signal
  let files=[],when,plan,busy=false,saved=false,canShare=false,thumbURL=null,activeError='',failedShare=false
  let folder=window.isSecureContext&&typeof window.showDirectoryPicker==='function'
  const changeFolder=$b('btChange')
  changeFolder.onclick=()=>{if(!busy){syncFolder.reset();refresh()}}
  function dropPreview(){
    if(thumbURL)URL.revokeObjectURL(thumbURL)
    thumbURL=null
  }
  cleanup=()=>{ctl.abort();dropPreview();files=[];plan=null;picker.value=''}
  function choose(){
    if(!busy)picker.click()
  }
  $b('batchPick').onclick=pick.onclick=choose
  const displaySize=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KB':(n/1048576).toFixed(1)+' MB'
  function displayThumb(f){
    dropPreview()
    const t=$b('btThumb')
    t.innerHTML=icon('photos')
    if(!f||!(/\.(jpe?g|png|webp|avif)$/i.test(f.name))||f.size>16*1024*1024)return
    const u=thumbURL=URL.createObjectURL(f)
    const im=new Image();im.alt='';im.decoding='async'
    im.onload=()=>{if(thumbURL===u&&!signal.aborted)t.replaceChildren(im)}
    im.src=u
  }
  function refresh(){
    saved=false;pick.hidden=false
    plan=batchFiles.plan(files,input.value,when)
    const n=plan.rows.length
    status.textContent=activeError
    const bad=!!activeError
    $b('btTotal').textContent='已选 '+n+' 个文件'
    $b('btSize').textContent=displaySize(plan.bytes)
    $b('btCaption').textContent=input.value.trim()&&!plan.prefix?'名称已改用归档时间':'文件名预览'
    $b('btFirst').textContent=plan.rows[0].name
    $b('btLast').textContent=(n>2?'⋯  ':'')+plan.rows[n-1].name
    $b('btLast').hidden=n<2
    canShare=false
    if(!folder&&!bad&&!failedShare&&typeof navigator.share==='function'&&typeof navigator.canShare==='function'){
      try{canShare=navigator.canShare({files:batchFiles.copies(plan)})}catch{}
    }
    const chosen=folder&&syncFolder.name
    $b('btHint').textContent=bad?'':folder?(chosen?'存入「'+chosen+'」，每组单独建文件夹。':'选一个网盘同步目录。下次在本页归档会沿用它。'):canShare?'在系统菜单中选择网盘或“存储到文件”。':'保存到网盘同步目录，或把下载的 ZIP 交给网盘上传。'
    send.textContent=folder?(chosen?'存到这个文件夹':'选择同步文件夹'):canShare?'选择网盘或文件夹':'下载整组 ZIP'
    changeFolder.hidden=!chosen||bad
    other.hidden=bad||!(folder||canShare)
    send.disabled=bad
  }
  picker.onchange=()=>{
    const selected=Array.from(picker.files);picker.value=''
    if(!selected.length||signal.aborted||busy)return
    files=selected;when=new Date();input.value='';failedShare=false
    const acceptable=/\.(?:jpe?g|jpe|png|gif|tiff?|webp|heic|heif|dng|avif|cr[23]|arw|raf|nef|orf|rw2|bmp|jxl|hif)$/i
    const invalid=files.find(f=>!acceptable.test(f.name)&&!(!f.name.includes('.')&&/^image\/(jpeg|png|webp|heic|heif|avif|tiff|x-adobe-dng)$/i.test(f.type)))
    activeError=files.some(f=>!f.size)?'有空文件，请重新选择，暂未提交。':invalid?'包含暂不支持的文件，请重新选择照片。':''
    $b('batchEmpty').hidden=true;$b('batchSelected').hidden=false
    displayThumb(activeError?null:files[0]);refresh()
  }
  input.oninput=()=>{if(!busy)refresh()}
  input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)input.blur()}
  function lock(k){busy=k;input.disabled=k;send.disabled=k;other.disabled=k;pick.disabled=k;changeFolder.disabled=k}
  async function toFolder(){
    if(busy||!plan||activeError||signal.aborted)return
    lock(true)
    let count=0,sub=''
    status.textContent=syncFolder.name?'正在写入…':'请选择目标文件夹…'
    try{
      const dest=await syncFolder.write(plan,signal,(n,d)=>{
        count=n;sub=d
        if(!signal.aborted)status.textContent='已保存 '+n+' / '+files.length
      })
      if(signal.aborted)return
      refresh()
      status.textContent='已存入「'+dest+'」。云端同步请在网盘确认。'
      saved=true;pick.hidden=true
      send.textContent='归档下一组'
    }catch(e){
      if(signal.aborted)return
      if(e.name==='AbortError'&&!count)status.textContent='未完成保存，仍可重试。'
      else{
         syncFolder.reset()
         folder=false;refresh()
         status.textContent=count?'「'+sub+'」中已保存 '+count+' 个。请检查该目录，也可下载整组 ZIP。':'无法写入此位置，可改用 ZIP。'
      }
    }finally{lock(false)}
  }
  async function handoff(){
    if(busy||!plan||activeError||signal.aborted)return
    lock(true)
    status.textContent='请选择保存位置…'
    try{
      await navigator.share({files:batchFiles.copies(plan)})
      if(signal.aborted)return
      status.textContent='已交给系统。请在目标网盘查看同步结果。'
      send.textContent='再次选择位置'
    }catch(error){
      if(signal.aborted)return
      if(error.name==='AbortError')status.textContent='未确认保存，可直接重试。'
      else{
        failedShare=true;refresh()
        status.textContent='系统无法分享这组文件，可改用 ZIP。'
      }
    }finally{lock(false)}
  }
  async function download(){
    if(busy||!plan||activeError||signal.aborted)return
    lock(true)
    const failed='无法在此处打包，请检查文件是否可读，或分批选择。'
    status.textContent='准备打包…'
    try{
      const blob=await batchFiles.zip(plan,signal,(count,bytes)=>{
        if(!signal.aborted)status.textContent='正在打包 '+count+' / '+files.length+' · '+Math.floor(100*bytes/plan.bytes)+'%'
      })
      if(signal.aborted)return
      const link=document.createElement('a'),url=URL.createObjectURL(blob)
      link.href=url;link.download=plan.base+'.zip'
      contents.appendChild(link);link.click();link.remove()
      setTimeout(()=>URL.revokeObjectURL(url),60000)
      status.textContent='已请求下载。请在下载位置或网盘里确认。'
      if(!canShare&&!folder)send.textContent='重新下载 ZIP'
    }catch(err){
      if(!signal.aborted)status.textContent=err.message.includes('ZIP')?err.message:failed
    }finally{lock(false)}
  }
  send.onclick=()=>saved?choose():folder?toFolder():canShare?handoff():download()
  other.onclick=download
  if(pickImmediately)choose()
}
$('#batchOpen').onclick=()=>archiveSheet(true)
if(location.hash==='#archive')archiveSheet()

