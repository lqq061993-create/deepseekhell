"""Check the high-poly sculpt phase independently of the game exports."""
from pathlib import Path
import bpy,json,hashlib
import numpy as np
root=Path(__file__).resolve().parents[1]
for name in ('StarlightChibi','StarlightMuse'):
    fp=root/'Model'/(name+'_Master.blend')
    assert fp.is_file(), f'{name} missing master'
    bpy.ops.wm.open_mainfile(filepath=str(fp),load_ui=False)
    obs=list(bpy.context.scene.objects)
    assert all(ob.type=='MESH' for ob in obs)
    counts={ob.name:len(ob.data.polygons) for ob in obs}
    assert len(counts)==27 and sum(counts.values())==1000000,counts
    assert sum(v for k,v in counts.items() if k.startswith(('01 ', '22 ', '23 ')))>=100000
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==4
    for im in images:
        assert im.filepath.startswith('//../')
        assert bytes(im.packed_file.data)==Path(bpy.path.abspath(im.filepath)).read_bytes()
    if name.endswith('Muse'):
        from mathutils.bvhtree import BVHTree
        face=next(ob for ob in obs if ob.name.startswith('01 '))
        hand=next(ob for ob in obs if ob.name.startswith('17 '))
        skin=BVHTree.FromObject(face,bpy.context.evaluated_depsgraph_get())
        closest=min(skin.find_nearest(v.co)[-1] for v in hand.data.vertices)
        assert closest<.025,closest
        print('Muse closest finger / cheek vertices to surface (m)',closest)
    bounds=np.array([tuple(c) for ob in obs for c in ob.bound_box])
    assert abs(bounds[:,2].min())<.0005 and abs(bounds[:,2].max()-32)<.0005
    for ob in obs:
        me=ob.data
        assert len(me.loops)==len(me.polygons)*3 and len(me.materials)==1 and len(me.uv_layers)==1
        verts=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',verts.ravel())
        assert np.isfinite(verts).all()
        idx=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',idx)
        a,b,c=verts[idx].reshape(-1,3,3).transpose(1,0,2)
        assert np.linalg.norm(np.cross(b-a,c-a),axis=1).min()>1e-12,ob.name
        uv=np.empty((len(me.loops),2),np.float32);me.uv_layers[0].data.foreach_get('uv',uv.ravel())
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
        a,b,c=uv.reshape(-1,3,2).transpose(1,0,2)
        assert (abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])>1e-12).all(),ob.name
        me.calc_tangents()
        buf=np.empty((len(me.loops),3),np.float32)
        for k in ('normal','tangent'):
            me.loops.foreach_get(k,buf.ravel())
            assert np.isfinite(buf).all() and np.linalg.norm(buf,axis=1).min()>.98,(ob.name,k)
        me.free_tangents()
    print('PASS',name,len(obs),'parts',sum(counts.values()),'faces',hashlib.sha256(fp.read_bytes()).hexdigest())
