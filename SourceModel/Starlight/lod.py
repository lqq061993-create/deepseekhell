"""六个 FBX 的正面同尺度对照。上排为 Q 版，下排为常规版。"""
import bpy, sys
from pathlib import Path
from math import radians
path=Path(__file__).resolve()
sys.path.insert(0,str(path.parent))
from studio import ROOT, DOCS, shader, aim
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=4
sc.cycles.use_denoising=False
sc.cycles.max_bounces=0
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1350
sc.render.resolution_y=1440
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=95
sc.world=bpy.data.worlds.new('Backdrop')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.91,.92,.985,1)
for index,variant in enumerate(['Chibi','Muse']):
    name='Starlight'+variant
    folder=ROOT/'Art'/name
    for lod in range(3):
        stem=name+('_LOD'+str(lod) if lod else '')
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.fbx(filepath=str(folder/(stem+'.fbx')),use_image_search=False,bake_space_transform=True)
        ob,=(o for o in bpy.context.selected_objects if o.type=='MESH')
        mat=ob.data.materials[0]
        for img in [n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']:
            # Select this LOD's adjacent texture explicitly.
            if not img.image:continue
            suffix=img.image.name.rsplit('_',1)[-1].split('.')[0]
            tex=folder/(stem+'_'+suffix+'.png')
            assert tex.exists(),tex.name
            img.image=bpy.data.images.load(str(tex),check_existing=True)
        shader(mat)
        ob.location.x=(lod-1)*22.7
        ob.location.z=35.5*(1-index)
bpy.ops.object.camera_add()
sc.camera=bpy.context.object
sc.camera.data.type='ORTHO'
sc.camera.data.ortho_scale=72.5
sc.camera.data.clip_end=250
aim(sc.camera,(0,0,33.75),0)
sc.render.filepath=str(DOCS/'LOD.jpg')
bpy.ops.render.render(write_still=True)
