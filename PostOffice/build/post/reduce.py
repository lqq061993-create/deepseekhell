import bpy, numpy as np
from pathlib import Path
import sys
bpy.ops.wm.read_factory_settings(use_empty=True)
src,tmp=sys.argv[sys.argv.index('--')+1:]
out=Path(tmp).resolve()
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.fbx_import(filepath=str(Path(src).resolve()))
o=bpy.data.objects['material']
for im in bpy.data.images:
 if im.packed_file and im.name in ('texture_pbr_20260108.jpeg','texture_pbr_20260108_normal.jpeg'):(out/im.name).write_bytes(im.packed_file.data)
bpy.context.view_layer.objects.active=o
o.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
print('source',o.dimensions[:],len(o.data.vertices),len(o.data.polygons),flush=True)
# Join FBX attribute splits before collapse. UVs stay per loop.
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0000003)
import bmesh
bm=bmesh.from_edit_mesh(o.data)
# Only regular manifold edges may participate in collapse.
bad={e for e in bm.edges if len(e.link_faces)>2 or (len(e.link_faces)==2 and not e.is_contiguous)}
print('Nonmanifold intersections',len(bad),flush=True)
if bad:
    bmesh.ops.split_edges(bm,edges=list(bad))
bmesh.update_edit_mesh(o.data)
bpy.ops.object.mode_set(mode='OBJECT')
print('welded',len(o.data.vertices),len(o.data.polygons),flush=True)
for target in [132000,38000]:
 m=o.modifiers.new('Simplify','DECIMATE')
 m.ratio=target/len(o.data.polygons)
 m.use_collapse_triangulate=True
 bpy.ops.object.modifier_apply(modifier=m.name)
 mesh=o.data
 v=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',v)
 f=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',f)
 uv=np.empty(len(mesh.loops)*2,'f');mesh.uv_layers.active.data.foreach_get('uv',uv)
 print(target, v.reshape(-1,3).min(0), v.reshape(-1,3).max(0),len(f)//3,uv.min(),uv.max(),flush=True)
 np.savez_compressed(out/('lion%d.npz'%target),v=v.reshape(-1,3),f=f.reshape(-1,3),uv=uv.reshape(-1,2))
sys.path.insert(0,str(Path(__file__).parent))
from distant import distant
distant(out,9800)
distant(out)
