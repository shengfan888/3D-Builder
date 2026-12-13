// Use only synthetic local STEP files and loopback. No upload or network dependency during testing.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { createServer } from 'node:http'
import { createRequire } from 'node:module'
const root = path.dirname(fileURLToPath(import.meta.url))
const require = createRequire(import.meta.url)
const deps = [root, path.resolve(root,'../../web')]
const {chromium} = require(require.resolve('playwright-core',{paths:deps}))
const three = path.join(path.dirname(require.resolve('three',{paths:deps})),'three.core.js')
const out = path.resolve(process.argv[2])
const items = new Map()
for(const f of ['plain.step','xde.step','subnames.step','zones.json']) items.set('/'+f,path.join(out,f))
for(const f of ['occt-import-js.js','occt-import-js.wasm']) items.set('/'+f,path.join(root,'node_modules/occt-import-js/dist',f))
items.set('/three.core.js',three)
for(const file of items.values()) fs.accessSync(file,fs.constants.R_OK)
const server = createServer((req,res)=>{
    if(req.url==='/') {
        res.writeHead(200,{'Content-Type':'text/html'})
        return res.end('<!doctype html><script src="/occt-import-js.js"></script>')
    }
    const file = items.get(req.url)
    if(!file) { res.writeHead(404);return res.end() }
    const mime = file.endsWith('.wasm')?'application/wasm':file.endsWith('.js')?'text/javascript':'application/octet-stream'
    res.writeHead(200,{'Content-Type':mime})
    res.end(fs.readFileSync(file))
})
await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
let browser
try {
    const base = 'http://127.0.0.1:'+server.address().port
    browser = await chromium.launch({executablePath:process.env.CHROME_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
    const page = await browser.newPage()
    await page.route('**/*',route=>route.request().url().startsWith(base+'/')?route.continue():route.abort())
    await page.goto(base+'/')
    const report = await page.evaluate(async()=>{
        const THREE = await import('/three.core.js')
        const occt = await window.occtimportjs()
        const catalog = await (await fetch('/zones.json')).json()
        const rows = [],meshes = []
        for(const src of ['plain','xde','subnames']) {
            const bytes = new Uint8Array(await (await fetch('/'+src+'.step')).arrayBuffer())
            const text = new TextDecoder().decode(bytes)
            const sourceNames = [...text.matchAll(/ADVANCED_FACE\('(zone-[a-z]+)'/g)].map(m=>m[1])
            let fine
            for(const [lod,linear,angle] of [['fine',.03,.35],['coarse',.6,1.25]]) {
                const json = occt.ReadStepFile(bytes,{linearUnit:'millimeter',linearDeflectionType:'absolute_value',linearDeflection:linear,angularDeflection:angle})
                if(!json.success || json.meshes.length!==1) throw new Error('Unexpected STEP result')
                const m = json.meshes[0],f = m.brep_faces
                const n = m.index.array.length/3
                if(f.length!==3 || f[0].first!==0 || f.at(-1).last!==n-1 || f.slice(1).some((x,i)=>x.first!==f[i].last+1)) throw new Error('Missing BRep interval')
                const g = new THREE.BufferGeometry()
                g.setAttribute('position',new THREE.Float32BufferAttribute(m.attributes.position.array,3))
                g.setIndex(m.index.array)
                const mesh = new THREE.Mesh(g,new THREE.MeshBasicMaterial({side:THREE.DoubleSide}))
                const named = f.map(interval=>{
                    const ids = m.index.array.slice(interval.first*3,interval.last*3+3)
                    const heights = ids.map(i=>m.attributes.position.array[3*i+2])
                    const bounds = [Math.min(...heights),Math.max(...heights)]
                    const hits = catalog.zones.filter(z=>bounds.every((v,i)=>Math.abs(v-z.z_bounds_mm[i])<1e-5))
                    if(hits.length!==1) throw new Error('Ambiguous face mapping')
                    return {...interval,matched:hits[0].name}
                })
                if(lod==='fine') fine = named
                meshes.push({src,lod,linear,angle,n,name:m.name,sourceNames,fields:Object.keys(f[0]),intervals:f,root:json.root})
                for(const [role,origin,dir,expected] of [
                    ['top',[2,1,25],[0,0,-1],'100'],['bottom',[2,1,-8],[0,0,1],'001'],['side',[20,1,7.25],[-1,0,0],'010']]) {
                    const ray = new THREE.Raycaster(new THREE.Vector3(...origin),new THREE.Vector3(...dir))
                    const i = ray.intersectObject(mesh,false)[0]?.faceIndex
                    const hit = r=>r.first<=i && i<=r.last
                    const current = named.find(hit),stale = fine.find(hit)
                    if(!current) throw new Error('Ray missed')
                    const code = current.color?.map(x=>Math.round(x)).join('')||'absent'
                    rows.push({src,lod,role,triangles:n,picked:i,part_ok:Number(m.name===catalog.id),
                        step_names:sourceNames.length,web_names:f.filter(x=>x.name).length,
                        color:code==='absent'?code:'rgb'+code,color_ok:Number(code===expected),
                        fixed_id:stale?.matched||'missing',fixed_ok:Number(stale?.matched==='zone-'+role),
                        remapped_id:current.matched,remapped_ok:Number(current.matched==='zone-'+role)})
                }
                mesh.material.dispose()
                g.dispose()
            }
        }
        return {three:THREE.REVISION,meshes,rows}
    })
    report.chrome = browser.version()
    const csv = [Object.keys(report.rows[0]),...report.rows.map(r=>Object.values(r))].map(a=>a.join(',')).join('\n')+'\n'
    fs.writeFileSync(path.join(out,'browser.csv'),csv)
    fs.writeFileSync(path.join(out,'browser.json'),JSON.stringify(report,null,2))
    console.log(report.chrome, report.three,report.rows.length)
} finally {
    if(browser) await browser.close()
    server.close()
}
