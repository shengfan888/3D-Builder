import * as T from 'three';
import {GLTFExporter} from '/three/examples/jsm/exporters/GLTFExporter.js';
import {GLTFLoader} from '/three/examples/jsm/loaders/GLTFLoader.js';

const canvas=document.querySelector('canvas'), size=400;
const renderer=new T.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true});
renderer.setSize(size,size);
renderer.outputColorSpace=T.SRGBColorSpace;
const gl=renderer.getContext();
export function system() {
    return {revision:T.REVISION,context:gl.getParameter(gl.VERSION),
        renderer:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL||gl.RENDERER)};
}
function ring(alpha) {
    const n=128;
    const bytes=new Uint8Array(4*n*n);
    for(let i=0;i<n;i++) for(let j=0;j<n;j++) {
        const d=Math.hypot((i+.5)/n-.5,(j+.5)/n-.5)*2;
        bytes.set([247,84,40,d>.31&&d<.73?alpha:0],4*(i*n+j));
    }
    const texture=new T.DataTexture(bytes,n,n);
    texture.colorSpace=T.SRGBColorSpace;
    texture.needsUpdate=true;
    return texture;
}
function part(name,geometry,material) {
    const mesh=new T.Mesh(geometry,material);
    mesh.name=name;
    material.name=name;
    return mesh;
}
export async function generate(mode,alpha) {
    const scene=new T.Scene();
    const shell=part('Shell',new T.SphereGeometry(1.38,64,40),
        new T.MeshPhysicalMaterial({color:0x91deff,roughness:.06,metalness:0,transmission:1,ior:1.45,thickness:0}));
    const card=part('Card',new T.PlaneGeometry(2,2),new T.MeshBasicMaterial({
        map:ring(alpha),transparent:mode==='BLEND',alphaTest:mode==='MASK' ? .5 : 0}));
    const wall=part('Back',new T.PlaneGeometry(20,20),new T.MeshBasicMaterial({color:0x183355}));
    wall.position.z=-2;
    scene.add(shell,card,wall);
    const result=await new GLTFExporter().parseAsync(scene,{binary:true});
    return Array.from(new Uint8Array(result));
}
function rgb(point,camera) {
    const p=new T.Vector3(...point).project(camera),out=new Uint8Array(4);
    const x=Math.floor((1+p.x)*size/2),y=Math.floor((1+p.y)*size/2);
    gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,out);
    return Array.from(out).slice(0,3);
}
export async function measure(file,variant,angle) {
    const {scene}=await new GLTFLoader().loadAsync('/'+file+'.glb');
    const camera=new T.PerspectiveCamera(38,1,.1,20);
    const a=angle*Math.PI/180;
    camera.position.set(5*Math.sin(a),.15,5*Math.cos(a));
    camera.lookAt(0,0,0);
    camera.updateMatrixWorld();
    const sun=new T.DirectionalLight(0xffffff,3);
    sun.position.set(-3,4,1);
    scene.add(sun);
    const shell=scene.getObjectByName('Shell'),card=scene.getObjectByName('Card');
    if (variant==='naked') shell.visible=false;
    if (variant==='order') card.renderOrder=-1000;
    if (variant==='noDepth') shell.material.depthWrite=false;
    if (variant==='opaqueCover') {
        shell.material.transmission=0;
        shell.material.color.set(0x617282);
    }
    const points=[[.52,0,0],[-.52,0,0],[0,.52,0],[0,-.52,0],[0,0,0],[.84,0,0]];
    const pass=visible=>{
        card.visible=visible;
        renderer.render(scene,camera);
        return points.map(p=>rgb(p,camera));
    };
    const off=pass(false),on=pass(true);
    const delta=on.map((px,i)=>Math.max(...px.map((v,c)=>Math.abs(v-off[i][c]))));
    const result={file,variant,angle,cardBlend:card.material.transparent,alphaTest:card.material.alphaTest,
        depthWrite:shell.material.depthWrite,transmission:shell.material.transmission,ior:shell.material.ior,thickness:shell.material.thickness,
        on,off,delta,ring:delta.slice(0,4).filter(x=>x>40).length,holes:delta.slice(4).filter(x=>x<=2).length};
    const png=canvas.toDataURL().split(',')[1];
    scene.traverse(n=>{if(n.isMesh){n.material.map?.dispose();n.geometry.dispose();n.material.dispose()}});
    return {result,png};
}
