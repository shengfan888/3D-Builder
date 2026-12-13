"""Native Cycles diffuse-color probes and glTF material payload inspection."""
import bpy,json,struct,csv
from pathlib import Path
D=Path(__file__).resolve().parent
out=D/'out'/'materials'
out.mkdir(parents=True,exist_ok=True)
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=2)
    obj=bpy.context.object
    obj.name='Swatch'
    m=bpy.data.materials.new('Finish')
    m.use_nodes=True
    obj.data.materials.append(m)
    return m.node_tree,m.node_tree.nodes.get('Principled BSDF')
def save(name):
    path=out/(name+'.glb')
    ret=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_materials='EXPORT')
    data=path.read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    return sorted(ret),json.loads(data[20:20+n])['materials'][0]
def import_glb(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/(name+'.glb')))
    obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    t=obj.data.materials[0].node_tree
    return t,next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
def sample(t,name):
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.device='CPU'
    image=bpy.data.images.new(name,width=128,height=128)
    tmp=t.nodes.new('ShaderNodeTexImage');tmp.image=image
    t.nodes.active=tmp
    ret=bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'},margin=1,use_clear=True)
    if ret!={'FINISHED'}:raise ValueError(ret)
    image.filepath_raw=str(out/(name+'.png'));image.file_format='PNG';image.save()
    pixels=image.pixels[:]
    rgb=[]
    for row in range(4):
        for col in range(4):
            i=4*(128*(16+32*row)+16+32*col)
            rgb.append([round(c,4) for c in pixels[i:i+3]])
    t.nodes.remove(tmp)
    return image,rgb
def save_rows(rows,name):
    (out/(name+'.json')).write_text(json.dumps(rows,indent=2),encoding='utf8')
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print(name,rows,flush=True)
rows=[];details={}
for name in ['flat','direct_procedural','baked_texture']:
    tree,shader=start()
    shader.inputs['Base Color'].default_value=(.06,.15,.85,1)
    if name!='flat':
        check=tree.nodes.new('ShaderNodeTexChecker')
        check.inputs['Color1'].default_value=(.85,.08,.02,1)
        check.inputs['Color2'].default_value=(.03,.10,.8,1)
        check.inputs['Scale'].default_value=4
        coord=tree.nodes.new('ShaderNodeTexCoord')
        tree.links.new(coord.outputs['UV'],check.inputs['Vector'])
        tree.links.new(check.outputs['Color'],shader.inputs['Base Color'])
    img,ref=sample(tree,name+'_source')
    if name=='baked_texture':
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=img
        tree.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
    ret,material=save(name)
    tree2,shader2=import_glb(name)
    img2,observed=sample(tree2,name+'_readback')
    delta=[max(abs(a-b) for a,b in zip(x,y)) for x,y in zip(ref,observed)]
    details[name]=dict(reference=ref,observed=observed,material=material)
    if len(set(map(tuple,ref)))!=(1 if name=='flat' else 2):raise ValueError('invalid source')
    rows.append(dict(name=name,status=ret,has_texture='baseColorTexture' in material.get('pbrMetallicRoughness',{}),matches=sum(x<.03 for x in delta),n=len(delta),max_delta=max(delta)))
save_rows(rows,'patterns')
rows=[]
for name in ['glass_node','principled_transmission','alpha_only']:
    tree,shader=start()
    if name=='glass_node':
        glass=tree.nodes.new('ShaderNodeBsdfGlass')
        glass.inputs['IOR'].default_value=1.46
        glass.inputs['Roughness'].default_value=.13
        tree.links.new(glass.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    if name=='principled_transmission':
        shader.inputs['Transmission Weight'].default_value=1.
        shader.inputs['IOR'].default_value=1.46
        shader.inputs['Roughness'].default_value=.13
    if name=='alpha_only': shader.inputs['Alpha'].default_value=.3
    ret,material=save(name)
    details[name]=material
    ext=material.get('extensions',{})
    rows.append(dict(name=name,status=ret,transmission=ext.get('KHR_materials_transmission',{}).get('transmissionFactor',0),ior=ext.get('KHR_materials_ior',{}).get('ior','not_written'),alpha=material.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])[3],mode=material.get('alphaMode','OPAQUE')))
save_rows(rows,'transparency')
(out/'samples.json').write_text(json.dumps(details,indent=2),encoding='utf8')
