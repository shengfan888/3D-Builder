// This page's own collections only. Never scan a library or infer membership by time.
const cameraRoll=(()=>{
 let db
 const open=()=>new Promise((resolve,reject)=>{
   const req=indexedDB.open('frame-session-v17',1)
   req.onupgradeneeded=()=>{
     for(const name of ['groups','files','prefs'])req.result.createObjectStore(name)
   }
   req.onerror=()=>reject(req.error)
   req.onsuccess=()=>{db=req.result;db.onversionchange=()=>db.close();resolve()}
 })
 // Resolve writes only on commit. Files and group counters share one transaction.
 function tx(names,write,fn){
   return new Promise((resolve,reject)=>{
     const t=db.transaction(names,write?'readwrite':'readonly')
     let value,reason
     const abort=e=>{reason=e;try{t.abort()}catch{reject(e)}}
     t.onabort=()=>reject(reason||t.error||Error('aborted'))
     t.oncomplete=()=>resolve(value)
     const get=(req,f=v=>v)=>{req.onsuccess=()=>{try{value=f(req.result)}catch(e){abort(e)}}}
     try{fn(k=>t.objectStore(k),get)}catch(e){abort(e)}
   })
 }
 const read=(store,key)=>tx([store],false,(s,get)=>get(s(store).get(key)))
 const list=()=>tx(['groups'],false,(s,get)=>get(s('groups').getAll(),all=>all.sort((a,b)=>b.start-a.start)))
 const root=()=>read('prefs','folder')
 const choose=dir=>tx(['prefs'],true,s=>dir?s('prefs').put(dir,'folder'):s('prefs').delete('folder'))
 const readFile=(g,n)=>read('files',[g.base,n])
 const range=g=>IDBKeyRange.bound([g.base,0],[g.base,Number.MAX_SAFE_INTEGER])
 const blank=(demo,name,z)=>batchFiles.plan([],demo?'试拍 '+name:name,z)
 const stale=()=>Error('这组照片已在其他页面更新，请刷新后继续。')
 function begin(name,routeIndex,skin,demo,dir){
   const now=new Date(),p=blank(demo,name,now)
   return tx(['groups'],true,(s,get)=>{
     const groups=s('groups')
     get(groups.getAll(),all=>{
       if(all.some(g=>!g.closed))throw stale()
       let base=p.base
       for(let i=2;all.some(g=>g.base===base);i++)base=p.base+'-'+i
       const g={base,title:batchFiles.plan([],name,now).prefix||now.toTimeString().slice(0,5)+' 拍摄',start:+now,demo,count:0,bytes:0,initial:routeIndex,initialSkin:skin,routeIndex,skin,step:0,closed:false,dir:demo?null:dir,delivered:false,revision:1}
       groups.add(g,base);return g
     })
   })
 }
 function mutate(g,update){
   return tx(['groups','files'],true,(s,get)=>{
     const groups=s('groups')
     get(groups.get(g.base),record=>{
       if(!record||record.start!==g.start||record.revision!==g.revision)throw stale()
       const save=update(record,s('files'))
       if(save===false){
         s('files').delete(range(g));groups.delete(g.base);return null
       }
       record.revision++;groups.put(record,g.base);return record
     })
   })
 }
 const remove=g=>mutate(g,r=>{if(!r.closed&&r.count)throw stale();return false})
 const routeChoice=(g,routeIndex,skin,step)=>mutate(g,r=>{if(r.closed)throw stale();Object.assign(r,{routeIndex,skin,step})})
 const close=g=>mutate(g,r=>{if(r.closed)throw stale();if(!r.count)return false;r.closed=true})
 const point=(g,dir)=>mutate(g,r=>{if(!r.closed||r.delivered)throw stale();r.dir=dir;delete r.path})
 async function append(g,input,step){
   if(!input?.size)throw Error('照片是空的，请再拍一次。')
   const ext=batchFiles.suffix({name:input.name||'',type:input.type})
   if(!/^\.(jpe?g|jpe|heic|heif|png|webp|avif|dng|tiff?|bmp|hif|jxl)$/i.test(ext))throw Error('没有收到可保存的照片，请换个格式。')
   // Detach a picker-backed File before its temporary URL disappears. No canvas.
   const copy=new Blob([await input.arrayBuffer()],{type:input.type})
   if(copy.size!==input.size)throw Error('照片没有读完，请重拍。')
   return mutate(g,(r,files)=>{
     if(r.closed)throw stale()
     const n=r.count+1,name=r.base+'_'+String(n).padStart(3,'0')+ext
     const source=new File([copy],name,{type:copy.type,lastModified:input.lastModified||Date.now()})
     files.add({name,source},[g.base,n])
     r.count=n;r.bytes+=copy.size;r.step=step;r.last=name
     if(n===1)r.first=name
   })
 }
 async function plan(g){
   const rows=await tx(['files'],false,(s,get)=>get(s('files').getAll(range(g))))
   if(rows.length!==g.count||rows.reduce((n,r)=>n+r.source.size,0)!==g.bytes)throw Error('这组的本地文件不完整，请先核对。')
   return {rows,base:g.base,date:new Date(g.start),bytes:g.bytes}
 }
 async function equal(a,b){
   if(!a||!b||a.size!==b.size||!a.size)return false
   for(let i=0;i<a.size;i+=1048576){
     const x=new Uint8Array(await a.slice(i,i+1048576).arrayBuffer())
     const y=new Uint8Array(await b.slice(i,i+1048576).arrayBuffer())
     if(x.length!==y.length||x.some((v,j)=>y[j]!==v))return false
   }
   return true
 }
 async function exists(dir,name,file=false){
   try{return await (file?dir.getFileHandle(name):dir.getDirectoryHandle(name))}
   catch(err){if(err.name==='NotFoundError')return null;throw err}
 }
 // Remember a collision-free subdirectory before writing. Retries compare files byte for byte.
 async function transfer(g,onProgress){
   if(!g.closed||!g.dir||!g.count||g.delivered)throw stale()
   const root=g.dir
   let path=g.path
   if(!path){
     path=g.base
     for(let i=2;await exists(root,path);i++){
       if(i>999)throw Error('同名目录太多，请换一个位置。')
       path=g.base+'-'+i
     }
     g=await mutate(g,r=>{r.path=path})
   }
   const dest=await root.getDirectoryHandle(path,{create:true})
   for(let i=1;i<=g.count;i++){
     const {source,name}=await readFile(g,i)
     if(!source?.size)throw Error('本机照片缺失。')
     let target=await exists(dest,name,true)
     if(!target){
       target=await dest.getFileHandle(name,{create:true})
       const stream=await target.createWritable()
       try{await stream.write(source);await stream.close()}
       catch(e){try{await stream.abort()}catch{}throw e}
     }
     if(!await equal(await target.getFile(),source))throw Error('存在内容不同的同名文件，未覆盖。请换个位置。')
     onProgress(i)
   }
   return mutate(g,r=>{r.delivered=true})
 }
 function deliver(g,progress){
   const run=()=>transfer(g,progress)
   return navigator.locks?navigator.locks.request('roll17-delivery',run):run()
 }
 return {open,list,root,choose,begin,readFile,routeChoice,append,close,remove,point,plan,deliver,
   latest:g=>read('groups',g.base)}
})()

