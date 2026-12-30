"""True silent full-body master turntable. Keep original poses and render actual master meshes.
STILLS=/path NFRAMES=72 VARIANTS="Chibi Muse" blender -b -P orbit_full.py
"""
import os,sys,bpy,math,json
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
def render(key):
    path=ROOT/'Model'/('Starlight'+key+'_Master.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    sc=bpy.context.scene
    obs=[ob for ob in sc.objects if ob.type=='MESH']
    assert sum(len(ob.data.polygons) for ob in obs)==1000000
    matrices=[o.matrix_world.copy() for o in obs]
    coords=np.array([tuple(ob.matrix_world@Vector(c)) for ob in obs for c in ob.bound_box])
    # World-centred radial bound plus common vertical size leaves margins for all headings.
    target=Vector((0,0,16))
    r=np.linalg.norm(coords[:,:2],axis=1).max();scale=max(37.8,2*r*1.10,32*1.14)
    sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.use_denoising=False
    sc.cycles.max_bounces=0;sc.cycles.use_adaptive_sampling=False
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.resolution_x=sc.render.resolution_y=int(os.getenv('SIZE','640'))
    sc.render.fps=12;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=12
    sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new('Orchid');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.91,.92,.98,1)
    # Stable broad studio lights in a shader (less harsh than AO; true mesh normals).
    for ma in {o.data.materials[0] for o in obs}:
        nd=ma.node_tree.nodes;ln=ma.node_tree.links
        base=next(n.outputs[0] for n in nd if n.type=='TEX_IMAGE' and '_BaseColor' in n.image.name)
        geo=nd.new('ShaderNodeNewGeometry')
        def dot(v):
            node=nd.new('ShaderNodeVectorMath');node.operation='DOT_PRODUCT';ln.new(geo.outputs['Normal'],node.inputs[0]);node.inputs[1].default_value=Vector(v).normalized()
            m=nd.new('ShaderNodeMath');m.operation='MAXIMUM';ln.new(node.outputs['Value'],m.inputs[0]);m.inputs[1].default_value=0
            return m.outputs[0]
        def op(t,a,b):
            n=nd.new('ShaderNodeMath');n.operation=t
            for v,s in [(a,n.inputs[0]),(b,n.inputs[1])]:
                if isinstance(v,bpy.types.NodeSocket):ln.new(v,s)
                else:s.default_value=v
            return n.outputs[0]
        strength=op('ADD',.60,op('ADD',op('MULTIPLY',dot((-.55,-.75,.55)),.36),op('ADD',op('MULTIPLY',dot((.65,.38,.7)),.17),op('MULTIPLY',dot((.6,-.4,-.5)),.11))))
        mul=nd.new('ShaderNodeVectorMath');mul.operation='SCALE';ln.new(base,mul.inputs[0]);ln.new(strength,mul.inputs[3])
        em=nd.new('ShaderNodeEmission');ln.new(mul.outputs[0],em.inputs[0]);ln.new(em.outputs[0],next(n for n in nd if n.type=='OUTPUT_MATERIAL').inputs[0])
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam;cam.data.ortho_scale=scale;cam.data.clip_end=250
    folder=Path(os.environ['STILLS'])/key;folder.mkdir(exist_ok=True,parents=True)
    n=int(os.getenv('NFRAMES','72'));ids=list(range(n))
    if os.getenv('CARDINALS'):ids=[0,n//4,n//2,3*n//4]
    angles=[]
    for i in ids:
        angle=2*math.pi*i/n
        cam.location=target+Vector((85*math.sin(angle),-85*math.cos(angle),0))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(folder/('%04d.png'%i))
        if not Path(sc.render.filepath).exists():bpy.ops.render.render(write_still=True)
        angles.append(math.degrees(angle))
        assert all(o.matrix_world==m for o,m in zip(obs,matrices))
    (folder/('cardinals.json' if os.getenv('CARDINALS') else 'sequence.json')).write_text(json.dumps({'master':path.name,'triangles':1000000,'frames':len(angles),'yaw_degrees':angles,'ortho_scale_m':scale,'bounds_m':[coords.min(0).tolist(),coords.max(0).tolist()]},indent=2))
for key in os.getenv('VARIANTS','Chibi Muse').split():render(key)
