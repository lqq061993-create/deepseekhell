import bpy,os,sys,json
from mathutils import Matrix,Vector
from pathlib import Path
root=Path(os.environ['ROOT']).resolve()
out=Path(os.environ['OUT']).resolve();out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(root/'SourceModel/Starlight'))
from figures import rot
from studio import shader,aim
for q,key in [(True,'Chibi'),(False,'Muse')]:
    if key not in os.environ.get('VARIANTS','Chibi Muse').split():continue
    bpy.ops.wm.open_mainfile(filepath=str(root/'Model'/('Starlight'+key+'_Master.blend')),load_ui=False)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=2;sc.cycles.use_denoising=False;sc.cycles.max_bounces=0
    sc.render.use_persistent_data=True;sc.render.resolution_x=sc.render.resolution_y=520;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new('Soft grey');sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.921,.931,.997,1)
    obs=list(sc.objects);face=next(o for o in obs if o.name.startswith('01 '))
    R=rot('Z',-2 if q else -10)@rot('Y',-1.7 if q else -12)@rot('X',0 if q else -2)
    offset=Vector((0,0,643)) if q else Vector((9,-2,789))
    # The z of the head geometry's chin centroid in the existing pose yields the uniform unit scale.
    o,m,n,*_=json.loads(face['grid_layout'])[0]
    chin=face.data.vertices[o+m*n+1].co
    profile=__import__('portrait').profile(q);rx,fr,bk=profile(0)
    local=Vector((0,(fr+bk)/2,0))*(1 if q else .535)
    size=chin.z/(offset+R@local).z;unit=size*(1 if q else .535)
    base=R.inverted().to_4x4()@Matrix.Translation(-offset*size)
    for ob in obs: ob.matrix_world=base
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';sc.camera=cam;cam.data.ortho_scale=405*unit;cam.data.clip_end=250
    mats={o.data.materials[0] for o in obs}
    def render(tag,yaw=0):
        target=Vector((0,0,145*unit))
        cam.location=target+rot('Z',yaw)@Vector((0,-85,0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(out/(key+'-'+tag+'.png'));bpy.ops.render.render(write_still=True)
    for mat in mats:
        nd=mat.node_tree.nodes;ln=mat.node_tree.links;em=nd.new('ShaderNodeEmission')
        src=next(t for t in nd if t.type=='TEX_IMAGE' and '_BaseColor' in t.image.name)
        ln.new(src.outputs[0],em.inputs[0]);ln.new(em.outputs[0],next(t for t in nd if t.type=='OUTPUT_MATERIAL').inputs[0])
    render('flat')
    lip=next(o for o in obs if o.name.startswith('24 '))
    lip.hide_render=True;render('flat-no-lip');lip.hide_render=False
    for mat in mats:
        nd=mat.node_tree.nodes;ln=mat.node_tree.links
        normal=nd.new('ShaderNodeNewGeometry').outputs['Normal'];v=nd.new('ShaderNodeVectorMath');v.operation='DOT_PRODUCT';ln.new(normal,v.inputs[0]);v.inputs[1].default_value=Vector((-.25,-.8,.5)).normalized()
        ramp=nd.new('ShaderNodeMapRange');ramp.inputs['From Min'].default_value=-1;ramp.inputs['From Max'].default_value=1;ramp.inputs['To Min'].default_value=.24;ramp.inputs['To Max'].default_value=.9;ln.new(v.outputs['Value'],ramp.inputs[0])
        em=nd.new('ShaderNodeEmission');ln.new(ramp.outputs[0],em.inputs[0]);ln.new(em.outputs[0],next(t for t in nd if t.type=='OUTPUT_MATERIAL').inputs[0])
    render('clay',0);render('clay-side',-90)
    for mat in mats:shader(mat)
    render('lit');render('lit-quarter',-38);render('lit-side',-90)
