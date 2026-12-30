"""在一次性 Blender 后台进程打开两个源文件，重导两个 GLB 和六个 FBX。"""
from pathlib import Path
import bpy,json,struct,sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
info=json.loads((root/'Docs'/'Starlight'/'geometry.json').read_text('utf-8'))
def check_bounds(objects,data):
    corners=np.array([tuple(obj.matrix_world@Vector(corner)) for obj in objects for corner in obj.bound_box])
    assert np.allclose(np.ptp(corners,axis=0),data['bounds_m'],atol=.001),np.ptp(corners,axis=0)
    assert abs(corners[:,2].min())<.0005
    assert abs(corners[:,2].max()-32)<.0005
def check_me(ob,n):
    me=ob.data
    assert len(me.polygons)==n and len(me.uv_layers)==1 and len(me.materials)==1
    assert len(me.loops)==3*n and ob.matrix_world.to_3x3().determinant()>0
    assert all(p.area>1e-12 for p in me.polygons),ob.name
    uv=np.empty(len(me.loops)*2,np.float32);me.uv_layers.active.data.foreach_get('uv',uv)
    assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
    me.calc_tangents()
    for k in ['normal','tangent']:
        buf=np.empty(len(me.loops)*3,np.float32)
        me.loops.foreach_get(k,buf)
        assert np.isfinite(buf).all() and np.linalg.norm(buf.reshape(-1,3),axis=1).min()>.98,(ob.name,k)
    me.free_tangents()
def assembly(name):
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    groups=info[name]['parts']
    assert len(obs)==len(groups)==24
    assert sum(groups.values())==info[name][name]['triangles']
    for o in obs:check_me(o,groups[o.name])
    check_bounds(obs,info[name][name])
    # Some hair, metal settings and fabric folds deliberately intersect.
    # Test the upper leg inside the white petticoat along the two front / back sight lines.
    skirt=next(o for o in obs if o.name.startswith('10 '))
    legs=next(o for o in obs if o.name.startswith('18 '))
    if name.endswith('Muse'):
        bvh=BVHTree.FromPolygons([skirt.matrix_world@v.co for v in skirt.data.vertices],[p.vertices[:] for p in skirt.data.polygons],all_triangles=True)
        candidates=[legs.matrix_world@v.co for v in legs.data.vertices if (legs.matrix_world@v.co).z>15.7]
        assert candidates
        for v in candidates:
            for sign in [-1,1]:
                assert bvh.ray_cast(v,Vector((0,sign,0)))[0] is not None,('skirt coverage',v,sign)
    print('PASS assembly',name,len(obs),'parts')
for name in ('StarlightChibi','StarlightMuse'):
    blend=root/'Model'/(name+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    assembly(name)
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==4
    for im in images:
        assert im.filepath.startswith('//../')
        assert bytes(im.packed_file.data)==Path(bpy.path.abspath(im.filepath)).read_bytes()
    glb=blend.with_suffix('.glb')
    binary=glb.read_bytes()
    magic,ver,size,length,kind=struct.unpack('<4sIII4s',binary[:20])
    assert (magic,ver,size,kind)==(b'glTF',2,len(binary),b'JSON')
    doc=json.loads(binary[20:20+length])
    assert len(doc['materials'])==1 and len(doc['images'])==4
    assert all('uri' not in q for q in doc['buffers']+doc['images'])
    for im in doc['images']:
        view=doc['bufferViews'][im['bufferView']];offset=28+length+view.get('byteOffset',0)
        png=im['name']+'.png'
        path=(root/'SourceModel'/'Starlight' if '_ORM' in png else root/'Art'/name)/png
        assert binary[offset:offset+view['byteLength']]==path.read_bytes(),png
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    assembly(name)
    for suffix in ('','_LOD1','_LOD2'):
        key=name+suffix
        bpy.ops.wm.read_factory_settings(use_empty=True)
        path=root/'Art'/name/(key+'.fbx')
        bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False,bake_space_transform=True)
        bpy.context.view_layer.update()
        ob,=(o for o in bpy.context.scene.objects if o.type=='MESH')
        assert ob.name==key and ob.data.materials[0].name==name
        assert np.allclose(ob.scale[:],1,atol=1e-5) and np.allclose(ob.location[:],0,atol=1e-5)
        check_bounds([ob],info[name][key])
        check_me(ob,info[name][key]['triangles'])
        print('PASS',key,len(ob.data.polygons),'triangles')
print('PASS Starlight • two sources, two GLBs, six FBXs')
