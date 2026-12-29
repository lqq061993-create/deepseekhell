"""blender -b --factory-startup --python-exit-code 1 -P SourceModel/export.py"""
import bpy,os,sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from station import build,shell,ROOT,NAME
from io_scene_fbx import export_fbx_bin
# The Blender 4.3 exporter writes a workstation path even in STRIP mode.
# Write both FBX texture path fields as leaf names in this process only.
export_fbx_bin._gen_vid_path=lambda image,data:(bpy.path.basename(image.filepath),)*2
art=ROOT/'Art'/NAME
model=ROOT/'Model'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
mat=bpy.data.materials.new(NAME);mat.use_nodes=True
nodes=mat.node_tree.nodes
links=mat.node_tree.links
bs=nodes.get('Principled BSDF')
bs.inputs['Roughness'].default_value=.54
bs.inputs['Specular IOR Level'].default_value=.27
def tex(suffix,slot,y):
 tex=nodes.new('ShaderNodeTexImage')
 tex.location=(-440,y)
 tex.image=bpy.data.images.load(str(art/(NAME+'_'+suffix+'.png')))
 tex.image.pack()
 tex.image.filepath='//../Art/'+NAME+'/'+NAME+'_'+suffix+'.png'
 links.new(tex.outputs[0],bs.inputs[slot])
tex('BaseColor','Base Color',420);tex('Emissive','Emission Color',-20)
bs.inputs['Emission Strength'].default_value=.76
crystal=mat.copy()
crystal.name="Celadon Crystal"
cb=crystal.node_tree.nodes.get("Principled BSDF")
cb.inputs["Roughness"].default_value=.18
cb.inputs["Metallic"].default_value=.26
cb.inputs["Alpha"].default_value=.24
crystal.blend_method="BLEND"
def convert(group,parts,flat=False):
 vv=[];ff=[];uv=[];smooth=[]
 for part in parts:
  ff.append(np.array(part.f,dtype=np.int32)+len(vv))
  vv.extend(part.v);uv.extend(part.uv);smooth.extend(part.smooth)
 v=np.asarray(vv,dtype=np.float32);f=np.concatenate(ff);uv=np.asarray(uv,np.float32).reshape(-1,3,2)
 # Remove invalid triangles before writing the exchange formats
 a,b,c=v[f].transpose(1,0,2)
 t=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-9
 _,keep=np.unique(np.sort(f,axis=1),axis=0,return_index=True)
 clean=np.zeros(len(f),dtype=bool);clean[keep]=True
 t &= clean
 assert np.all(np.isfinite(v)) and (uv>=0).all() and (uv<=1).all()
 u0,u1,u2=uv.transpose(1,0,2)
 du=u1-u0;dv=u2-u0
 bad=np.abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0])<1e-11
 if np.any(bad):
  uv[bad,1,0]=np.minimum(uv[bad,0,0]+.0001,.99999)
  uv[bad,1,1]=uv[bad,0,1];uv[bad,2,1]=np.minimum(uv[bad,0,1]+.0001,.99999)
 me=bpy.data.meshes.new(group)
 me.from_pydata(v.tolist(),[],f[t].tolist())
 me.materials.append(crystal if group.startswith("Crystal") and not flat else mat)
 lay=me.uv_layers.new(name='UVMap')
 lay.data.foreach_set('uv',uv[t].ravel())
 me.polygons.foreach_set('use_smooth',np.array(smooth,dtype=bool)[t])
 me.update()
 assert not me.validate(verbose=True)
 ob=bpy.data.objects.new(group,me)
 if flat:scene.collection.objects.link(ob)
 else:
  co=bpy.data.collections.new(group)
  scene.collection.children.link(co);co.objects.link(ob)
  ob['CS2_shell']=shell(group)
 return ob
def native_data(ob,key):
 if os.environ.get('NATIVE_TMP'):
  base=Path(os.environ['NATIVE_TMP'])/key
  me=ob.data
  me.calc_tangents()
  def arr(obj,field,width,t=np.float32):
   buf=np.empty(len(obj)*width,dtype=t)
   obj.foreach_get(field,buf)
   return buf.reshape(-1,width)
  idx=arr(me.loops,'vertex_index',1,np.int32).ravel()
  def rotate(buf):return buf[:,[0,2,1]]*np.float32([-1,1,-1])
  def octa(v):
   v=v/np.maximum(np.abs(v).sum(1,keepdims=True),1e-9)
   return np.where(v[:,2:]>=0,v[:,:2],(1-np.abs(v[:,[1,0]]))*np.where(v[:,:2]>=0,1,-1))
  v=rotate(arr(me.vertices,'co',3)[idx])
  n=octa(rotate(arr(me.loops,'normal',3)))
  t=octa(rotate(arr(me.loops,'tangent',3)))
  w=arr(me.loops,'bitangent_sign',1)
  enc=np.rint(t*16383).astype(np.int32)
  enc &= 0x7fff
  enc[w[:,0]>0,1] |= 0x8000
  np.savez(str(base),pos=v,nor=np.rint(n*32767).astype('<i2'),tan=enc.astype('<u2'),uv=arr(me.uv_layers.active.data,'uv',2).astype('<f2'))
  me.free_tangents()
