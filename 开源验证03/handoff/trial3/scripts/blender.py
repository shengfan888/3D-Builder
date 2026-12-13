from pathlib import Path
import sys,os,json,hashlib,bpy,shutil
D=Path(os.environ['LAB_OUT'])
job=sys.argv[-1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest() if p and p.is_file() else None
def save(name,data):
 (D/(name+'.json')).write_text(json.dumps(data,indent=2),'utf8')
 print('DATA',name,data,flush=True)
def shot():
 sc=bpy.context.scene
 obj=bpy.data.objects['Signal']
 values=[]
 for frame in [1,7,13,19,25]:
  sc.frame_set(frame)
  o=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
  values.append(round(max((o.matrix_world@v.co).x for v in o.data.vertices),6))
 sc.frame_set(1)
 s=bpy.data.objects['Sole']
 return {'blender':bpy.app.version_string,'source_modifiers':len(s.modifiers),'key_count':len(obj.data.shape_keys.key_blocks),'fps':sc.render.fps,'max_x':values}
if job=='build':
 sc=bpy.context.scene;sc.render.fps=24;sc.frame_start=1;sc.frame_end=25;sc.frame_set(1)
 m=bpy.data.meshes.new('Ribbon')
 m.from_pydata([(-.3,-.13,.48),(.12,-.13,.48),(.12,-.13,.63),(-.3,-.13,.63)],[],[(0,1,2,3)]);m.update()
 o=bpy.data.objects.new('Signal',m);sc.collection.objects.link(o);o['part_id']='dynamic'
 mat=bpy.data.materials.new('Mint');mat.diffuse_color=(.03,.58,.42,1);m.materials.append(mat)
 o.shape_key_add(name='Basis')
 k=o.shape_key_add(name='Extend')
 for i in [1,2]:k.data[i].co.x+=.4
 for frame,weight in [(1,0),(13,1),(25,0)]:
  k.value=weight;k.keyframe_insert('value',frame=frame)
 sc.frame_set(1);bpy.context.view_layer.update()
 save('build',shot())
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'mixed.blend'))
elif job=='recheck':
 save('recheck',shot())
elif job=='export':
 save('expected',shot());rows=[]
 for bake in [False,True]:
  if bake:
   s=bpy.data.objects['Sole']
   assert not s.data.shape_keys and all(m.type=='BOOLEAN' for m in s.modifiers)
   dg=bpy.context.evaluated_depsgraph_get()
   new=bpy.data.meshes.new_from_object(s.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
   s.modifiers.clear();s.data=new;bpy.context.view_layer.update()
  for apply,morph,anim,zero in [(False,True,True,False),(True,True,True,False),(False,False,True,False),(False,True,False,False),(False,True,True,True),(True,True,True,True)]:
   name=f's{int(bake)}_apply{int(apply)}_morph{int(morph)}_anim{int(anim)}'+('_zero' if zero else '')
   path=D/(name+'.glb');bpy.context.scene.frame_set(1)
   row=dict(name=name,static_baked=bake,apply=apply,morph=morph,animation=anim,zero=zero)
   try:
    ret=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_apply=apply,export_morph=morph,export_animations=anim,export_morph_animation=True,export_frame_range=True,export_force_sampling=True,export_extras=True,use_visible=True,export_yup=True,export_anim_slide_to_zero=zero)
    row.update(reply=sorted(ret),sha=sha(path),size=path.stat().st_size)
   except Exception as ex:row['error']=str(ex)
   rows.append(row)
 save('export',rows)
elif job=='files':
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for key,color in [('red',(1.,0.,0.,1.)),('green',(0.,1.,0.,1.))]:
  img=bpy.data.images.new(key,width=8,height=8)
  img.pixels=list(color)*64;img.filepath_raw=str(D/(key+'.png'));img.file_format='PNG';img.save()
  bpy.data.images.remove(img)
 shutil.copyfile(D/'red.png',D/'surface.png')
 bpy.ops.mesh.primitive_plane_add(size=1)
 o=bpy.context.object;o.name='Swatch'
 m=bpy.data.materials.new('Material');m.use_nodes=True;o.data.materials.append(m)
 t=m.node_tree; node=t.nodes.new('ShaderNodeTexImage')
 node.image=bpy.data.images.load(str(D/'surface.png'))
 t.links.new(node.outputs['Color'],t.nodes['Principled BSDF'].inputs['Base Color'])
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'external.blend'),relative_remap=True)
 node.image.pack()
 bpy.ops.wm.save_as_mainfile(filepath=str(D/'packed.blend'),relative_remap=True)
 save('sources',dict(red=sha(D/'red.png'),green=sha(D/'green.png'),external=sha(D/'external.blend'),packed=sha(D/'packed.blend')))
elif job.startswith('check_'):
 rows=[]
 for key in ['external','packed']:
  src=D/(key+'.blend');bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
  img=next(i for i in bpy.data.images if i.source=='FILE' and i.name.startswith('surface'))
  packed=bool(img.packed_file)
  used=hashlib.sha256(img.packed_file.data).hexdigest() if packed else sha(Path(bpy.path.abspath(img.filepath)))
  row=dict(name=key+'_'+job[6:],mode=key,condition=job[6:],source_sha=sha(src),path=img.filepath,packed=packed,content_sha=used)
  row['closure']=hashlib.sha256(json.dumps([row['source_sha'],used,packed]).encode()).hexdigest() if used else None
  row['texel']=list(img.pixels[:4])
  path=D/(row['name']+'.glb')
  try:
   ret=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_visible=True,export_materials='EXPORT')
   row.update(reply=sorted(ret),glb_sha=sha(path))
  except Exception as ex:row['error']=str(ex)
  rows.append(row)
 save(job,rows)
