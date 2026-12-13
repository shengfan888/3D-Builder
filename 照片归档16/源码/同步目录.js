// Optional destination. Only used when this browser exposes a directory picker.
// Retain the explicitly chosen handle for this page, never a cloud token.
const syncFolder=(()=>{
 let root=null
 const reset=()=>{root=null}
 async function uniqueBatch(name){
    for(let i=1;i<1000;i++){
      const path=name+(i>1?'_'+i:'')
      try{await root.getDirectoryHandle(path)}
      catch(e){
        if(e.name==='TypeMismatchError')continue
        if(e.name!=='NotFoundError')throw e
        return root.getDirectoryHandle(path,{create:true})
      }
    }
    throw Error('Too many batches')
 }
 async function write(plan,signal,progress){
    const check=()=>{if(signal.aborted)throw new DOMException('Closed','AbortError')}
    if(!root){
       const picked=await window.showDirectoryPicker({mode:'readwrite'})
       check();root=picked
    }
    const dest=await uniqueBatch(plan.base)
    for(let j=0;j<plan.rows.length;j++){
       check()
       const {source,name}=plan.rows[j]
       try{await dest.getFileHandle(name);throw Error('Already exists')}
       catch(e){if(e.name!=='NotFoundError')throw e}
       check()
       const file=await dest.getFileHandle(name,{create:true})
       const out=await file.createWritable()
       try{
          await out.write(source)
          check()
          await out.close()
       }catch(e){try{await out.abort()}catch{}throw e}
       if((await file.getFile()).size!==source.size)throw Error('Size mismatch')
       progress(j+1,dest.name)
    }
    return dest.name
 }
 return {write,reset,get name(){return root?.name||''}}
})()

