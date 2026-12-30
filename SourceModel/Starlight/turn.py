"""Silent orthographic orbit. Render each master to its own 720 px square sequence.
Run in background Blender with STILLS set to an output directory (optional VARIANT).
"""
import bpy,sys,os,json
from pathlib import Path
from math import pi,sin
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import ROOT,shader
from figures import rot

def frames(key):
    path=ROOT/'Model'/('Starlight'+key+'_Master.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    q=key=='Chibi'
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=3
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=0
    sc.cycles.use_adaptive_sampling=False
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.resolution_x=sc.render.resolution_y=720
    sc.render.fps=24
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.compression=12
    sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new('Orchid');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.921,.931,.997,1)
    obs=list(sc.objects)
    assert sum(len(o.data.polygons) for o in obs)==1000000
    for mat in {obj.data.materials[0] for obj in obs}:shader(mat)
    face=next(o for o in obs if o.name.startswith('01 '))
    R=rot('Z',-2 if q else -10)@rot('Y',-1.7 if q else -12)@rot('X',0 if q else -2)
    offset=Vector((0,0,643)) if q else Vector((9,-2,789))
    index,m,n,*_=json.loads(face['grid_layout'])[0]
    chin=face.data.vertices[index+m*n+1].co
    local=Vector((0,-55 if q else -68.5,0))*(1 if q else .535)
    size=chin.z/(offset+R@local).z
    u=size*(1 if q else .535)
    base=R.inverted().to_4x4()@Matrix.Translation(-offset*size)
    for obj in obs:obj.matrix_world=base
    bpy.ops.object.camera_add()
    cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam;cam.data.ortho_scale=412*u
    target=Vector((0,0,142*u))
    folder=Path(os.environ['STILLS'])/key;folder.mkdir(exist_ok=True,parents=True)
    for i in range(int(os.getenv('NFRAMES','168'))):
        t=sin(2*pi*i/168)
        yaw=72*t*(.45+.55*abs(t))
        cam.location=target+rot('Z',yaw)@Vector((0,-85,0))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(folder/('%04d.png'%i))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for key in os.getenv('VARIANT','Chibi Muse').split():frames(key)
