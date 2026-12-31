from pathlib import Path
import bpy,numpy as np
root=Path(__file__).resolve().parents[1]
import sys
sys.path[:0]=[str(root/'Tests'),str(root/'build'/'post')]
from contacts import audit
from clearance import clearance
for f in sorted((root/'Art').glob('*/*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.wm.fbx_import(filepath=str(f))
    ob,=list(bpy.context.scene.objects)
    assert ob.type=='MESH' and ob.name==f.stem
    me=ob.data
    assert len(me.materials)==1 and len(me.uv_layers)==1
    assert all(len(p.vertices)==3 for p in me.polygons)
    bounds=np.array([tuple(ob.matrix_world@__import__('mathutils').Vector(v)) for v in ob.bound_box])
    assert np.allclose(bounds.min(0),[-48,-40,0],atol=.002)
    assert np.allclose(bounds.max(0),[48,40,24.28],atol=.002)
    uv=np.empty(len(me.loops)*2,'f');me.uv_layers.active.data.foreach_get('uv',uv)
    assert uv.min()>=0 and uv.max()<=1
    clearance(ob,f.parent.name)
    assert audit([ob],verbose=True)==(0,0),f.name
    print(f.stem,'roundtrip',len(me.polygons),list(me.materials.keys()),bounds.max(0))
