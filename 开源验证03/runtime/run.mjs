import {readFileSync,readdirSync,existsSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright-core';
import {fixtures,hash} from './fixtures.mjs';
import assert from 'node:assert/strict';

process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const mode=process.argv[2]||'base';
assert(['base','pack','scaled','edge'].includes(mode));
fixtures();
const files=Object.fromEntries(readdirSync('samples').map(file=>{
    const data=readFileSync('samples/'+file);
    return [file,{bytes:data.length,sha256:hash(data)}];
}));
const assets = new Map();
function addFile(route,path) {
    const contentType=route.endsWith('.glb')?'model/gltf-binary':route.endsWith('.json')?'application/json':'application/javascript';
    assets.set('/'+route,{body:readFileSync(path),contentType});
}
for(const f in files) addFile('samples/'+f,'samples/'+f);
for (const f of ['runtime.mjs','cross.mjs']) if (existsSync(f)) addFile(f,f);
for(const f of ['three/build/three.module.js','three/build/three.core.js','three/examples/jsm/loaders/GLTFLoader.js',
    'three/examples/jsm/utils/BufferGeometryUtils.js','three/examples/jsm/utils/SkeletonUtils.js',
    'meshoptimizer/meshopt_decoder.mjs','babylonjs/babylon.js','babylonjs-loaders/babylon.glTFFileLoader.min.js']) {
    addFile(f,'node_modules/'+f);
}
const html='<!doctype html><meta charset="utf-8"><script type="importmap">'+
    '{"imports":{"three":"/three/build/three.module.js"}}</script>'+
    '<style>body{margin:21px 37px}canvas{display:block;width:720px;height:480px;'+
    (mode==='scaled'?'transform:scale(.46);transform-origin:top left':'')+
    '}</style><canvas width="720" height="480"></canvas>';
assets.set('/',{contentType:'text/html',body:html});
const tests=[
    {name:'reference',file:'source',plain:true},
    {name:'compressed_direct',file:'compressed',plain:true,move:true},
    {name:'compressed_batch',file:'compressed',move:true},
    {name:'reversed_fixed_slot',file:'compressed',move:true,reverse:true,fixedIndex:true},
    {name:'reversed_bound_slot',file:'compressed',move:true,reverse:true},
    {name:'multiplied',file:'compressed',move:true,reverse:true,multiply:true},
    {name:'stale',file:'compressed',move:true,reverse:true,stale:true},
    {name:'stale_bounds',file:'compressed',rebase:true},
    {name:'fresh_bounds',file:'compressed',rebase:true,refresh:true},
    {name:'no_decoder_fallback',file:'compressed',move:true,reverse:true,noDecoder:true,fallback:true},
    {name:'no_graph',file:'instanced'},
    {name:'offset',file:'offset'},
    {name:'pruned',file:'prune'}
];
const expected={
    reference:[6,true,true,true,true],compressed_direct:[6,true,true,true,true],
    compressed_batch:[3,true,true,true,true],reversed_fixed_slot:[3,false,true,true,true],
    reversed_bound_slot:[3,true,true,true,true],multiplied:[3,true,true,true,false],
    stale:[3,true,false,true,true],no_decoder_fallback:[3,true,true,true,true],
    stale_bounds:[0,false,true,false,false],fresh_bounds:[3,true,true,true,true],
    no_graph:'NO_SOURCE_GRAPH',offset:'OFFSET_HOTSPOT',pruned:'MISSING_ANCHOR_OR_PART'
};
if(mode==='pack') for(const t of tests) if(t.file==='compressed'&&!t.fallback) t.file='protected';
const executablePath=mode==='edge' ? process.env.EDGE_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' :
    process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe';
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-background-networking']});
const data={mode,node:process.version,browser:browser.version(),files,versions:JSON.parse(readFileSync('package.json')).dependencies,tests:[],cross:[],errors:[],unhandled:[]};
try {
    const context=await browser.newContext({deviceScaleFactor:mode==='scaled'?1:2,viewport:{width:mode==='scaled'?390:900,height:600},serviceWorkers:'block'});
    await context.route('**/*',route=>{
        const url=new URL(route.request().url());
        const result=url.origin==='https://localhost' && assets.get(url.pathname);
        if (result) return route.fulfill(result);
        data.unhandled.push(url.href);
        return route.abort();
    });
    const page=await context.newPage();
    page.on('pageerror',e=>data.errors.push(e.message));
    await page.goto('https://localhost/');
    data.platform=await page.evaluate(async()=>{
        const app=await import('/runtime.mjs');
        window.begin=app.start;
        return app.platform();
    });
    for (const opt of tests) {
        let result=await page.evaluate(option=>window.begin(option),opt);
        if (!result.blocked) {
            for (const i of [0,1,0]) await page.mouse.click(...result.clickXY[i]);
            result=await page.evaluate(()=>{const r=window.snapshot();window.cleanup();return r});
        }
        console.log(result.case,result.blocked||[result.calls,result.identity,result.hotspots,result.isolation,result.exact,result.steps[0]?.rgb]);
        data.tests.push(result);
    }
    {
        await page.goto('https://localhost/');
        await page.addScriptTag({url:'/babylonjs/babylon.js'});
        await page.addScriptTag({url:'/babylonjs-loaders/babylon.glTFFileLoader.min.js'});
        data.cross=await page.evaluate(async()=>(await import('/cross.mjs')).compare());
        console.table(data.cross.map(r=>({engine:r.engine,file:r.file,slots:r.hits.map(h=>h.slot).join('/'),native:r.native,mapped:r.mapped,rejected:r.rejected})));
    }
} finally {
    await browser.close();
    writeFileSync(mode==='base'?'results.json':'results-'+mode+'.json',JSON.stringify(data,null,2)+'\n');
}
assert.deepEqual(data.unhandled,[]);
assert.deepEqual(data.errors,[]);
for (const t of data.tests) assert.deepEqual(t.blocked||[t.calls,t.identity,t.hotspots,t.isolation,t.exact],expected[t.case],t.case);
assert.equal(data.tests.find(r=>r.case==='no_decoder_fallback').asset,'protected');
assert.equal(data.tests.find(r=>r.case==='reversed_bound_slot').steps[0].slot,1);
assert.equal(data.cross.length,6);
for (const t of data.cross) {
    assert.deepEqual(t.hits.map(h=>h.slot),t.file==='ba'?[1,0]:[0,1]);
    assert.equal(t.native,t.engine==='Three'&&t.file!=='dup');
    assert.equal(t.mapped,t.file!=='dup');
    assert.equal(t.rejected,t.file==='dup'?'invalid-keys':null);
    assert.equal(t.wrongVersion,'wrong-digest');
    if(t.file!=='dup') {
        assert.equal(t.pairedGuard,'pair-digest');
        if (t.engine==='Three') assert.equal(t.alteredTable.rejected,'attribute-conflict');
        else assert.deepEqual(t.alteredTable.parts,['door-B','door-A']);
    } else assert.equal(t.pairedGuard,'invalid-keys');
}
console.log('Assertions passed.');
