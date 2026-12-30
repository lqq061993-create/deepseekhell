"""Render actual high-master head closeups without modifying the blend sources."""
from pathlib import Path
import sys, bpy, math
from mathutils import Vector
D=Path(__file__).resolve().parent;R=D.parents[1]
sys.path.insert(0,str(D))
from studio import shader
for name in ('StarlightChibi','StarlightMuse'):
    bpy.ops.wm.open_mainfile(filepath=str(R/'Model'/(name+'_High.blend')),load_ui=False)
    sc=bpy.context.scene
    objs=[o for o in sc.objects if o.type=='MESH']
    f=next(o for o in objs if o.name.startswith('01 '))
    h=[o for o in objs if o.name.startswith(('02 ','04 ','05 ','06 '))]
    face=[o.matrix_world@Vector(c) for o in [f] for c in o.bound_box]
    hair=[o.matrix_world@Vector(c) for o in h for c in o.bound_box]
    low=min(v.z for v in face)-.55; high=max(v.z for v in hair)+.2
    x=(min(v.x for v in face)+max(v.x for v in face))/2
    target=Vector((x,0,(high+low)/2))
    scale=(high-low)*1.17
    for ma in {o.data.materials[0] for o in objs}:shader(ma)
    sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.max_bounces=0
    sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False
    sc.render.resolution_percentage=100;sc.render.resolution_x=960;sc.render.resolution_y=960
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=96
    sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new('Neutral');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.91,.92,.985,1)
    bpy.ops.object.camera_add()
    cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.data.clip_end=200;sc.camera=cam
    for angle,suffix in [(0,'Front'),(-90,'Side')]:
        a=math.radians(angle)
        direction=Vector((math.sin(a),math.cos(a),0))
        cam.location=target-direction*80
        cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(R/'Docs'/'Starlight'/(name+'_High_'+suffix+'.jpg'))
        bpy.ops.render.render(write_still=True)
