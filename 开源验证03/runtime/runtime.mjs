import * as T from 'three';
import {GLTFLoader} from '/three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from '/meshoptimizer/meshopt_decoder.mjs';

const W=720,H=480;
const canvas=document.querySelector('canvas');
const renderer = new T.WebGLRenderer({canvas,preserveDrawingBuffer:true,antialias:false});
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(W,H);
renderer.setClearColor(0x202030);
renderer.outputColorSpace=T.SRGBColorSpace;
const gl=renderer.getContext();
const camera = new T.OrthographicCamera(-3,3,2,-2,0.1,20);
camera.position.z=6;
camera.updateMatrixWorld(true);
const read = pos=>{
    const rgba=new Uint8Array(4);
    gl.readPixels(Math.floor(pos[0]*gl.drawingBufferWidth/W),
        gl.drawingBufferHeight-1-Math.floor(pos[1]*gl.drawingBufferHeight/H),1,1,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
    return Array.from(rgba).slice(0,3);
};
export const platform=()=>({
    three:T.REVISION,context:gl.getParameter(gl.VERSION),dpr:devicePixelRatio,
    renderer:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL||gl.RENDERER)
});
const ids=['door-A','door-B'];
const targets=[0xf24f3b,0x437aff];
const origin=[63,209,197]; // unlit sRGB conversion of the source linear [0.05,0.64,0.56]
const matches=(a,b)=>a.every((v,i)=>Math.abs(v-b[i])<=2);
const project=p=>{const v=p.clone().project(camera);return [(1+v.x)*W/2,(1-v.y)*H/2]};
function ancestor(n,field) {
    for (let q=n;q;q=q.parent) if (q.userData[field]) return q;
}
function requireValid(condition,reason) {if (!condition) throw Error(reason)}
export async function start(opt) {
    const report={case:opt.name,requested:opt.file,asset:opt.file,decoderError:null,blocked:null,steps:[]};
    canvas.onclick=null;
    const loader=new GLTFLoader();
    if (!opt.noDecoder) loader.setMeshoptDecoder(MeshoptDecoder);
    let model;
    try {
        model=await loader.loadAsync('/samples/'+opt.file+'.glb');
    } catch(e) {
        if (!opt.fallback || !/meshopt/i.test(e.message)) throw e;
        report.decoderError=e.message;
        report.asset='protected';
        model=await loader.loadAsync('/samples/protected.glb');
    }
    const graph=model.scene;
    const scene=new T.Scene();
    const parent=new T.Group();
    scene.add(parent);
    const parts=new Map(), spots=[],groups=new Map(), batchState=new Map();
    graph.updateMatrixWorld(true);
    try {
        graph.traverse(n=>{
            if(n.userData.hotspotId) spots.push(n);
            if(!n.isMesh) return;
            requireValid(!n.isInstancedMesh,'NO_SOURCE_GRAPH');
            const owner=ancestor(n,'partId'),id=owner?.userData.partId;
            // A pull can be a child of the door. Here the contract assigns paint to one material only.
            const paint=n.material.name==='Paint';
            if (paint) {
                requireValid(ids.includes(id)&&!parts.has(id),'DUP_OR_UNKNOWN_PART');
                parts.set(id,{node:n,owner});
            }
            const groupId=n.geometry.uuid+'/'+n.material.uuid;
            if(!groups.has(groupId)) groups.set(groupId,[]);
            groups.get(groupId).push({node:n,id:paint?id:null});
        });
        requireValid(parts.size===2&&spots.length===2,'MISSING_ANCHOR_OR_PART');
        for (const id of ids) {
            const item=parts.get(id), key='pick-'+id.at(-1);
            const candidates=spots.filter(s=>s.userData.hotspotId===key);
            requireValid(candidates.length===1&&ancestor(candidates[0],'partId')===item.owner,'WRONG_HOTSPOT_OWNER');
            item.spot=candidates[0];
            const ownerLocal=item.owner.worldToLocal(item.spot.getWorldPosition(new T.Vector3()));
            requireValid(ownerLocal.distanceTo(new T.Vector3(0,0,.1))<.001,'OFFSET_HOTSPOT');
            item.local=item.node.worldToLocal(item.spot.getWorldPosition(new T.Vector3()));
        }
    } catch (e) {
        if (!/^(NO_SOURCE_GRAPH|DUP_OR_UNKNOWN_PART|MISSING_ANCHOR_OR_PART|WRONG_HOTSPOT_OWNER|OFFSET_HOTSPOT)$/.test(e.message)) throw e;
        report.blocked=e.message;
        return report;
    }
    const lookup=new Map();
    if(opt.plain) {
        parent.add(graph);
        for (const rows of groups.values()) for (const row of rows) {
            const mat=new T.MeshBasicMaterial({color:row.node.material.color});
            row.node.material=mat;
            if (row.id) lookup.set(row.node,row.id);
        }
    } else {
        for(const rows of groups.values()) {
            if (opt.reverse) rows.reverse();
            const {geometry,material}=rows[0].node;
            const paint=material.name==='Paint';
            const neutral=paint&&!opt.multiply;
            const mat=new T.MeshBasicMaterial({color:neutral?0xffffff:material.color});
            const batch=new T.InstancedMesh(geometry,mat,rows.length);
            const slots=[];
            rows.forEach(({node,id},slot)=>{
                batch.setMatrixAt(slot,node.matrixWorld);
                if (id) {
                    batch.setColorAt(slot,neutral?material.color:new T.Color(0xffffff));
                    slots[slot]=opt.fixedIndex?ids[slot]:id;
                    batchState.set(id,{batch,slot,initial:neutral?material.color.clone():new T.Color(0xffffff)});
                }
            });
            if (paint) lookup.set(batch,slots);
            parent.add(batch);
        }
    }
    function getSpot(id) {
        const info=parts.get(id);
        if(opt.plain || opt.stale) return info.spot.getWorldPosition(new T.Vector3());
        const {batch,slot}=batchState.get(id), matrix=new T.Matrix4();
        batch.getMatrixAt(slot,matrix);
        return info.local.clone().applyMatrix4(matrix).applyMatrix4(batch.matrixWorld);
    }
    // Capture the pre-motion scene, then re-evaluate after a changed ancestor transform.
    renderer.render(scene,camera);
    const angle=opt.move ? .39 : 0,scale=opt.move ? .87 : 1;
    const dx=opt.move ? .27 : 0,dy=opt.move ? .16 : 0;
    parent.rotation.y=angle;
    parent.position.set(dx,dy,0);
    parent.scale.setScalar(scale);
    // Change the local origin without changing world-space placement.
    if (opt.rebase) {
        const bounds=[];
        for (const batch of parent.children) {
            const before=batch.boundingSphere.center.toArray();
            for (let k=0;k<batch.count;k++) {
                const m=new T.Matrix4();
                batch.getMatrixAt(k,m);
                batch.setMatrixAt(k,m.premultiply(new T.Matrix4().makeTranslation(12,0,0)));
            }
            batch.instanceMatrix.needsUpdate=true;
            if (opt.refresh) batch.computeBoundingSphere();
            bounds.push({before,after:batch.boundingSphere.center.toArray()});
        }
        parent.position.x-=12;
        report.bounds=bounds;
    }
    renderer.render(scene,camera);
    report.calls=renderer.info.render.calls;
    const spotPositions=ids.map(getSpot);
    const known=ids.map((_,i)=>{
        const x=i===0?-1.1:1.1;
        return new T.Vector3(dx+scale*(x*Math.cos(angle)+.46*Math.sin(angle)),dy,
            scale*(.46*Math.cos(angle)-x*Math.sin(angle)));
    });
    const pixels=known.map(project);
    report.error3D=known.map((p,i)=>p.distanceTo(spotPositions[i]));
    const rect=canvas.getBoundingClientRect();
    report.canvasCSS=[rect.width,rect.height];
    report.errorPx=known.map((p,i)=>Math.hypot(...project(spotPositions[i]).map((v,k)=>(v-pixels[i][k])*(k?rect.height/H:rect.width/W))));
    report.clickXY=pixels.map(([x,y])=>[rect.left+x*rect.width/W,rect.top+y*rect.height/H]);
    report.initial=pixels.map(read);
    const ray=new T.Raycaster();
    canvas.onclick=e=>{
        const pos=new T.Vector2(2*(e.clientX-rect.left)/rect.width-1,1-2*(e.clientY-rect.top)/rect.height);
        ray.setFromCamera(pos,camera);
        const hit=ray.intersectObjects(scene.children,true)[0];
        const slot=hit?.instanceId??null;
        const id=opt.plain?lookup.get(hit?.object):lookup.get(hit?.object)?.[slot];
        const step=report.steps.length;
        if (id) {
            const color=new T.Color(targets[step%2]);
            if (opt.plain) hit.object.material.color.copy(step===2?new T.Color(.05,.64,.56):color);
            else {
                hit.object.setColorAt(slot,step===2?batchState.get(id).initial:color);
                hit.object.instanceColor.needsUpdate=true;
            }
        }
        renderer.render(scene,camera);
        report.steps.push({id:id??null,slot,rgb:pixels.map(read)});
    };
    window.snapshot=()=>{
        const wanted=[[[242,79,59],origin],[[242,79,59],[67,122,255]],[origin,[67,122,255]]];
        report.identity=report.steps.length===3&&report.steps.every((s,i)=>s.id===ids[i%2]);
        report.hotspots=report.error3D.every(e=>e<.001);
        report.exact=report.initial.every(rgb=>matches(rgb,origin))&&report.steps.length===3&&
            report.steps.every((s,i)=>s.rgb.every((rgb,k)=>matches(rgb,wanted[i][k])));
        report.isolation=report.steps.length===3&&report.steps.every((s,i)=>{
            const before=i===0?report.initial:report.steps[i-1].rgb;
            const a=i%2,b=1-a;
            return matches(s.rgb[b],before[b])&&s.rgb[a].some((v,k)=>Math.abs(v-before[a][k])>30);
        });
        report.ok=report.identity&&report.hotspots&&report.exact&&report.isolation;
        return report;
    };
    window.cleanup=()=>{
        scene.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose();o.dispose?.()}});
        canvas.onclick=null;
    };
    return report;
}
