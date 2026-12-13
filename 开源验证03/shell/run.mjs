import {createRequire} from 'node:module';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const require=createRequire(new URL('../runtime/package.json',import.meta.url));
const {chromium}=require('playwright-core');
mkdirSync('samples',{recursive:true});
mkdirSync('views',{recursive:true});
const files=new Map();
const add=(path,body,contentType='application/javascript')=>files.set(path,{body,contentType});
add('/','<!doctype html><meta charset="utf-8"><script type="importmap">'+
    '{"imports":{"three":"/three/build/three.module.js"}}</script><canvas></canvas>','text/html');
add('/scene.mjs',readFileSync('scene.mjs'));
for (const path of ['build/three.module.js','build/three.core.js','examples/jsm/exporters/GLTFExporter.js',
    'examples/jsm/loaders/GLTFLoader.js','examples/jsm/utils/SkeletonUtils.js','examples/jsm/utils/BufferGeometryUtils.js']) {
    add('/three/'+path,readFileSync('../runtime/node_modules/three/'+path));
}
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
const out={browser:browser.version(),node:process.version,assets:{},rows:[],errors:[]};
try {
    const page=await browser.newPage({serviceWorkers:'block'});
    page.on('pageerror',e=>out.errors.push(e.message));
    await page.route('**/*',route=>{
        const url=new URL(route.request().url());
        const local=url.origin==='https://localhost'&&files.get(url.pathname);
        if (local) return route.fulfill(local);
        out.errors.push(url.href);
        return route.abort();
    });
    await page.goto('https://localhost/');
    out.platform=await page.evaluate(async()=>{
        window.testApp=await import('/scene.mjs');
        return window.testApp.system();
    });
    for (const [file,mode,alpha] of [['blend','BLEND',255],['mask','MASK',255],['solid','OPAQUE',255],
        ['partial','BLEND',96],['cut','MASK',96]]) {
        const bytes=Buffer.from(await page.evaluate(([m,a])=>window.testApp.generate(m,a),[mode,alpha]));
        writeFileSync('samples/'+file+'.glb',bytes);
        const payload=readFileSync('samples/'+file+'.glb');
        add('/'+file+'.glb',payload,'model/gltf-binary');
        const doc=JSON.parse(payload.toString('utf8',20,20+payload.readUInt32LE(12)));
        const card=doc.materials.find(m=>m.name==='Card'),cover=doc.materials.find(m=>m.name==='Shell');
        assert.equal(card.alphaMode??'OPAQUE',mode);
        assert.equal(cover.extensions.KHR_materials_transmission.transmissionFactor,1);
        assert.equal(cover.extensions.KHR_materials_ior.ior,1.45);
        out.assets[file]={sha256:createHash('sha256').update(payload).digest('hex'),bytes:payload.length,mode,alpha,
            cutoff:card.alphaCutoff??null,shell:cover.extensions};
    }
    for(const angle of [0,28]) {
        for (const [file,variant] of [['blend','naked'],['solid','glass'],['blend','glass'],['blend','order'],
            ['blend','noDepth'],['mask','glass'],['mask','opaqueCover'],['partial','naked'],['cut','naked']]) {
            const {result,png}=await page.evaluate(args=>window.testApp.measure(...args),[file,variant,angle]);
            result.image='views/'+[file,variant,angle].join('-')+'.png';
            writeFileSync(result.image,Buffer.from(png,'base64'));
            out.rows.push(result);
        }
        const rows=out.rows.filter(r=>r.angle===angle);
        const solid=rows.find(r=>r.file==='solid');
        for(const r of rows) {
            r.tintError=Math.max(...r.on.slice(0,4).flatMap((px,i)=>px.map((v,k)=>Math.abs(v-solid.on[i][k]))));
            r.tintOK=r.tintError<=3;
        }
    }
    console.table(out.rows.map(r=>[r.file,r.variant,r.angle,r.ring,r.holes,r.tintError,r.on[0].join('/')]));
} finally {
    writeFileSync('results.json',JSON.stringify(out,null,2)+'\n');
    await browser.close();
}
assert.deepEqual(out.errors,[]);
assert.equal(out.rows.length,18);
for (const angle of [0,28]) {
    const pick=(file,variant)=>out.rows.find(r=>r.file===file&&r.variant===variant&&r.angle===angle);
    const blend=pick('blend','glass'),ring=pick('mask','glass'),overlay=pick('blend','noDepth');
    assert.equal(pick('blend','naked').ring,4);
    assert.equal(blend.ring,0);
    assert.equal(pick('blend','order').ring,0);
    assert.equal(pick('solid','glass').holes,0);
    assert.equal(pick('solid','glass').ring,4);
    assert.equal(pick('mask','opaqueCover').ring,0);
    assert.equal(overlay.ring,4);
    assert.equal(overlay.holes,2);
    assert.equal(overlay.tintOK,false);
    assert.equal(ring.ring,4);
    assert.equal(ring.holes,2);
    assert.equal(ring.tintOK,true);
    assert.equal(pick('partial','naked').ring,4);
    assert.equal(pick('cut','naked').ring,0);
}
console.log('All shell checks passed.');