info={}
for lev in [2,1,0]:
 M=build(lev)
 key=NAME+('_LOD'+str(lev) if lev else '')
 ob=convert(key,[part for n,part in M.items() if shell(n)],True)
 ob.select_set(True);bpy.context.view_layer.objects.active=ob
 native_data(ob,key)
 bpy.context.view_layer.update()
 print('Export',key,len(ob.data.polygons),ob.dimensions[:],flush=True)
 info[key]={'triangles':len(ob.data.polygons),'bounds_m':list(ob.dimensions)}
 bpy.ops.export_scene.fbx(filepath=str(art/(key+'.fbx')),use_selection=True,object_types={'MESH'},global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',bake_space_transform=True,axis_forward='-Z',axis_up='Y',mesh_smooth_type='OFF',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',use_custom_props=False)
 bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for k in sorted(M):
 if k.startswith('Coverage'):continue
 ob=convert(k,[M[k]]);ob.select_set(True)
# Use the upstream double-sided FBX cutouts unchanged, with root-level instancing.
from garden_assets import species,placements,scales
from math import radians
station_parts=list(bpy.context.selected_objects)
for tag in species:
 folder=ROOT/'SourceModel'/'Trees'/tag
 bpy.ops.object.select_all(action='DESELECT')
 bpy.ops.import_scene.fbx(filepath=str(folder/(tag+'.fbx')),use_image_search=False,bake_space_transform=True)
 tree=next(o for o in bpy.context.selected_objects if o.type=='MESH')
 bpy.context.view_layer.objects.active=tree
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 me=tree.data
 assert all(len(f.vertices)==3 for f in me.polygons)
 assert abs(tree.dimensions.z-{'GinkgoGold':13,'YulanBloom':7.5,'RedPlumBloom':4.46}[tag])<.02
 tree.scale=(scales[tag],)*3
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 print('Upstream tree',tag,tree.dimensions[:],len(me.polygons),flush=True)
 native_data(tree,NAME+tag)
 leaves=bpy.data.materials.new(tag);leaves.use_nodes=True
 me.materials.clear();me.materials.append(leaves)
 shader=leaves.node_tree.nodes.get('Principled BSDF')
 image=leaves.node_tree.nodes.new('ShaderNodeTexImage')
 image.image=bpy.data.images.load(str(folder/(tag+'_BaseColor.png')))
 image.image.pack();image.image.filepath='//../SourceModel/Trees/'+tag+'/'+tag+'_BaseColor.png'
 leaves.node_tree.links.new(image.outputs[0],shader.inputs['Base Color'])
 leaves.node_tree.links.new(image.outputs['Alpha'],shader.inputs['Alpha'])
 leaves.blend_method='CLIP'
 for species_name,x,y,z,yaw in placements():
  if species_name!=tag:continue
  ob=bpy.data.objects.new('Garden '+tag,me)
  scene.collection.objects.link(ob);ob.location=(-x,-z,y);ob.rotation_euler.z=radians(yaw)
  station_parts.append(ob)
 bpy.data.objects.remove(tree,do_unlink=True)
for ob in station_parts:ob.select_set(True)
info['assembly']={k:len(bpy.data.objects[k].data.polygons) for k in M if k in bpy.data.objects}
(ROOT/'Docs'/'mesh.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
bpy.ops.export_scene.gltf(filepath=str(model/(NAME+'.glb')),export_format='GLB',use_selection=True,export_extras=True,export_yup=True,export_image_format='AUTO',export_cameras=False,export_lights=False,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_animations=False)
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active
   sp.clip_end=5000;sp.clip_start=.1
   sp.region_3d.view_distance=740
   sp.region_3d.view_perspective='ORTHO'
   from mathutils import Vector
   sp.region_3d.view_rotation=Vector((-85,260,-180)).to_track_quat('-Z','Y')
   sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='TEXTURE'
   sp.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
blend=model/(NAME+'.blend')
scene.render.filepath='//renders/'
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=False,relative_remap=False)
# Replace saved file-browser directories, keeping each fixed-length field intact.
import re
data=blend.read_bytes()
def relative(m):
 return b'//'.ljust(len(m.group(0)),b'\0')
# Packed image records retain their original absolute filenames even after
# image.filepath is relative. Preserve offsets and the original image names.
for image in bpy.data.images:
 if not image.packed_file or not image.filepath.startswith('//../'):continue
 original=os.fsencode(ROOT/image.filepath[5:])
 relative_path=image.filepath.encode('utf8')
 if len(relative_path)<=len(original):
  data=data.replace(original+b'\0',relative_path.ljust(len(original),b'\0')+b'\0')
data=re.sub(rb'(?<=\x00)[A-Za-z]:[\\/]Users[\\/][^\x00\r\n]{1,768}(?=\x00)',relative,data)
home=os.fsencode(Path.home())
if len(home)>2:
 data=data.replace(b'\0'+home+b'\0',b'\0//'.ljust(len(home)+2,b'\0'))
blend.write_bytes(data)
