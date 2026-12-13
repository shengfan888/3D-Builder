import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {readFileSync,writeFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const base=path.dirname(fileURLToPath(import.meta.url)), read=f=>readFileSync(path.resolve(base,f),'utf8')
const art=read('../../figure08/交付/打开三维预览.html')
const source=read('../../figure08/viewer.html')
assert.equal(art.split('const encoded=').length,2)
const license=art.split('<!-- ')[1].split(' -->')[0]
const files=art.split('const encoded=')[1].split('\nconst bytes=')[0]
const glb=Buffer.from(JSON.parse(files).model,'base64')
assert.equal(createHash('sha256').update(glb).digest('hex'),'6be93ba7ae22bd180bebe8a2438df11076f25d95d2bc98773cb3503b02b8a2cd')
const engine=source.split('<script type="module">')[1].split(' const cfg={')[0].replace('@@FILES@@',()=>files).replace(' const {OrbitControls}=await import(moduleURL(\'orbit\',{three}))','')
const s=JSON.parse(read('shots.json'))
assert.equal(s.length,22)
const html=read('guide.html').replace('<link rel="stylesheet" href="theme.css">',()=>'<style>'+read('theme.css')+'</style>').replace('@@LICENSE@@',()=>license).replace('@@CONTROL@@',()=>read('control.js').replace('@@SHOTS@@',()=>JSON.stringify(s))).replace('@@RENDER@@',()=>engine+read('frame.js'))
writeFileSync(path.resolve(base,'../补拍机位.html'),html)
console.log('Embedded viewer',html.length,'chars',glb.length,'bytes',license.length,'license')
