// Only the web copy is batched. The full source retains individual editable parts.
import path from 'node:path'
import {readFileSync as read, writeFileSync as write, mkdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {createRequire} from 'node:module'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
import {NodeIO} from '../web/node_modules/@gltf-transform/core/dist/index.js'
import {ALL_EXTENSIONS} from '../web/node_modules/@gltf-transform/extensions/dist/index.js'
import {transformMesh} from '../web/node_modules/@gltf-transform/functions/dist/index.js'
import {pack} from '../web/node_modules/gltfpack/library.js'
const validator=createRequire(import.meta.url)('../web/node_modules/gltf-validator')
const src=path.dirname(fileURLToPath(import.meta.url))
const dir=path.resolve(src,'..','..','3D-Builder-Runs/jobs/figures-08')
const [name,run]=process.argv.slice(2)
assert(/^[a-z0-9-]+$/.test(name)&&/^[a-z0-9-]+$/.test(run))
const origin=path.join(dir,name), dest=path.join(dir,'review',run)
mkdirSync(dest)
const hash=raw=>createHash('sha256').update(raw).digest('hex')
const sealed=JSON.parse(read(path.join(origin,'seal.json')))
const raw=read(path.join(origin,'sealed','figures.glb'))
assert.equal(hash(raw),sealed.files['figures.glb'])
const parsed=data=>JSON.parse(data.toString('utf8',20,20+data.readUInt32LE(12)))
const parts=['HERO','REGALIA','BLUE','DOME','PLINTH']
const save=(name,obj)=>write(path.join(dest,name),typeof obj=='string'||Buffer.isBuffer(obj)?obj:JSON.stringify(obj,null,2),{flag:'wx'})
async function validate(bytes,file){
    const meta=parsed(bytes)
    assert(!meta.images?.length && !meta.buffers.some(b=>b.uri))
    for(const p of parts)assert.equal(meta.nodes.filter(n=>n.name===p).length,1,p)
    const report=await validator.validateBytes(new Uint8Array(bytes),{maxIssues:2000})
    save(file+'.json',report)
    const out={size:bytes.length,sha256:hash(bytes),triangles:report.info.totalTriangleCount,draws:report.info.drawCallCount,materials:meta.materials.length,errors:report.issues.numErrors,warnings:report.issues.numWarnings,issues:[...new Set(report.issues.messages.map(q=>q.code))]}
    console.log(file,out)
    return out
}
const original=await validate(raw,'validation')
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
const doc=await io.readBinary(new Uint8Array(raw))
const known=new Set()
for(const node of doc.getRoot().listNodes()){
    const mesh=node.getMesh()
    if(!mesh)continue
    assert(!known.has(mesh)&&!node.listChildren().length&&parts.includes(node.getParentNode().getName()))
    known.add(mesh)
    transformMesh(mesh,node.getMatrix())
    node.setTranslation([0,0,0]).setRotation([0,0,0,1]).setScale([1,1,1])
}
const flat=Buffer.from(await io.writeBinary(doc))
const model=parsed(flat)
for(const n of model.nodes)if(!parts.includes(n.name))delete n.name
for(const m of model.meshes)delete m.name
const encoded=Buffer.from(JSON.stringify(model))
const head=Buffer.alloc(20+Math.ceil(encoded.length/4)*4,32)
flat.copy(head,0,0,20)
encoded.copy(head,20);head.writeUInt32LE(head.length-20,12)
const input=Buffer.concat([head,flat.subarray(20+flat.readUInt32LE(12))])
input.writeUInt32LE(input.length,8)
let result
const flags=['-i','in.glb','-o','web.glb','-kn','-km','-cc','-ce','ext','-vp','16','-vn','12','-vc','12','-si','0.67','-se','0.001','-slb']
const log=await pack(flags,{read:name=>{assert.equal(name,'in.glb');return input},write:(name,data)=>{assert.equal(name,'web.glb');result=Buffer.from(data)}})
save('web.glb',result)
const web=await validate(result,'web-validation')
save('pack.json',{source:name,original,web,flags,log})
assert.equal(original.errors,0)
assert.equal(web.errors,0)
