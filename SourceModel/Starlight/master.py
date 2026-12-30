"""Generate packed million-triangle masters first. Run before build.py."""
import os,sys,bpy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import F,clear,convert,material,save_project

def sculpt(name):
    clear()
    parts=F.make(name.endswith('Chibi'),0,high=True)
    ma=material(name,packed=True)
    count=sum(len(g.f) for g in parts.values())
    print('RAW',name,count,flush=True)
    for k,g in sorted(parts.items()):
        ob,_=convert(k,[g],ma,True)
        if not k.startswith("07 "):ob["grid_layout"]=json.dumps(g.charts,separators=(",",":"))
        # Keep the eyes, mouth, fingers and accessories intact. Resolve the small
        # overage only on the large, mostly occluded locks behind the shoulders.
        if k.startswith('07 '):
            size=len(ob.data.polygons)
            total=size-(count-1000000)
            assert .78*size<total<=size,(total,size)
            mod=ob.modifiers.new('Lock curvature budget','DECIMATE')
            mod.use_collapse_triangulate=True
            mod.ratio=(total+.5)/size
            bpy.context.view_layer.objects.active=ob
            bpy.ops.object.modifier_apply(modifier=mod.name)
            assert len(ob.data.polygons)==total,(len(ob.data.polygons),total)
    bpy.context.view_layer.update()
    actual=sum(len(ob.data.polygons) for ob in bpy.context.scene.objects)
    assert actual==1000000,actual
    bpy.context.scene['master_triangles']=actual
    print('MASTER',name,actual,flush=True)
    save_project(name+'_Master')
if __name__=='__main__':
    for suffix in os.getenv('VARIANTS','Chibi Muse').split():
        sculpt('Starlight'+suffix)
