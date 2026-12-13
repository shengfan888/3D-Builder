import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {createRequire} from 'node:module'
const require=createRequire(import.meta.url)
const test=require('../../web/node_modules/gltf-validator')
const base=fileURLToPath(new URL('../',import.meta.url))
let rows=[]
for(let file of ['原创模型/源文件/arch.glb','原创模型/木椅修订/seat.glb',...['arch','seat-v2'].flatMap(k=>['R','S','M'].map(t=>'验证/明细/'+k+'/'+t+'/mesh/model.glb'))]){
 const r=await test.validateBytes(fs.readFileSync(path.join(base,file)),{maxIssues:4096})
 const q=r.issues
 if(q.truncated)throw Error('truncated')
 rows.push({file,validator:r.validatorVersion,errors:q.numErrors,warnings:q.numWarnings,infos:q.numInfos,examples:q.messages.slice(0,2)})
 console.log(file,q.numErrors,q.numWarnings,q.numInfos,q.messages[0]?.code)
}
fs.writeFileSync(path.join(base,'验证/GLB检查.json'),JSON.stringify(rows,null,2))
if(rows.some(r=>r.errors!==0))throw Error('asset errors')
