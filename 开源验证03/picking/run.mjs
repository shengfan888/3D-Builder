import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import * as T from '../runtime/node_modules/three/build/three.module.js';
import {GLTFLoader} from '../runtime/node_modules/three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from '../runtime/node_modules/meshoptimizer/meshopt_decoder.mjs';

process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const pack='../../web/node_modules/gltfpack/';
const sha=b=>createHash('sha256').update(b).digest('hex');
const describe=b=>({bytes:b.length,sha256:sha(b)});
const doc=b=>JSON.parse(b.toString('utf8',20,20+b.readUInt32LE(12)));
function run(exe,args,input) {
    const result=spawnSync(exe,args,{input,windowsHide:true});
    if(result.error) throw result.error;
    assert.equal(result.status,0,result.stderr.toString());
    return result;
}
async function load(bytes,loader=new GLTFLoader()) {
    const {scene}=await loader.setMeshoptDecoder(MeshoptDecoder).parseAsync(Uint8Array.from(bytes).buffer,'');
    scene.updateMatrixWorld(true);
    return scene;
}
const cast=(x,y,objects)=>new T.Raycaster(new T.Vector3(x,y,5),new T.Vector3(0,0,-1)).intersectObjects(objects,true);

// Only the embedded PNG in shell/samples/mask.glb needs an image decoder in Node.
async function mask() {
    const bytes=readFileSync('../shell/samples/mask.glb');
    const python='import io,sys,json,PIL; from PIL import Image; im=Image.open(io.BytesIO(sys.stdin.buffer.read())).convert("RGBA"); print(json.dumps([*im.size,PIL.__version__]),file=sys.stderr); sys.stdout.buffer.write(im.tobytes())';
    let pillow;
    const loader=new GLTFLoader().register(parser=>({
        name:'local-png',
        async loadTexture(i) {
            const image=parser.json.images[parser.json.textures[i].source];
            assert.equal(image.mimeType,'image/png');
            const buffer=await parser.getDependency('bufferView',image.bufferView);
            const {stdout,stderr}=run('python',['-B','-c',python],Buffer.from(buffer));
            const [width,height,version]=JSON.parse(stderr);
            pillow=version;
            assert.equal(stdout.length,4*width*height);
            return new T.DataTexture(new Uint8Array(stdout),width,height);
        }
    }));
    const scene=await load(bytes,loader);
    const card=scene.getObjectByName('Card'),back=scene.getObjectByName('Back');
    assert.equal(card.material.alphaTest,.5);
    const {data,width,height}=card.material.map.image;
    const rows=[[.52,0],[-.52,0],[0,.52],[0,-.52],[0,0],[.84,0]].map(([x,y],i)=>{
        const hits=cast(x,y,[card,back]);
        assert.equal(hits[0].object,card);
        const alpha=hit=>{
            if(hit.object===back) return 255;
            const uv=card.material.map.transformUv(hit.uv.clone());
            return data[4*(Math.floor(uv.y*height)*width+Math.floor(uv.x*width))+3];
        };
        const filtered=hits.find(h=>alpha(h)/255>=h.object.material.alphaTest).object.name;
        const expected=i<4?'Card':'Back';
        assert.equal(filtered,expected);
        return {x,y,expected,first:hits[0].object.name,alpha:alpha(hits[0]),filtered};
    });
    return {...describe(bytes),pillow,width,height,cutoff:card.material.alphaTest,rows};
}

async function inspect(bytes) {
    const scene=await load(bytes);
    const batches=doc(bytes).nodes.flatMap(n=>{
        const a=n.extensions?.EXT_mesh_gpu_instancing?.attributes;
        return a?[{name:n.name??null,attributes:Object.keys(a)}]:[];
    });
    const hits=[-1.1,1.1].map(x=>{
        const [hit]=cast(x,0,[scene]);
        const id=hit.object.geometry.getAttribute('_ID')?.getX(hit.instanceId)??null;
        return {x,object:hit.object.name,material:hit.object.material.name,slot:hit.instanceId??null,id,z:hit.point.z};
    });
    return {...describe(bytes),batches,hits};
}
const result={node:process.version,three:T.REVISION,gltfpack:JSON.parse(readFileSync(pack+'package.json')).version,
    mask:await mask(),repack:[]};
for (const key of ['ab','ba']) {
    const input='../runtime/samples/'+key+'.glb';
    const before=await inspect(readFileSync(input));
    assert.deepEqual(before.hits.map(h=>h.id),[101,202]);
    const after=[];
    for(const compress of [false,true]) {
        const output=key+(compress?'-cc':'-plain')+'.glb';
        const args=['-i',input,'-o',output,'-kn','-km','-ke','-kv'];
        if(compress) args.push('-cc');
        const {stdout,stderr,status}=run(process.execPath,[pack+'cli.js',...args]);
        const info=await inspect(readFileSync(output));
        assert.ok(info.batches.length>0 && info.batches.every(b=>!b.attributes.includes('_ID')));
        assert.ok(info.hits.every((h,i)=>h.id===null && h.slot!==null && h.material==='Paint' && Math.abs(h.z-before.hits[i].z)<.001));
        after.push({args,status,stdout:stdout.toString().trim(),stderr:stderr.toString().trim(),...info});
    }
    result.repack.push({key,before,after});
}
writeFileSync('results.json',JSON.stringify(result,null,2)+'\n');
console.log('Verified',result.mask.rows.length,'mask hits and',result.repack.length*2,'repacked files');
