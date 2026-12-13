import * as T from 'three';
import {GLTFLoader} from '/three/examples/jsm/loaders/GLTFLoader.js';
const B=window.BABYLON;
const coords=[-1.1,1.1], expected=['door-A','door-B'];
const sha=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');

async function threeHits(bytes) {
    const {scene}=await new GLTFLoader().parseAsync(bytes,'/');
    scene.updateMatrixWorld(true);
    return coords.map(x=>{
        const ray=new T.Raycaster(new T.Vector3(x,0,5),new T.Vector3(0,0,-1));
        const hit=ray.intersectObject(scene,true)[0],mesh=hit.object;
        const attr=mesh.geometry.getAttribute('_ID');
        return {group:mesh.name,count:mesh.count,slot:hit.instanceId,attribute:attr?.getX(hit.instanceId)??null,
            available:Object.keys(mesh.geometry.attributes),point:hit.point.toArray()};
    });
}
async function babylonHits(engine,bytes) {
    const scene=new B.Scene(engine);
    try {
        scene.useRightHandedSystem=true;
        const camera=new B.FreeCamera('camera',new B.Vector3(0,0,6),scene);
        camera.setTarget(B.Vector3.Zero());
        scene.activeCamera=camera;
        const {meshes}=await B.SceneLoader.ImportMeshAsync('', '', new Uint8Array(bytes),scene,undefined,'.glb');
        for (const mesh of meshes) if (mesh.hasThinInstances) mesh.thinInstanceEnablePicking=true;
        await scene.whenReadyAsync();
        scene.render();
        return coords.map(x=>{
            const ray=new B.Ray(new B.Vector3(x,0,5),new B.Vector3(0,0,-1),20);
            const hit=scene.pickWithRay(ray);
            if(!hit?.hit) throw Error('Babylon missed x='+x);
            const mesh=hit.pickedMesh,slot=hit.thinInstanceIndex;
            return {group:mesh.name,count:mesh.thinInstanceCount,slot,attribute:mesh.getVerticesData('_ID')?.[slot]??null,
                available:mesh.getVerticesDataKinds(),point:hit.pickedPoint.asArray()};
        });
    } finally {scene.dispose()}
}

// Scope: a named group with two paintable instances and a trusted release manifest.
// The digest detects mixed asset revisions. It cannot establish that the manifest's meaning is correct.
function verify(digest,mapping,hits) {
    if(mapping.sha256!==digest) return {rejected:'wrong-digest'};
    const group=hits[0].group, keys=mapping.tables[group];
    if(!keys || hits.some(h=>h.group!==group||h.count!==keys.length||h.slot<0||h.slot>=keys.length) ||
        new Set(keys).size!==keys.length || keys.some(k=>!mapping.inventory[k]) ||
        keys.length!==expected.length || !expected.every(id=>keys.some(k=>mapping.inventory[k].id===id))) return {rejected:'invalid-keys'};
    if(hits.some(h=>h.attribute!==null && keys[h.slot]!==h.attribute)) return {rejected:'attribute-conflict'};
    return {rejected:null,parts:hits.map(h=>mapping.inventory[keys[h.slot]].id)};
}
async function checkRelease(release,glbDigest,tableBytes,hits) {
    if(release.glb!==glbDigest || release.mapping!==await sha(tableBytes)) return {rejected:'pair-digest'};
    return verify(glbDigest,JSON.parse(new TextDecoder().decode(tableBytes)),hits);
}
export async function compare() {
    const engine=new B.Engine(document.querySelector('canvas'),false,{preserveDrawingBuffer:true});
    const out=[];
    const loadMap=file=>fetch('/samples/'+file+'.json').then(r=>r.json());
    const release=await loadMap('release');
    try {
        for (const file of ['ab','ba','dup']) {
            const bytes=await fetch('/samples/'+file+'.glb').then(r=>r.arrayBuffer());
            const digest=await sha(bytes),tableBytes=await fetch('/samples/'+file+'.json').then(r=>r.arrayBuffer());
            const mapping=JSON.parse(new TextDecoder().decode(tableBytes));
            const other=await loadMap(file==='ab'?'ba':'ab');
            for (const which of ['Three','Babylon']) {
                const hits=which==='Three'?await threeHits(bytes.slice(0)):await babylonHits(engine,bytes.slice(0));
                const resolved=await checkRelease(release[file],digest,tableBytes,hits);
                const altered=structuredClone(mapping);
                altered.tables[hits[0].group].reverse();
                const reversed=verify(digest,altered,hits);
                const alteredBytes=new TextEncoder().encode(JSON.stringify(altered,null,2)+'\n');
                const guarded=await checkRelease(release[file],digest,alteredBytes,hits);
                out.push({engine:which,version:which==='Three'?T.REVISION:B.Engine.Version,file,hits,
                    native:hits.every((h,i)=>mapping.inventory[h.attribute]?.id===expected[i]),
                    mapped:resolved.parts?.every((id,i)=>id===expected[i])??false,
                    mappedIds:resolved.parts??null,rejected:resolved.rejected,
                    wrongVersion:verify(digest,other,hits).rejected,alteredTable:reversed,pairedGuard:guarded.rejected});
            }
        }
    } finally {engine.dispose()}
    return out;
}
