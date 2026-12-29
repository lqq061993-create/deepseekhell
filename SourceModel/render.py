"""Render documentation directly from the saved, packed assembly."""
from pathlib import Path
import bpy,sys,math,os
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Model/WhaleBayCity.blend'),load_ui=False)
s=bpy.context.scene
s.render.engine='CYCLES'
s.render.use_stamp_filename=False
s.render.use_persistent_data=True
s.cycles.samples=4 if os.environ.get('PREVIEW_ONLY') else 6
s.cycles.max_bounces=4
s.cycles.transparent_max_bounces=16
s.cycles.use_denoising=True
try:
 prefs=bpy.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='CUDA'
 prefs.refresh_devices()
 for d in prefs.devices:d.use=d.type=='CUDA'
 if not os.environ.get('PREVIEW_ONLY') and any(d.use for d in prefs.devices):s.cycles.device='GPU'
except Exception as ex:print('Using CPU',ex)
s.view_settings.view_transform='Khronos PBR Neutral'
s.world=bpy.data.worlds.new('Soft sky')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.71,.85,1.0,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=1.02
bpy.ops.object.light_add(type='SUN',location=(-112,-200,300))
sun=bpy.context.object
sun.rotation_euler=Vector((.56,.66,-1)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.35;sun.data.angle=.16;sun.data.color=(1,.925,.825)
bpy.ops.object.camera_add()
cam=bpy.context.object;s.camera=cam;cam.data.clip_end=2400
bpy.ops.mesh.primitive_plane_add(size=4500, location=(0,0,-.08))
pl=bpy.context.object;pl.name='Studio surface'
mat=bpy.data.materials.new('Ice');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.48,.63,.76,1);bs.inputs['Roughness'].default_value=1
pl.data.materials.append(mat)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
def photo(name,pos,target,scale,wh=(1920,1440),layers='above'):
 if os.environ.get('VIEWS') and name not in os.environ['VIEWS'].split(','):return
 s.render.resolution_x,s.render.resolution_y=wh
 s.render.resolution_percentage=100 if layers=='icon' else int(os.environ.get('SIZE',100))
 for ob in s.objects:
  if ob.type!='MESH' or ob==pl:continue
  ob.hide_render=not ({'above':not ob.name.startswith('B'),'below':ob.name.startswith('B'),'rail':ob.name.startswith('L'),'hall':not ob.name.startswith(('01','02','09','B')), 'cutaway':not ob.name.startswith(('17','18','B')),'icon':ob.name.startswith(('01','02'))}[layers])
 pl.location.z=-25.35 if layers=='below' else -.08
 pl.hide_render=layers=='icon'
 s.render.film_transparent=layers=='icon'
 cam.location=pos;cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO' if scale>0 else 'PERSP'
 if scale>0:cam.data.ortho_scale=scale
 else:cam.data.lens=-scale
 s.render.filepath=str(ROOT/('Menu' if layers=='icon' else 'Docs')/(name+'.png'))
 bpy.ops.render.render(write_still=True)

photo('ClockCloseUp',(0,-215,92),(0,-119,92),56,(1200,1000))
photo('MascotHandsSide',(44,-207,30),(0,-150,18),33,(1240,860))
photo('MetroTower',(132,-304,49),(111,-226,16.5),49,(1200,1200))
photo('GrandStation',(565,-410,530),(0,4,38),865,(1760,1320))
photo('StationFront',(109,-800,329),(0,-105,54),530,(1560,1024))
photo('MascotFu',(0,-230,36),(0,-148,26),72,(1200,900))
photo('MainPaifang',(18,-395,28),(0,-299,9),88,(1280,820))
photo('MetroGates',(164,-318,175),(111,-226,2),165,(1350,1220))
photo('Platform',(135,115,82),(28,236,16),220,(1440,920))
photo('RearStair',(14,116,48),(0,6,33),141,(1440,960),'cutaway')

if os.environ.get('PREVIEW_ONLY'):sys.exit(0)
station_icon='WhaleBayCity_Icon'
if os.environ.get('VIEWS') and station_icon not in os.environ['VIEWS'].split(','):sys.exit(0)
# Reset state inherited from the cutaway camera. Keep the actual roof and ribs.
for ob in s.objects:
 if ob.type=='MESH':ob.hide_render=ob.name.startswith('B')
cam.data.type='ORTHO'
s.render.resolution_percentage=100
pl.hide_render=True
s.render.film_transparent=True
def menu(name,loc,target,scale):
 cam.location=loc;cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=scale
 s.cycles.samples=14
 s.render.resolution_x=s.render.resolution_y=512
 s.render.filepath=str(ROOT/'Menu'/(name+'_Icon.png'))
 bpy.ops.render.render(write_still=True)
menu('WhaleBayCity',(175,-620,365),(0,0,36),628)
if os.environ.get('VIEWS'):sys.exit(0)
for ob in list(s.objects):
 if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
name='BlueWhalePavilionPark'
folder=ROOT/'Art'/name
bpy.ops.import_scene.fbx(filepath=str(folder/(name+'.fbx')))
ob=next(o for o in s.objects if o.type=='MESH')
print('Pavilion mesh check',ob.dimensions[:],len(ob.data.polygons))
assert len(ob.data.polygons)==50634
mat=bpy.data.materials.new('Pavilion');mat.use_nodes=True
tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(folder/(name+'_BaseColor.png')))
mat.node_tree.links.new(tex.outputs[0],mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
ob.data.materials.clear();ob.data.materials.append(mat)
menu(name,(22,-104,50),(0,0,12),82)
