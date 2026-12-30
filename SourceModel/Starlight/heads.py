"""Close-ups taken from the actual master files, with the poses levelled at the chin."""
import os,bpy,sys,tempfile,subprocess,json
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import figures as F
from studio import shader,aim,ROOT,DOCS,PROOF

def portraits(name):
    q=name.endswith('Chibi')
    suffix=os.getenv('FROM','_Master')
    source=Path(os.environ.get('INPUT',ROOT/'Model'))/(name+suffix+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    sc=bpy.context.scene
    sc.render.engine='CYCLES';sc.cycles.samples=3 if PROOF else 12
    sc.cycles.use_denoising=False;sc.cycles.max_bounces=0
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_percentage=100
    sc.render.resolution_x=520 if PROOF else 1000
    sc.render.resolution_y=494 if PROOF else 950
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=97
    sc.world=bpy.data.worlds.new('Soft grey');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.921,.931,.997,1)
    obs=list(sc.objects)
    for ma in {o.data.materials[0] for o in obs}:shader(ma)
    R=F.rot('Z',-2 if q else -10)@F.rot('Y',-1.7 if q else -12)@F.rot('X',0 if q else -2)
    offset=Vector((0,0,643)) if q else Vector((9,-2,789))
    # Recover the world-space scale from the centre of the chin ring.
    face=next(o for o in obs if o.name.startswith('01 '))
    if 'grid_layout' in face:
        o,m,n,*_=json.loads(face['grid_layout'])[0]
        chin=face.data.vertices[o+m*n+1].co
        local=Vector((0,-55 if q else -68.5,0))*(1 if q else .535)
        size=chin.z/(offset+R@local).z
    elif not suffix:
        # Legacy front view stored at a564694, with a 64 by 40 face chart.
        local=Vector((0,-61,.08))*(1 if q else .535)
        size=face.data.vertices[2561].co.z/(offset+R@local).z
    else:
        size=32/(974 if q else 970)
    unit=size*(1 if q else .535)
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam
    cam.data.type='ORTHO';cam.data.ortho_scale=417*unit;cam.data.clip_end=250
    aim(cam,(0,0,150*unit),0)
    out=Path(os.environ.get('OUTPUT',DOCS))
    # Isolate each angle so stray shoulders cannot enter adjacent frames.
    with tempfile.TemporaryDirectory() as temp:
        frames=[]
        for i,yaw in enumerate([0] if not suffix else [0,-38,-90]):
            A=F.rot('Z',yaw)@R.inverted()
            for ob in obs:ob.matrix_world=A.to_4x4()@Matrix.Translation(-offset*size)
            filename=str(Path(temp)/f'head-{i}.jpg')
            sc.render.filepath=filename
            bpy.ops.render.render(write_still=True)
            frames.append(filename)
        subprocess.run(['convert',*frames,'+append','-sampling-factor','4:4:4','-quality','97',str(out/(name+'-Portrait.jpg'))],check=True)
if __name__=='__main__':
    for suffix in os.getenv('VARIANTS','Chibi Muse').split():
        portraits('Starlight'+suffix)
