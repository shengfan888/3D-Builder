import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

export const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const chunk = (bytes, tag) => {
    const buf = Buffer.alloc(8 + ((bytes.length + 3) & ~3), tag === 'JSON' ? 32 : 0);
    buf.writeUInt32LE(buf.length - 8);
    buf.write(tag, 4);
    bytes.copy(buf, 8);
    return buf;
};
const add = (a, b) => a.map((v, i) => v+b[i]);

// Only for this two-unit, translation-only, single-buffer GLB. No geometry fitting or order inference.
function bake(source, order, duplicate=false) {
    const jsonLength = source.readUInt32LE(12);
    const doc = JSON.parse(source.toString('utf8', 20, 20+jsonLength));
    let bin = source.subarray(28+jsonLength);
    assert.equal(bin.length,doc.buffers[0].byteLength);
    assert(doc.nodes.every(n=>!n.scale && !n.rotation && !n.matrix));
    const inventory = {};
    const batches = new Map();
    const idCodes = {'door-A':101,'door-B':202};
    for (const suffix of order) {
        const base = doc.nodes.find(n => n.extras?.unitId === suffix);
        const door = base.children.map(i=>doc.nodes[i]).find(n=>n.extras?.partId);
        const spot = door.children.map(i=>doc.nodes[i]).find(n=>n.extras?.hotspotId);
        const key = idCodes[door.extras.partId];
        inventory[key] = {id:door.extras.partId,hotspot:spot.extras.hotspotId,local:spot.translation};
        function visit(n, parent) {
            const world = add(parent,n.translation || [0,0,0]);
            if (n.mesh !== undefined) {
                if (!batches.has(n.mesh)) batches.set(n.mesh, {translations:[], keys:[]});
                const batch = batches.get(n.mesh);
                batch.translations.push(...world);
                if (n === door) batch.keys.push(duplicate ? 101 : key);
            }
            for (const k of n.children || []) visit(doc.nodes[k],world);
        }
        visit(base,[0,0,0]);
    }
    function accessor(items,type) {
        const bytes = Buffer.from(new Float32Array(items).buffer);
        const bufferView = doc.bufferViews.push({buffer:0,byteOffset:bin.length,byteLength:bytes.length})-1;
        bin = Buffer.concat([bin,bytes]);
        return doc.accessors.push({bufferView,type,componentType:5126,count:order.length})-1;
    }
    const tables = {};
    doc.nodes = Array.from(batches.entries(), ([mesh, batch])=>{
        const name = 'group_'+mesh;
        const attributes = {TRANSLATION:accessor(batch.translations,'VEC3')};
        if (batch.keys.length) {
            assert.equal(batch.keys.length,order.length);
            attributes._ID = accessor(batch.keys,'SCALAR');
            tables[name] = batch.keys;
        }
        return {mesh,name,extensions:{EXT_mesh_gpu_instancing:{attributes}}};
    });
    doc.scenes[0].nodes = doc.nodes.map((_,i)=>i);
    doc.asset.generator='runtime identity probe';
    doc.extensionsRequired = doc.extensionsUsed = ['EXT_mesh_gpu_instancing'];
    doc.buffers[0].byteLength = bin.length;
    const glb = Buffer.concat([source.subarray(0,12), chunk(Buffer.from(JSON.stringify(doc)),'JSON'), chunk(bin,'BIN\0')]);
    glb.writeUInt32LE(glb.length,8);
    return {glb, mapping:{sha256:hash(glb),tables,inventory}};
}

export function fixtures() {
    mkdirSync('samples',{recursive:true});
    for (const file of ['source','compressed','protected','instanced','offset','prune']) {
        const name = file+'.glb';
        const path='samples/'+name;
        if (!existsSync(path)) writeFileSync(path,readFileSync('../../web/assets/'+name));
    }
    const release={};
    for (const [name, order, duplicate] of [['ab','AB'],['ba','BA'],['dup','AB',true]]) {
        const {glb,mapping}=bake(readFileSync('samples/source.glb'),order,duplicate);
        writeFileSync('samples/'+name+'.glb', glb);
        const json=JSON.stringify(mapping,null,2)+'\n';
        writeFileSync('samples/'+name+'.json',json);
        release[name]={glb:hash(glb),mapping:hash(json)};
    }
    writeFileSync('samples/release.json', JSON.stringify(release,null,2)+'\n');
}
