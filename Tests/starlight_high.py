"""Read-only Blender check of both dense editable masters and the LOD ratios."""
import bpy,json
import numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
high=json.loads((R/'Docs/Starlight/high_geometry.json').read_text())
lod=json.loads((R/'Docs/Starlight/geometry.json').read_text())
for name in ('StarlightChibi','StarlightMuse'):
    d=high[name]
    p=R/d['master']
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(objects)==len(d['parts'])==21
    count=0;lo=[];hi=[]
    for o in objects:
        me=o.data
        assert len(me.polygons)==d['parts'][o.name] and len(me.loops)==3*len(me.polygons)
        assert len(me.uv_layers)==1 and len(me.materials)==1
        assert o.matrix_world.to_3x3().determinant()>0
        pos=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',pos)
        assert np.isfinite(pos).all()
        uv=np.empty(len(me.loops)*2,np.float32);me.uv_layers.active.data.foreach_get('uv',uv)
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
        area=np.empty(len(me.polygons),np.float32);me.polygons.foreach_get('area',area)
        assert np.isfinite(area).all() and area.min()>1e-12
        tex=uv.reshape(-1,3,2)
        ab=tex[:,1]-tex[:,0];ac=tex[:,2]-tex[:,0]
        assert np.all(abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])>=1e-10)
        pos=np.array([o.matrix_world@Vector(v) for v in o.bound_box])
        lo.append(pos.min(0));hi.append(pos.max(0));count+=len(me.polygons)
    lo=np.min(lo,axis=0);hi=np.max(hi,axis=0)
    assert np.allclose(hi-lo,d['bounds_m'],atol=.001) and abs(lo[2])<.0005 and abs(hi[2]-32)<.0005
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==4
    for im in images:
        disk=Path(bpy.path.abspath(im.filepath))
        assert disk.is_file() and bytes(im.packed_file.data)==disk.read_bytes(),im.filepath
    a=[lod[name][name+suffix]['triangles'] for suffix in ('','_LOD1','_LOD2')]
    assert count==d['triangles']>=1_000_000 and count>a[0]>a[1]>a[2]
    assert count>=10*a[0]
    print('PASS HIGH',name,count,'LOD',a,'21 editable parts',flush=True)
