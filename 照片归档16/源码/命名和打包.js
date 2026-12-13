// No image decoding, EXIF guessing, tracking, network access or persistent browser storage.
const batchFiles=(()=>{
 const pad=n=>String(n).padStart(2,'0')
 const stamp=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('')+'_'+[pad(d.getHours()),pad(d.getMinutes()),pad(d.getSeconds())].join('')
 const clean=s=>Array.from(s.normalize('NFC').replace(/[\x00-\x1f\x7f<>:"/\\|?*\u202a-\u202e\u2066-\u2069]+/g,' ').replace(/[\s._]+/g,' ').trim()).slice(0,28).join('').trim().replace(/ /g,'_')
 const suffix=f=>{
    const hit=/\.([a-z\d]{1,12})$/i.exec(f.name)
    if(hit)return hit[0]
    const ext={'image/jpeg':'jpg','image/png':'png','image/heic':'heic','image/heif':'heif','image/webp':'webp','image/avif':'avif','image/tiff':'tif','image/x-adobe-dng':'dng'}[f.type]
    return ext?'.'+ext:''
 }
 function plan(files,name,d){
    const prefix=clean(name),base=(prefix?prefix+'_':'')+stamp(d)
    const width=Math.max(3,String(files.length).length)
    let bytes=0
    const rows=files.map((source,i)=>{
       bytes+=source.size
       return {source,name:base+'_'+String(i+1).padStart(width,'0')+suffix(source)}
    })
    return {rows,base,prefix,bytes,date:d}
 }
 function copies(plan){
    return plan.rows.map(({source:f,name:n})=>new File([f],n,{type:f.type,lastModified:f.lastModified}))
 }
 // ZIP store, no JPEG/HEIC or RAW transcoding. Keep file slices and small headers as Blob parts.
 const table=Uint32Array.from({length:256},(_,v)=>{
   for(let j=0;j<8;j++)v=(v&1)?(v>>>1)^0xedb88320:v>>>1
   return v>>>0
 })
 async function crc(file,signal,progress){
    let c=0xffffffff
    for(let i=0;i<file.size;i+=1048576){
       if(signal.aborted)throw new DOMException('Closed','AbortError')
       const u=new Uint8Array(await file.slice(i,i+1048576).arrayBuffer())
       for(let k=0;k<u.length;k++)c=(c>>>8)^table[(c^u[k])&255]
       progress(u.length)
    }
    return (~c)>>>0
 }
 function record(size,fields){
    const buf=new Uint8Array(size),dv=new DataView(buf.buffer)
    for(const [offset,val,len] of fields){
      if(len===4)dv.setUint32(offset,val,true)
      else dv.setUint16(offset,val,true)
    }
    return buf
 }
 async function zip(p,signal,advance){
   if(!p.rows.length)throw Error('请先选择文件。')
   const enc=new TextEncoder()
   const names=p.rows.map(r=>enc.encode(p.base+'/'+r.name))
   const full=22+p.bytes+names.reduce((z,n)=>z+76+2*n.length,0)
   if(p.rows.length>=65535||full>=4294967295)throw Error('这组超出单个 ZIP 的大小限制，请分批选择。')
   const parts=[],directory=[];let start=0,cd=0,done=0
   for(let j=0;j<p.rows.length;j++){
     const f=p.rows[j].source,n=names[j]
     const d=f.lastModified?new Date(f.lastModified):p.date
     const date=(Math.max(0,Math.min(127,d.getFullYear()-1980))<<9)|((1+d.getMonth())<<5)|d.getDate()
     const time=(d.getHours()<<11)|(d.getMinutes()<<5)|(d.getSeconds()>>1)
     const sum=await crc(f,signal,len=>{done+=len;advance(j+1,done)})
     const both=[[4,20],[6,0x800],[10,time],[12,date],[14,sum,4],[18,f.size,4],[22,f.size,4],[26,n.length]]
     parts.push(record(30,[[0,0x04034b50,4],...both]),n,f)
     directory.push(record(46,[[0,0x02014b50,4],[4,20],...both.map(([i,v,size])=>[i+2,v,size]),[42,start,4]]),n)
     start+=30+n.length+f.size
     cd+=46+n.length
   }
   const end=record(22,[[0,0x06054b50,4],[8,names.length],[10,names.length],[12,cd,4],[16,start,4]])
   const out=new Blob([...parts,...directory,end],{type:'application/zip'})
   if(out.size!==full)throw Error('打包未完成，请重新试一次。')
   return out
 }
 return {plan,copies,zip}
})()

