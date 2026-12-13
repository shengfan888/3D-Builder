import bpy,json,traceback,time
from pathlib import Path
from mathutils import Vector
W=Path.cwd();I=Path(__file__).resolve().parent
try:
    plan=json.loads((I/'plan.json').read_text())
    for name,poses in plan.items():
        bpy.ops.wm.open_mainfile(filepath=str(I/(name+'.blend')),load_ui=False,use_scripts=False)
        sc=bpy.context.scene
        sc.render.engine='CYCLES';sc.cycles.samples=14
        camera=sc.camera
        for k,(eye,aim,lens,stop) in poses.items():
            camera.location=eye;d=Vector(aim)-Vector(eye)
            camera.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
            camera.data.lens=lens;camera.data.dof.focus_distance=d.length
            camera.data.dof.aperture_fstop=stop/(6.4 if name=='arch' else 2.26)
            sc.render.filepath=str(W/(k+'.jpg'))
            bpy.context.view_layer.update()
            bpy.ops.render.render(write_still=True)
    (W/'poses.json').write_text(json.dumps({k:[x,*p] for x,v in plan.items() for k,p in v.items()}))
except BaseException:
    (W/'trace.txt').write_text(traceback.format_exc(),encoding='utf8');raise
